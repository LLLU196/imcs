import time
import uuid
from dataclasses import dataclass, field

from sqlalchemy import select

from app.core.config import settings
from app.core.logging import get_logger
from app.infra.database import AsyncSessionFactory
from app.infra.milvus import build_reranker, get_vector_store
from app.rag.models import ParentChunk

logger = get_logger(__name__)


@dataclass(slots=True)
class RetrievedChunk:
    kb_id: int
    title: str
    section_path: list[str] = field(default_factory=list)
    content: str = ""


def _build_expr(category: str | None, kb_ids: list[int] | None) -> str | None:
    conditions = []
    if category:
        conditions.append(f'category == "{category}"')
    if kb_ids:
        conditions.append(f"kb_id in [{', '.join(str(item) for item in kb_ids)}]")
    return " and ".join(conditions) if conditions else None


async def retrieve(
    query: str,
    *,
    top_k: int | None = None,
    category: str | None = None,
    kb_ids: list[int] | None = None,
) -> list[RetrievedChunk]:
    """混合检索 + 重排 + 父块回填。"""
    started = time.perf_counter()
    trace_id = uuid.uuid4().hex[:16]
    top_k = top_k or settings.rag.top_k

    store = get_vector_store()
    try:
        children = await store.asimilarity_search(
            query,
            k=top_k,
            fetch_k=max(settings.rag.fetch_k, top_k * 2),
            expr=_build_expr(category, kb_ids),
            reranker=build_reranker(query),
        )
    except Exception as exc:
        logger.warning("向量检索失败", error=str(exc), query=query[:50])
        await _log(query, [], int((time.perf_counter() - started) * 1000), trace_id, str(exc))
        return []

    parent_ids: list[int] = []
    for child in children:
        parent_id = child.metadata.get("parent_id")
        if parent_id and parent_id not in parent_ids:
            parent_ids.append(parent_id)

    if not parent_ids:
        await _log(query, [], int((time.perf_counter() - started) * 1000), trace_id)
        return []

    async with AsyncSessionFactory() as session:
        rows = await session.scalars(select(ParentChunk).where(ParentChunk.id.in_(parent_ids)))

    parent_map = {row.id: row for row in rows}
    result = [
        RetrievedChunk(
            kb_id=parent_map[pid].kb_id,
            title=parent_map[pid].title,
            section_path=parent_map[pid].section_path or [],
            content=parent_map[pid].content,
        )
        for pid in parent_ids
        if pid in parent_map
    ]

    latency = int((time.perf_counter() - started) * 1000)
    await _log(query, [chunk.title for chunk in result], latency, trace_id)
    return result


async def _log(query: str, hits: list[str], latency_ms: int, trace_id: str, error: str | None = None) -> None:
    from app.modules.monitor.models import RagLog

    try:
        async with AsyncSessionFactory() as session:
            session.add(
                RagLog(
                    trace_id=trace_id,
                    query=query[:500],
                    hit_titles=hits,
                    hit_count=len(hits),
                    latency_ms=latency_ms,
                    status="failed" if error else "success",
                    error=(error or "")[:500] or None,
                )
            )
            await session.commit()
    except Exception:
        pass
