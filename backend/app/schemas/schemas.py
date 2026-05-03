from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional
from app.models.models import CourseStatus, VideoTaskStatus


# Topic schemas
class TopicBase(BaseModel):
    name: str
    description: Optional[str] = None
    cover_image: Optional[str] = None


class TopicCreate(TopicBase):
    pass


class TopicResponse(TopicBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Scene schemas
class SceneBase(BaseModel):
    name: str
    description: Optional[str] = None
    cover_image: Optional[str] = None
    style_prompt: Optional[str] = None


class SceneCreate(SceneBase):
    pass


class SceneResponse(SceneBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Node schemas
class NodeBase(BaseModel):
    title: str
    content: Optional[str] = None
    video_prompt: Optional[str] = None
    parent_id: Optional[int] = None
    order_index: int = 0


class NodeCreate(NodeBase):
    pass


class NodeUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    video_prompt: Optional[str] = None
    order_index: Optional[int] = None


class NodeResponse(NodeBase):
    id: int
    course_id: int
    created_at: datetime
    children: list["NodeResponse"] = []

    @field_validator("children", mode="before")
    @classmethod
    def default_children(cls, v):
        return v or []

    class Config:
        from_attributes = True


# Course schemas
class CourseBase(BaseModel):
    title: str
    topic_id: int
    scene_id: int


class CourseCreate(CourseBase):
    pass


class CourseResponse(CourseBase):
    id: int
    status: CourseStatus
    created_at: datetime
    topic: Optional[TopicResponse] = None
    scene: Optional[SceneResponse] = None
    nodes: list[NodeResponse] = []

    class Config:
        from_attributes = True


# Video Task schemas
class VideoTaskResponse(BaseModel):
    id: int
    course_id: int
    status: VideoTaskStatus
    video_url: Optional[str] = None
    progress: int = 0
    error_message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Course generation request
class GenerateContentRequest(BaseModel):
    course_id: int
    custom_instructions: Optional[str] = None


# Node reorder
class NodeReorder(BaseModel):
    node_id: int
    new_order_index: int
    new_parent_id: Optional[int] = None
