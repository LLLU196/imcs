from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.common.enums import DocStatus
from app.common.models import Base, IdMixin, TimestampMixin


class KnowledgeDoc(Base, IdMixin, TimestampMixin):
    """知识库文档：诊疗指南、药品说明、检验参考区间等。"""

    __tablename__ = "knowledge_docs"

    title: Mapped[str] = mapped_column(String(200), index=True)
    category: Mapped[str] = mapped_column(String(50), default="诊疗指南", index=True)
    department_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("departments.id"), default=None
    )
    file_name: Mapped[str] = mapped_column(String(200), default="")
    content: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default=DocStatus.PENDING.value, index=True)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    error_msg: Mapped[str | None] = mapped_column(String(500), default=None)
    uploaded_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id"), default=None)
