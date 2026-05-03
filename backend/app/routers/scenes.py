from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.models import Scene
from app.schemas.schemas import SceneCreate, SceneResponse

router = APIRouter(prefix="/api/scenes", tags=["scenes"])

PRESET_SCENES = [
    {"name": "博物馆", "description": "现代博物馆展厅，明亮的灯光，精致的展品陈列", "cover_image": "/images/scenes/museum.jpg", "style_prompt": "A grand modern museum hall with marble floors, warm lighting, glass display cases, first-person walking perspective"},
    {"name": "古代宫殿", "description": "中国传统宫殿建筑，红墙金瓦，雕梁画栋", "cover_image": "/images/scenes/palace.jpg", "style_prompt": "An ancient Chinese palace interior with red pillars, golden ceiling decorations, ornate wood carvings, first-person perspective walking through"},
    {"name": "历史现场", "description": "还原历史场景，身临其境体验历史事件", "cover_image": "/images/scenes/historical.jpg", "style_prompt": "A historically accurate ancient Chinese scene recreated in vivid detail, immersive first-person perspective"},
    {"name": "科技展馆", "description": "现代科技展览馆，互动展示与全息投影", "cover_image": "/images/scenes/tech_expo.jpg", "style_prompt": "A futuristic technology exhibition hall with holographic displays, interactive screens, sleek modern design, first-person walkthrough"},
    {"name": "古代书房", "description": "文人墨客的书房，笔墨纸砚，书香四溢", "cover_image": "/images/scenes/study.jpg", "style_prompt": "A traditional Chinese scholar's study room with calligraphy brushes, ink stones, scrolls, wooden furniture, warm candlelight, first-person perspective"},
    {"name": "户外古迹", "description": "古代遗迹与自然景观的融合", "cover_image": "/images/scenes/ruins.jpg", "style_prompt": "Ancient Chinese ruins surrounded by nature, stone structures with weathered carvings, morning mist, cinematic first-person walkthrough"},
]


@router.get("/", response_model=list[SceneResponse])
async def list_scenes(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Scene))
    scenes = result.scalars().all()
    if not scenes:
        for s in PRESET_SCENES:
            scene = Scene(**s)
            db.add(scene)
        await db.commit()
        result = await db.execute(select(Scene))
        scenes = result.scalars().all()
    return scenes


@router.get("/{scene_id}", response_model=SceneResponse)
async def get_scene(scene_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Scene).where(Scene.id == scene_id))
    scene = result.scalar_one_or_none()
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    return scene


@router.post("/", response_model=SceneResponse)
async def create_scene(data: SceneCreate, db: AsyncSession = Depends(get_db)):
    scene = Scene(**data.model_dump())
    db.add(scene)
    await db.commit()
    await db.refresh(scene)
    return scene


@router.delete("/{scene_id}")
async def delete_scene(scene_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Scene).where(Scene.id == scene_id))
    scene = result.scalar_one_or_none()
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    await db.delete(scene)
    await db.commit()
    return {"message": "Scene deleted"}
