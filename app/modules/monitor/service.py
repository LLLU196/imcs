from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.monitor.models import AiCallLog, RagLog


class MonitorService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def overview(self, stat_date: date | None = None) -> dict:
        target = stat_date or date.today()

        totals = (
            await self.session.execute(
                select(
                    func.count(AiCallLog.id),
                    func.coalesce(func.sum(AiCallLog.total_tokens), 0),
                    func.coalesce(func.avg(AiCallLog.latency_ms), 0),
                ).where(func.date(AiCallLog.created_at) == target)
            )
        ).one()

        success = await self.session.scalar(
            select(func.count(AiCallLog.id)).where(
                func.date(AiCallLog.created_at) == target, AiCallLog.status == "success"
            )
        )
        failed = await self.session.scalar(
            select(func.count(AiCallLog.id)).where(
                func.date(AiCallLog.created_at) == target, AiCallLog.status == "failed"
            )
        )

        scene_rows = (
            await self.session.execute(
                select(AiCallLog.scene, func.count(AiCallLog.id), func.coalesce(func.sum(AiCallLog.total_tokens), 0))
                .where(func.date(AiCallLog.created_at) == target)
                .group_by(AiCallLog.scene)
            )
        ).all()

        rag_total, rag_latency = (
            await self.session.execute(
                select(
                    func.count(RagLog.id),
                    func.coalesce(func.avg(RagLog.latency_ms), 0),
                ).where(func.date(RagLog.created_at) == target)
            )
        ).one()

        return {
            "stat_date": target,
            "total_calls": int(totals[0]),
            "success_calls": int(success or 0),
            "failed_calls": int(failed or 0),
            "total_tokens": int(totals[1]),
            "avg_latency_ms": int(totals[2]),
            "rag_queries": int(rag_total),
            "rag_avg_latency_ms": int(rag_latency),
            "scenes": [
                {"scene": scene, "calls": int(calls), "tokens": int(tokens)}
                for scene, calls, tokens in scene_rows
            ],
        }

    async def ai_logs(self, limit: int = 50) -> list[AiCallLog]:
        return list(
            await self.session.scalars(select(AiCallLog).order_by(AiCallLog.id.desc()).limit(limit))
        )

    async def rag_logs(self, limit: int = 50) -> list[RagLog]:
        return list(await self.session.scalars(select(RagLog).order_by(RagLog.id.desc()).limit(limit)))
