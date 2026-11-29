from datetime import datetime

from pydantic import BaseModel, Field


class KnowledgeDocIn(BaseModel):
    title: str = Field(max_length=200)
    category: str = "诊疗指南"
    department_id: int | None = None
    content: str = Field(min_length=1)


class KnowledgeDocOut(BaseModel):
    id: int
    title: str
    category: str
    department_id: int | None = None
    department_name: str | None = None
    file_name: str
    status: str
    status_label: str = ""
    chunk_count: int
    error_msg: str | None = None
    created_at: datetime


class RagHit(BaseModel):
    kb_id: int
    title: str
    section_path: list[str]
    content: str


class RagQueryIn(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    category: str | None = None
    top_k: int = Field(default=5, ge=1, le=10)
