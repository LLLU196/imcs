from app.core.logging import get_logger
from app.core.loop import run_async
from app.tasks.celery_app import celery_app
from app.tasks.dispatch import is_eager, schedule_local

logger = get_logger(__name__)


async def ingest_document_async(doc_id: int) -> dict:
    from app.common.enums import DocStatus
    from app.infra.database import AsyncSessionFactory
    from app.modules.knowledge.models import KnowledgeDoc
    from app.modules.knowledge.service import KnowledgeService
    from app.rag.pipeline import ingest_document

    async with AsyncSessionFactory() as session:
        doc = await session.get(KnowledgeDoc, doc_id)
        if not doc:
            return {"doc_id": doc_id, "status": "missing"}

        service = KnowledgeService(session)
        await service.mark_status(doc_id, DocStatus.PROCESSING.value)
        try:
            count = await ingest_document(doc_id, doc.title, doc.content, doc.category)
        except Exception as exc:
            logger.warning("文档入库失败", doc_id=doc_id, error=str(exc))
            await service.mark_status(doc_id, DocStatus.FAILED.value, error=str(exc))
            return {"doc_id": doc_id, "status": "failed"}

        await service.mark_status(doc_id, DocStatus.READY.value, chunk_count=count)
        return {"doc_id": doc_id, "chunks": count, "status": "ready"}


@celery_app.task(name="knowledge.ingest")
def ingest_knowledge_task(doc_id: int) -> dict:
    return run_async(ingest_document_async(doc_id))


def enqueue_ingest(doc_id: int) -> None:
    if is_eager():
        schedule_local(ingest_document_async(doc_id))
        return
    try:
        ingest_knowledge_task.delay(doc_id)
    except Exception as exc:
        logger.warning("队列不可用，改为本地执行", doc_id=doc_id, error=str(exc))
        schedule_local(ingest_document_async(doc_id))
