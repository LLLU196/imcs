from datetime import date, datetime

from pydantic import BaseModel


class SceneStat(BaseModel):
    scene: str
    calls: int
    tokens: int


class MonitorOverview(BaseModel):
    stat_date: date
    total_calls: int
    success_calls: int
    failed_calls: int
    total_tokens: int
    avg_latency_ms: int
    rag_queries: int
    rag_avg_latency_ms: int
    scenes: list[SceneStat]


class AiCallLogOut(BaseModel):
    id: int
    trace_id: str
    scene: str
    model: str
    user_id: int | None = None
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: int
    status: str
    error: str | None = None
    created_at: datetime


class RagLogOut(BaseModel):
    id: int
    trace_id: str
    query: str
    hit_titles: list[str]
    hit_count: int
    latency_ms: int
    status: str
    error: str | None = None
    created_at: datetime
