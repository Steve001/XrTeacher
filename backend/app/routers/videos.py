from __future__ import annotations
import asyncio
import os
import shutil
import logging
import traceback
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.database import get_db, async_session

# 查找 ffmpeg 路径（兼容 Homebrew 不在 PATH 中的情况）
FFMPEG_PATH = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
from app.models.models import Course, Node, VideoTask, VideoTaskStatus, CourseStatus
from app.schemas.schemas import VideoTaskResponse
from app.services.seedance_service import generate_video, wait_for_video, download_video

logger = logging.getLogger("xrteacher.videos")

router = APIRouter(prefix="/api/videos", tags=["videos"])

VIDEO_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "static", "videos")


@router.post("/{course_id}/generate", response_model=VideoTaskResponse)
async def start_video_generation(course_id: int, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    """Start video generation for a course."""
    result = await db.execute(
        select(Course)
        .options(selectinload(Course.nodes), selectinload(Course.scene))
        .where(Course.id == course_id)
    )
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    existing = await db.execute(
        select(VideoTask)
        .where(VideoTask.course_id == course_id, VideoTask.status.in_([VideoTaskStatus.PENDING, VideoTaskStatus.PROCESSING]))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Video generation already in progress for this course")

    task = VideoTask(course_id=course_id, status=VideoTaskStatus.PENDING, progress=0)
    db.add(task)
    await db.commit()
    await db.refresh(task)

    course.status = CourseStatus.GENERATING
    await db.commit()

    # 用同步包装器调用异步后台任务
    background_tasks.add_task(_run_generate_video, task.id, course_id)

    return task


def _run_generate_video(task_id: int, course_id: int):
    """同步包装器，用于 FastAPI BackgroundTasks。"""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_generate_course_video(task_id, course_id))
    except Exception as e:
        logger.error(f"Background task crashed: {e}\n{traceback.format_exc()}")
    finally:
        loop.close()


@router.get("/tasks/{task_id}", response_model=VideoTaskResponse)
async def get_video_task(task_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(VideoTask).where(VideoTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Video task not found")
    return task


@router.get("/{course_id}/tasks", response_model=list[VideoTaskResponse])
async def list_course_video_tasks(course_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(VideoTask)
        .where(VideoTask.course_id == course_id)
        .order_by(VideoTask.created_at.desc())
    )
    return result.scalars().all()


def _extract_video_url(result: dict) -> str | None:
    """从 Seedance API 响应中提取视频 URL。"""
    for key in ("video_url", "url"):
        if key in result:
            return result[key]
    for sub_key in ("content", "output", "result"):
        sub = result.get(sub_key, {})
        if isinstance(sub, dict):
            for key in ("video_url", "url"):
                if key in sub:
                    return sub[key]
    return None


async def _update_task(task_id: int, **kwargs):
    """更新任务状态并提交。"""
    async with async_session() as db:
        result = await db.execute(select(VideoTask).where(VideoTask.id == task_id))
        task = result.scalar_one_or_none()
        if task:
            for k, v in kwargs.items():
                setattr(task, k, v)
            await db.commit()


async def _generate_course_video(task_id: int, course_id: int):
    """Background task: generate video for all nodes in a course."""
    logger.info(f"Starting video generation for course {course_id}, task {task_id}")

    async with async_session() as db:
        result = await db.execute(select(VideoTask).where(VideoTask.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            logger.error(f"Task {task_id} not found")
            return

        task.status = VideoTaskStatus.PROCESSING
        await db.commit()

        try:
            # 获取课程场景名
            course_result = await db.execute(
                select(Course).options(selectinload(Course.scene)).where(Course.id == course_id)
            )
            course = course_result.scalar_one_or_none()
            scene_name = course.scene.name if course and course.scene else ""
            logger.info(f"Scene: {scene_name}")

            # 获取所有节点
            nodes_result = await db.execute(
                select(Node).where(Node.course_id == course_id).order_by(Node.order_index)
            )
            nodes = nodes_result.scalars().all()
            logger.info(f"Found {len(nodes)} nodes")

            if not nodes:
                task.status = VideoTaskStatus.FAILED
                task.error_message = "No nodes found"
                await db.commit()
                return

            total_nodes = len(nodes)
            video_paths = []

            for i, node in enumerate(nodes):
                logger.info(f"Processing node {i+1}/{total_nodes}: {node.title}")
                prompt = node.video_prompt or f"A first-person walkthrough view of {node.title}"

                try:
                    # 提交视频生成任务（带超时）
                    logger.info(f"Calling Seedance API for node {node.id}...")
                    seedance_result = await asyncio.wait_for(
                        generate_video(prompt=prompt, scene_name=scene_name, duration=5),
                        timeout=120.0,
                    )
                    logger.info(f"Seedance response: {seedance_result}")

                    seedance_task_id = seedance_result.get("id") or seedance_result.get("task_id")

                    if seedance_task_id:
                        logger.info(f"Waiting for Seedance task {seedance_task_id}...")
                        video_status = await asyncio.wait_for(
                            wait_for_video(str(seedance_task_id)),
                            timeout=300.0,
                        )
                        logger.info(f"Video status: {video_status}")

                        video_url = _extract_video_url(video_status)
                        if video_url:
                            save_path = os.path.join(VIDEO_DIR, f"course_{course_id}", f"node_{node.id}.mp4")
                            await download_video(video_url, save_path)
                            video_paths.append(save_path)
                            logger.info(f"Video saved: {save_path}")
                    else:
                        logger.warning(f"No task_id in Seedance response: {seedance_result}")

                except asyncio.TimeoutError:
                    logger.error(f"Timeout on node {node.id}: {node.title}")
                except Exception as node_err:
                    logger.error(f"Error on node {node.id}: {node_err}\n{traceback.format_exc()}")

                # 更新进度
                task.progress = int((i + 1) / total_nodes * 100)
                await db.commit()
                logger.info(f"Progress: {task.progress}%")

            # 拼接视频
            if video_paths:
                output_dir = os.path.join(VIDEO_DIR, f"course_{course_id}")
                os.makedirs(output_dir, exist_ok=True)
                output_path = os.path.join(output_dir, "final_video.mp4")

                concat_file = os.path.join(output_dir, "concat.txt")
                with open(concat_file, "w") as f:
                    for vp in video_paths:
                        f.write(f"file '{os.path.abspath(vp)}'\n")

                process = await asyncio.create_subprocess_exec(
                    FFMPEG_PATH, "-f", "concat", "-safe", "0",
                    "-i", concat_file, "-c", "copy", output_path, "-y",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                await process.communicate()

                task.video_url = f"/static/videos/course_{course_id}/final_video.mp4"
                task.status = VideoTaskStatus.COMPLETED
                task.progress = 100
                logger.info("Video generation completed!")
            else:
                task.status = VideoTaskStatus.FAILED
                task.error_message = "No videos were generated - check backend logs for details"
                logger.warning("No video paths collected")

            # 更新课程状态
            course_result = await db.execute(select(Course).where(Course.id == course_id))
            course = course_result.scalar_one_or_none()
            if course:
                course.status = CourseStatus.READY if task.status == VideoTaskStatus.COMPLETED else CourseStatus.DRAFT
            await db.commit()

        except Exception as e:
            logger.error(f"Fatal error: {e}\n{traceback.format_exc()}")
            task.status = VideoTaskStatus.FAILED
            task.error_message = f"{type(e).__name__}: {e}"
            await db.commit()
