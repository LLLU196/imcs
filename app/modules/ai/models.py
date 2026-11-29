
from sqlalchemy import BigInteger, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, IdMixin, TimestampMixin


class ChatThread(Base, IdMixin, TimestampMixin):
    __tablename__ = "chat_threads"

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), index=True)
    thread_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(80), default="新的咨询")
    last_message: Mapped[str | None] = mapped_column(Text, default=None)
