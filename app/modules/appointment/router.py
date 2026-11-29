from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.infra.database import get_session
from app.modules.appointment.schemas import AppointmentIn, AppointmentOut
from app.modules.appointment.service import AppointmentService
from app.modules.auth.models import Role, User

router = APIRouter(prefix="/api/appointments", tags=["预约挂号"])


@router.post("", response_model=AppointmentOut, summary="预约挂号")
async def book(
    payload: AppointmentIn,
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    service = AppointmentService(session)
    appointment = await service.book(user, payload)
    return await service.detail(appointment.id)


@router.get("/mine", response_model=list[AppointmentOut], summary="我的预约")
async def my_appointments(
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    return await AppointmentService(session).list_mine(user.id)


@router.get("/queue", response_model=list[AppointmentOut], summary="医生待诊队列")
async def doctor_queue(
    visit_date: date | None = None,
    user: User = Depends(require_roles(Role.DOCTOR.value)),
    session: AsyncSession = Depends(get_session),
):
    return await AppointmentService(session).doctor_queue(user, visit_date)


@router.get("", response_model=list[AppointmentOut], summary="预约记录查询")
async def list_appointments(
    visit_date: date | None = None,
    status: str | None = None,
    _: User = Depends(require_roles(Role.ADMIN.value, Role.CASHIER.value)),
    session: AsyncSession = Depends(get_session),
):
    return await AppointmentService(session).list_all(visit_date, status)


@router.get("/{appointment_id}", response_model=AppointmentOut, summary="预约详情")
async def detail(
    appointment_id: int,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await AppointmentService(session).detail(appointment_id)


@router.post("/{appointment_id}/cancel", summary="取消预约")
async def cancel(
    appointment_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await AppointmentService(session).cancel(appointment_id, user)
    return {"message": "预约已取消"}


@router.post("/{appointment_id}/start", summary="开始接诊")
async def start_consult(
    appointment_id: int,
    user: User = Depends(require_roles(Role.DOCTOR.value)),
    session: AsyncSession = Depends(get_session),
):
    encounter = await AppointmentService(session).start_consult(appointment_id, user)
    return {"encounter_id": encounter.id, "status": encounter.status}
