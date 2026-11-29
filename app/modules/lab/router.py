from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.infra.database import get_session
from app.modules.auth.models import Role, User
from app.modules.lab.schemas import LabOrderIn, LabOrderOut, LabReportIn, LabReportOut
from app.modules.lab.service import LabService

router = APIRouter(prefix="/api/lab", tags=["检验检查"])


@router.post("/orders", summary="医生开具检查")
async def create_order(
    payload: LabOrderIn,
    user: User = Depends(require_roles(Role.DOCTOR.value)),
    session: AsyncSession = Depends(get_session),
):
    order = await LabService(session).create_order(user, payload)
    return {"id": order.id, "order_no": order.order_no}


@router.get("/orders", response_model=list[LabOrderOut], summary="检查申请列表")
async def list_orders(
    status: str | None = None,
    _: User = Depends(require_roles(Role.LAB.value, Role.DOCTOR.value, Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    return await LabService(session).list_orders(status)


@router.get("/orders/by-encounter/{encounter_id}", response_model=list[LabOrderOut], summary="就诊的检查单")
async def orders_of_encounter(
    encounter_id: int,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await LabService(session).orders_of_encounter(encounter_id)


@router.post("/orders/{order_id}/sample", summary="确认采样")
async def sample(
    order_id: int,
    _: User = Depends(require_roles(Role.LAB.value)),
    session: AsyncSession = Depends(get_session),
):
    await LabService(session).sample(order_id)
    return {"message": "已确认采样"}


@router.post("/reports", summary="录入检查报告")
async def create_report(
    payload: LabReportIn,
    user: User = Depends(require_roles(Role.LAB.value)),
    session: AsyncSession = Depends(get_session),
):
    report = await LabService(session).create_report(user, payload)
    return {"id": report.id, "report_no": report.report_no, "status": report.status}


@router.get("/reports", response_model=list[LabReportOut], summary="报告列表")
async def list_reports(
    patient_id: int | None = None,
    status: str | None = None,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await LabService(session).list_reports(patient_id, status)


@router.get("/reports/mine", response_model=list[LabReportOut], summary="我的检查报告")
async def my_reports(
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    return await LabService(session).list_reports(patient_id=user.id)


@router.get("/reports/{report_id}", response_model=LabReportOut, summary="报告详情")
async def report_detail(
    report_id: int,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await LabService(session).get_report(report_id)
