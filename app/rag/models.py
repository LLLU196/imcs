from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, IdMixin


class ParentChunk(Base, IdMixin):
    """父块原文，向量库里只存子块，命中后回到这里取上下文。"""

    __tablename__ = "knowledge_parent_chunks"

    kb_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("knowledge_docs.id"), index=True)
    title: Mapped[str] = mapped_column(String(200), default="")
    category: Mapped[str] = mapped_column(String(50), default="")
    section_path: Mapped[list[str]] = mapped_column(JSONB, default=list)
    content: Mapped[str] = mapped_column(Text)
    seq: Mapped[int] = mapped_column(Integer, default=0)
