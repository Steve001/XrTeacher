from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.models import Course, Node, Topic, Scene, CourseStatus
from app.schemas.schemas import (
    CourseCreate, CourseResponse, NodeCreate, NodeUpdate, NodeResponse,
    GenerateContentRequest, NodeReorder,
)
from app.services.claude_service import generate_course_outline, generate_node_content

router = APIRouter(prefix="/api/courses", tags=["courses"])


@router.get("/", response_model=list[CourseResponse])
async def list_courses(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Course)
        .options(selectinload(Course.topic), selectinload(Course.scene), selectinload(Course.nodes))
        .order_by(Course.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{course_id}", response_model=CourseResponse)
async def get_course(course_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Course)
        .options(selectinload(Course.topic), selectinload(Course.scene), selectinload(Course.nodes))
        .where(Course.id == course_id)
    )
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


@router.post("/", response_model=CourseResponse)
async def create_course(data: CourseCreate, db: AsyncSession = Depends(get_db)):
    # Verify topic and scene exist
    topic_result = await db.execute(select(Topic).where(Topic.id == data.topic_id))
    if not topic_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Topic not found")

    scene_result = await db.execute(select(Scene).where(Scene.id == data.scene_id))
    if not scene_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Scene not found")

    course = Course(**data.model_dump())
    db.add(course)
    await db.commit()
    await db.refresh(course)

    # Auto-generate content outline
    await _generate_outline(course.id, db)

    # Reload with relations
    result = await db.execute(
        select(Course)
        .options(selectinload(Course.topic), selectinload(Course.scene), selectinload(Course.nodes))
        .where(Course.id == course.id)
    )
    return result.scalar_one_or_none()


@router.post("/{course_id}/generate", response_model=CourseResponse)
async def regenerate_content(course_id: int, request: GenerateContentRequest, db: AsyncSession = Depends(get_db)):
    """Regenerate course content using Claude AI."""
    result = await db.execute(
        select(Course)
        .options(selectinload(Course.topic), selectinload(Course.scene))
        .where(Course.id == course_id)
    )
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # Delete existing nodes
    nodes_result = await db.execute(select(Node).where(Node.course_id == course_id))
    for node in nodes_result.scalars().all():
        await db.delete(node)
    await db.commit()

    # Generate new outline
    await _generate_outline(course_id, db, request.custom_instructions)

    await db.refresh(course)
    result = await db.execute(
        select(Course)
        .options(selectinload(Course.topic), selectinload(Course.scene), selectinload(Course.nodes))
        .where(Course.id == course_id)
    )
    return result.scalar_one_or_none()


@router.post("/{course_id}/nodes", response_model=NodeResponse)
async def add_node(course_id: int, data: NodeCreate, db: AsyncSession = Depends(get_db)):
    """Add a custom node to the course."""
    course_result = await db.execute(select(Course).where(Course.id == course_id))
    if not course_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Course not found")

    node = Node(course_id=course_id, **data.model_dump())
    db.add(node)
    await db.commit()
    await db.refresh(node)
    return node


@router.put("/nodes/{node_id}", response_model=NodeResponse)
async def update_node(node_id: int, data: NodeUpdate, db: AsyncSession = Depends(get_db)):
    """Update a node's content."""
    result = await db.execute(select(Node).where(Node.id == node_id))
    node = result.scalar_one_or_none()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(node, key, value)

    await db.commit()
    await db.refresh(node)
    return node


@router.delete("/nodes/{node_id}")
async def delete_node(node_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Node).where(Node.id == node_id))
    node = result.scalar_one_or_none()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    await db.delete(node)
    await db.commit()
    return {"message": "Node deleted"}


@router.post("/nodes/{node_id}/generate", response_model=NodeResponse)
async def regenerate_node(node_id: int, custom_instructions: str = None, db: AsyncSession = Depends(get_db)):
    """Regenerate content for a specific node."""
    result = await db.execute(
        select(Node).options(selectinload(Node.course).selectinload(Course.topic), selectinload(Node.course).selectinload(Course.scene)).where(Node.id == node_id)
    )
    node = result.scalar_one_or_none()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")

    course = node.course
    content = await generate_node_content(
        course.topic.name, course.scene.name, node.title, custom_instructions
    )

    node.content = content.get("content", node.content)
    node.video_prompt = content.get("video_prompt", node.video_prompt)
    await db.commit()
    await db.refresh(node)
    return node


@router.put("/{course_id}/nodes/reorder")
async def reorder_nodes(course_id: int, reorderings: list[NodeReorder], db: AsyncSession = Depends(get_db)):
    """Reorder nodes within a course."""
    for r in reorderings:
        result = await db.execute(
            select(Node).where(Node.id == r.node_id, Node.course_id == course_id)
        )
        node = result.scalar_one_or_none()
        if node:
            node.order_index = r.new_order_index
            if r.new_parent_id is not None:
                node.parent_id = r.new_parent_id
    await db.commit()
    return {"message": "Nodes reordered"}


async def _generate_outline(course_id: int, db: AsyncSession, custom_instructions: str = None):
    """Internal: generate course outline using MiMo AI."""
    result = await db.execute(
        select(Course)
        .options(selectinload(Course.topic), selectinload(Course.scene))
        .where(Course.id == course_id)
    )
    course = result.scalar_one_or_none()

    try:
        outline = await generate_course_outline(
            course.topic.name,
            course.topic.description or "",
            course.scene.name,
            course.scene.style_prompt or "",
        )
    except Exception as e:
        # MiMo 调用失败时，生成默认节点避免空课程
        import logging
        logging.error(f"MiMo content generation failed: {e}")
        outline = _fallback_outline(course.topic.name, course.scene.name)

    order = 0
    for item in outline:
        order += 1
        parent_node = Node(
            course_id=course_id,
            title=item["title"],
            content=item.get("content", ""),
            video_prompt=item.get("video_prompt", ""),
            order_index=order,
        )
        db.add(parent_node)
        await db.flush()  # Get parent ID

        for child in item.get("children", []):
            order += 1
            child_node = Node(
                course_id=course_id,
                parent_id=parent_node.id,
                title=child["title"],
                content=child.get("content", ""),
                video_prompt=child.get("video_prompt", ""),
                order_index=order,
            )
            db.add(child_node)

    course.status = CourseStatus.DRAFT
    await db.commit()


def _fallback_outline(topic_name: str, scene_name: str) -> list[dict]:
    """MiMo 失败时的兜底内容"""
    return [
        {
            "title": f"{topic_name} - 引言",
            "content": f"欢迎来到{scene_name}，今天我们将一起探索{topic_name}的奥秘。",
            "video_prompt": f"First-person walking into a {scene_name}, cinematic lighting, slow pan forward, welcoming atmosphere",
            "children": [],
        },
        {
            "title": f"{topic_name} - 概述",
            "content": f"让我们首先了解{topic_name}的基本概念和历史背景。",
            "video_prompt": f"First-person perspective in {scene_name}, looking at main exhibit, soft lighting, detailed surroundings",
            "children": [],
        },
        {
            "title": f"{topic_name} - 详细介绍",
            "content": f"接下来深入了解{topic_name}的核心内容和重要意义。",
            "video_prompt": f"First-person walkthrough in {scene_name}, moving between exhibits, immersive cinematic experience",
            "children": [],
        },
        {
            "title": f"{topic_name} - 总结",
            "content": f"通过这次参观，我们对{topic_name}有了更全面的认识。",
            "video_prompt": f"First-person view slowly zooming out from {scene_name}, golden hour lighting, reflective ending",
            "children": [],
        },
    ]
