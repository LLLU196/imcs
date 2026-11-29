from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import STATUS_LABELS, DocStatus
from app.core.exceptions import NotFoundError
from app.modules.catalog.models import Department
from app.modules.knowledge.models import KnowledgeDoc
from app.modules.knowledge.schemas import KnowledgeDocIn


class KnowledgeService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, payload: KnowledgeDocIn, user_id: int | None) -> KnowledgeDoc:
        doc = KnowledgeDoc(
            title=payload.title,
            category=payload.category,
            department_id=payload.department_id,
            file_name=f"{payload.title}.md",
            content=payload.content,
            status=DocStatus.PENDING.value,
            uploaded_by=user_id,
        )
        self.session.add(doc)
        await self.session.commit()
        await self.session.refresh(doc)

        from app.tasks.knowledge_tasks import enqueue_ingest

        enqueue_ingest(doc.id)
        return doc

    async def list_docs(self) -> list[dict]:
        rows = await self.session.execute(
            select(KnowledgeDoc, Department.name)
            .outerjoin(Department, Department.id == KnowledgeDoc.department_id)
            .order_by(KnowledgeDoc.id.desc())
        )
        return [
            {
                "id": doc.id,
                "title": doc.title,
                "category": doc.category,
                "department_id": doc.department_id,
                "department_name": dept_name,
                "file_name": doc.file_name,
                "status": doc.status,
                "status_label": STATUS_LABELS["doc"].get(doc.status, doc.status),
                "chunk_count": doc.chunk_count,
                "error_msg": doc.error_msg,
                "created_at": doc.created_at,
            }
            for doc, dept_name in rows.all()
        ]

    async def get(self, doc_id: int) -> KnowledgeDoc:
        doc = await self.session.get(KnowledgeDoc, doc_id)
        if not doc:
            raise NotFoundError("文档不存在")
        return doc

    async def mark_status(self, doc_id: int, status: str, chunk_count: int = 0, error: str | None = None) -> None:
        doc = await self.session.get(KnowledgeDoc, doc_id)
        if not doc:
            return
        doc.status = status
        if chunk_count:
            doc.chunk_count = chunk_count
        doc.error_msg = (error or "")[:500] or None
        await self.session.commit()

    async def delete(self, doc_id: int) -> None:
        from app.rag.pipeline import delete_document

        doc = await self.get(doc_id)
        await delete_document(doc_id)
        await self.session.delete(doc)
        await self.session.commit()

    async def reindex(self, doc_id: int) -> None:
        doc = await self.get(doc_id)
        doc.status = DocStatus.PENDING.value
        doc.error_msg = None
        await self.session.commit()

        from app.tasks.knowledge_tasks import enqueue_ingest

        enqueue_ingest(doc.id)
