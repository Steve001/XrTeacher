import httpx
import os
import asyncio
import logging
from dotenv import load_dotenv

logger = logging.getLogger("xrteacher.seedance")

load_dotenv()

SEEDANCE_API_KEY = os.getenv("SEEDANCE_API_KEY")
SEEDANCE_API_URL = os.getenv("SEEDANCE_API_URL", "https://ark.cn-beijing.volces.com/api/v3")
SEEDANCE_MODEL = "doubao-seedance-1-0-pro-250528"

# 占位图：不同场景对应的示例图片
PLACEHOLDER_IMAGES = {
    "博物馆": "https://ark-project.tos-cn-beijing.volces.com/doc_image/seepro_i2v.png",
    "古代宫殿": "https://ark-project.tos-cn-beijing.volces.com/doc_image/seepro_i2v.png",
    "历史现场": "https://ark-project.tos-cn-beijing.volces.com/doc_image/seepro_i2v.png",
    "科技展馆": "https://ark-project.tos-cn-beijing.volces.com/doc_image/seepro_i2v.png",
    "古代书房": "https://ark-project.tos-cn-beijing.volces.com/doc_image/seepro_i2v.png",
    "户外古迹": "https://ark-project.tos-cn-beijing.volces.com/doc_image/seepro_i2v.png",
}

DEFAULT_IMAGE_URL = "https://ark-project.tos-cn-beijing.volces.com/doc_image/seepro_i2v.png"


async def generate_video(prompt: str, scene_name: str = "", duration: int = 5, resolution: str = "1080p") -> dict:
    """Submit a video generation task to Seedance API (image-to-video)."""
    image_url = PLACEHOLDER_IMAGES.get(scene_name, DEFAULT_IMAGE_URL)
    full_prompt = f"{prompt} --resolution {resolution} --duration {duration} --camerafixed false --watermark true"

    logger.info(f"Seedance API request: model={SEEDANCE_MODEL}, image={image_url[:50]}...")
    logger.info(f"Prompt: {full_prompt[:100]}...")

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{SEEDANCE_API_URL}/contents/generations/tasks",
            headers={
                "Authorization": f"Bearer {SEEDANCE_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": SEEDANCE_MODEL,
                "content": [
                    {"type": "text", "text": full_prompt},
                    {"type": "image_url", "image_url": {"url": image_url}},
                ],
            },
        )
        logger.info(f"Seedance API response status: {response.status_code}")
        response.raise_for_status()
        data = response.json()
        logger.info(f"Seedance API response body: {data}")
        return data


async def check_video_status(task_id: str) -> dict:
    """Check the status of a video generation task."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            f"{SEEDANCE_API_URL}/contents/generations/tasks/{task_id}",
            headers={"Authorization": f"Bearer {SEEDANCE_API_KEY}"},
        )
        response.raise_for_status()
        data = response.json()
        logger.info(f"Task {task_id} status: {data.get('status', 'unknown')}")
        return data


async def wait_for_video(task_id: str, max_wait: int = 600, poll_interval: int = 10) -> dict:
    """Poll until video generation is complete."""
    elapsed = 0
    while elapsed < max_wait:
        status = await check_video_status(task_id)
        task_status = status.get("status", "")
        # 火山引擎常见状态: succeeded, failed, running, queued
        if task_status in ("succeeded", "failed", "completed"):
            return status
        await asyncio.sleep(poll_interval)
        elapsed += poll_interval
    return {"status": "failed", "error": "Video generation timed out"}


async def download_video(video_url: str, save_path: str) -> str:
    """Download a generated video to local storage."""
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.get(video_url)
        response.raise_for_status()
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        with open(save_path, "wb") as f:
            f.write(response.content)
    return save_path
