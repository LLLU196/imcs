from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_roles
from app.infra.database import get_session
from app.modules.auth.models import Role, User
from app.modules.billing.schemas import BillOut, BillSummary
from app.modules.billing.service import BillingService

router = APIRouter(prefix="/api/bills", tags=["收费"])


@router.get("", response_model=list[BillOut], summary="账单列表")
async def list_bills(
    status: str | None = None,
    keyword: str | None = None,
    bill_date: date | None = None,
    _: User = Depends(require_roles(Role.CASHIER.value, Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    return await BillingService(session).list_bills(status=status, keyword=keyword, bill_date=bill_date)


@router.get("/mine", response_model=list[BillOut], summary="我的待缴费账单")
async def my_bills(
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    return await BillingService(session).mine(user.id)


@router.get("/summary", response_model=BillSummary, summary="收费日报")
async def summary(
    bill_date: date | None = None,
    _: User = Depends(require_roles(Role.CASHIER.value, Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    return await BillingService(session).summary(bill_date)


@router.post("/{bill_id}/pay", response_model=BillOut, summary="确认收费")
async def pay(
    bill_id: int,
    user: User = Depends(require_roles(Role.CASHIER.value)),
    session: AsyncSession = Depends(get_session),
):
    service = BillingService(session)
    bill = await service.pay(bill_id, user)
    rows = await service.mine(bill.patient_id)
    return next(row for row in rows if row["id"] == bill.id)


@router.post("/{bill_id}/refund", response_model=BillOut, summary="退费")
async def refund(
    bill_id: int,
    user: User = Depends(require_roles(Role.CASHIER.value)),
    session: AsyncSession = Depends(get_session),
):
    service = BillingService(session)
    bill = await service.refund(bill_id, user)
    rows = await service.mine(bill.patient_id)
    return next(row for row in rows if row["id"] == bill.id)
