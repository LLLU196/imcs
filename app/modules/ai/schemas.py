from datetime import datetime

from pydantic import BaseModel, Field


class ThreadCreateIn(BaseModel):
    title: str = Field(default="新的咨询", max_length=60)


class ThreadRenameIn(BaseModel):
    title: str = Field(max_length=60)


class ThreadOut(BaseModel):
    id: int
    thread_id: str
    title: str
    last_message: str | None = None
    created_at: datetime


class ChatIn(BaseModel):
    thread_id: str
    message: str = Field(min_length=1, max_length=1000)


class TriageIn(BaseModel):
    message: str = Field(min_length=2, max_length=500)
    thread_id: str | None = None
