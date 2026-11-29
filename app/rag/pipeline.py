from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from sqlalchemy import delete

from app.core.logging import get_logger
from app.infra.database import AsyncSessionFactory
from app.infra.milvus import get_vector_store
from app.rag.models import ParentChunk

logger = get_logger(__name__)

parent_splitter = MarkdownHeaderTextSplitter(
    headers_to_split_on=[("#", "h1"), ("##", "h2"), ("###", "h3"), ("####", "h4")],
    strip_headers=True,
)

child_splitter = RecursiveCharacterTextSplitter(
    chunk_size=400,
    chunk_overlap=60,
    separators=["\n\n", "\n", "。", "；", ";", "，", ","],
    keep_separator="end",
)


async def ingest_document(kb_id: int, title: str, content: str, category: str) -> int:
    """文档切成父子块：父块留存原文，子块进向量库。返回子块数量。"""
    async with AsyncSessionFactory() as session:
        await session.execute(delete(ParentChunk).where(ParentChunk.kb_id == kb_id))
        await session.commit()

        # 重新入库时先清掉旧向量，避免残留子块指向已删除的父块
        store = get_vector_store()
        try:
            store.delete(expr=f"kb_id == {kb_id}")
        except Exception as exc:
            logger.warning("清理旧向量失败", kb_id=kb_id, error=str(exc))

        parents = parent_splitter.split_text(content) or [Document(page_content=content, metadata={})]
        children: list[Document] = []

        for index, parent in enumerate(parents):
            section_path = [
                parent.metadata[key] for key in ("h1", "h2", "h3", "h4") if parent.metadata.get(key)
            ]
            # markdown 一级标题通常就是文档名，和 title 重复，去掉以免路径冗长
            if section_path and section_path[0] == title:
                section_path = section_path[1:] or [title]
            chunk = ParentChunk(
                kb_id=kb_id,
                title=title,
                category=category,
                section_path=section_path,
                content=parent.page_content,
                seq=index,
            )
            session.add(chunk)
            await session.flush()

            for piece in child_splitter.split_text(parent.page_content):
                if not piece.strip():
                    continue
                children.append(
                    Document(
                        page_content=piece,
                        metadata={
                            "parent_id": chunk.id,
                            "kb_id": kb_id,
                            "title": title,
                            "category": category,
                            "section": " > ".join(section_path),
                        },
                    )
                )
        await session.commit()

    if not children:
        return 0

    for start in range(0, len(children), 64):
        await store.aadd_documents(children[start : start + 64])

    logger.info("知识文档入库完成", kb_id=kb_id, parents=len(parents), children=len(children))
    return len(children)


async def delete_document(kb_id: int) -> None:
    store = get_vector_store()
    try:
        store.delete(expr=f"kb_id == {kb_id}")
    except Exception as exc:
        logger.warning("向量删除失败", kb_id=kb_id, error=str(exc))

    async with AsyncSessionFactory() as session:
        await session.execute(delete(ParentChunk).where(ParentChunk.kb_id == kb_id))
        await session.commit()
