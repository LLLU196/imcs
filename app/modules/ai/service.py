from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.modules.ai.models import ChatThread


class ChatThreadService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, user_id: int, title: str, thread_id: str) -> ChatThread:
        thread = ChatThread(user_id=user_id, title=title[:60], thread_id=thread_id)
        self.session.add(thread)
        await self.session.commit()
        await self.session.refresh(thread)
        return thread

    async def list_mine(self, user_id: int) -> list[ChatThread]:
        return list(
            await self.session.scalars(
                select(ChatThread).where(ChatThread.user_id == user_id).order_by(ChatThread.id.desc())
            )
        )

    async def get_owned(self, user_id: int, thread_id: str) -> ChatThread:
        thread = await self.session.scalar(
            select(ChatThread).where(ChatThread.user_id == user_id, ChatThread.thread_id == thread_id)
        )
        if not thread:
            raise NotFoundError("会话不存在")
        return thread

    async def rename(self, user_id: int, thread_id: str, title: str) -> ChatThread:
        thread = await self.get_owned(user_id, thread_id)
        thread.title = title[:60]
        await self.session.commit()
        await self.session.refresh(thread)
        return thread

    async def delete(self, user_id: int, thread_id: str) -> None:
        thread = await self.get_owned(user_id, thread_id)
        await self.session.delete(thread)
        await self.session.commit()
