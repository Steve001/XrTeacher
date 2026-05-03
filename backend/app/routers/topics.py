from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.models import Topic
from app.schemas.schemas import TopicCreate, TopicResponse

router = APIRouter(prefix="/api/topics", tags=["topics"])

# Preloaded topics
PRESET_TOPICS = [
    {"name": "四大发明", "description": "中国古代四大发明：造纸术、印刷术、火药、指南针，对世界文明发展的深远影响", "cover_image": "/images/topics/four_inventions.jpg"},
    {"name": "丝绸之路", "description": "古代连接东西方的贸易与文化交流通道，从长安到罗马的壮阔旅程", "cover_image": "/images/topics/silk_road.jpg"},
    {"name": "万里长城", "description": "中国古代伟大的防御工程，跨越千年历史的世界文化遗产", "cover_image": "/images/topics/great_wall.jpg"},
    {"name": "唐诗宋词", "description": "中国古典文学的巅峰之作，领略诗词之美与文人情怀", "cover_image": "/images/topics/poetry.jpg"},
    {"name": "故宫博物院", "description": "明清两代的皇家宫殿，六百年历史的文化瑰宝", "cover_image": "/images/topics/forbidden_city.jpg"},
    {"name": "古代天文", "description": "中国古代天文学成就，从浑天仪到历法的智慧结晶", "cover_image": "/images/topics/astronomy.jpg"},
]


@router.on_event("startup")
async def seed_topics():
    pass


@router.get("/", response_model=list[TopicResponse])
async def list_topics(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Topic))
    topics = result.scalars().all()
    if not topics:
        # Seed preset topics
        for t in PRESET_TOPICS:
            topic = Topic(**t)
            db.add(topic)
        await db.commit()
        result = await db.execute(select(Topic))
        topics = result.scalars().all()
    return topics


@router.get("/{topic_id}", response_model=TopicResponse)
async def get_topic(topic_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Topic).where(Topic.id == topic_id))
    topic = result.scalar_one_or_none()
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")
    return topic


@router.post("/", response_model=TopicResponse)
async def create_topic(data: TopicCreate, db: AsyncSession = Depends(get_db)):
    topic = Topic(**data.model_dump())
    db.add(topic)
    await db.commit()
    await db.refresh(topic)
    return topic


@router.delete("/{topic_id}")
async def delete_topic(topic_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Topic).where(Topic.id == topic_id))
    topic = result.scalar_one_or_none()
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")
    await db.delete(topic)
    await db.commit()
    return {"message": "Topic deleted"}
