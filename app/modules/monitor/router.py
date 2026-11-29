from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_roles
from app.infra.database import get_session
from app.modules.auth.models import Role, User
from app.modules.monitor.schemas import AiCallLogOut, MonitorOverview, RagLogOut
from app.modules.monitor.service import MonitorService

router = APIRouter(prefix="/api/monitor", tags=["AI 运行监控"])

admin_only = require_roles(Role.ADMIN.value)


@router.get("/overview", response_model=MonitorOverview, summary="当日调用概览")
async def overview(
    stat_date: date | None = None,
    _: User = Depends(admin_only),
    session: AsyncSession = Depends(get_session),
):
    return await MonitorService(session).overview(stat_date)


@router.get("/ai-logs", response_model=list[AiCallLogOut], summary="模型调用日志")
async def ai_logs(
    limit: int = 50,
    _: User = Depends(admin_only),
    session: AsyncSession = Depends(get_session),
):
    return await MonitorService(session).ai_logs(limit)


@router.get("/rag-logs", response_model=list[RagLogOut], summary="检索日志")
async def rag_logs(
    limit: int = 50,
    _: User = Depends(admin_only),
    session: AsyncSession = Depends(get_session),
):
    return await MonitorService(session).rag_logs(limit)
