from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_roles
from app.infra.database import get_session
from app.modules.auth.models import Role, User
from app.modules.knowledge.schemas import KnowledgeDocIn, KnowledgeDocOut, RagHit, RagQueryIn
from app.modules.knowledge.service import KnowledgeService

router = APIRouter(prefix="/api/knowledge", tags=["知识库"])


@router.get("", response_model=list[KnowledgeDocOut], summary="文档列表")
async def list_docs(
    _: User = Depends(require_roles(Role.ADMIN.value, Role.DOCTOR.value)),
    session: AsyncSession = Depends(get_session),
):
    return await KnowledgeService(session).list_docs()


@router.post("", summary="新增文档并入库")
async def create_doc(
    payload: KnowledgeDocIn,
    user: User = Depends(require_roles(Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    doc = await KnowledgeService(session).create(payload, user.id)
    return {"id": doc.id, "status": doc.status}


@router.delete("/{doc_id}", summary="删除文档")
async def delete_doc(
    doc_id: int,
    _: User = Depends(require_roles(Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    await KnowledgeService(session).delete(doc_id)
    return {"message": "文档已删除"}


@router.post("/{doc_id}/reindex", summary="重新入库")
async def reindex(
    doc_id: int,
    _: User = Depends(require_roles(Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    await KnowledgeService(session).reindex(doc_id)
    return {"message": "已提交重新入库"}


@router.post("/search", response_model=list[RagHit], summary="知识库检索")
async def search(
    payload: RagQueryIn,
    _: User = Depends(require_roles(Role.DOCTOR.value, Role.ADMIN.value, Role.LAB.value)),
):
    from app.rag.retriever import retrieve

    chunks = await retrieve(payload.query, top_k=payload.top_k, category=payload.category)
    return [
        {
            "kb_id": chunk.kb_id,
            "title": chunk.title,
            "section_path": chunk.section_path,
            "content": chunk.content,
        }
        for chunk in chunks
    ]
