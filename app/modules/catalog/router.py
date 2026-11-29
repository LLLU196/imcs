from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.infra.database import get_session
from app.modules.auth.models import Role, User
from app.modules.catalog.schemas import (
    DepartmentIn,
    DepartmentOut,
    DoctorIn,
    DoctorOut,
    GenerateScheduleIn,
    ScheduleOut,
    ScheduleStatusIn,
)
from app.modules.catalog.service import CatalogService

router = APIRouter(tags=["科室与排班"])


@router.get("/api/departments", response_model=list[DepartmentOut], summary="科室列表")
async def list_departments(
    active_only: bool = True,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await CatalogService(session).list_departments(active_only)


@router.post("/api/departments", response_model=DepartmentOut, summary="新增科室")
async def create_department(
    payload: DepartmentIn,
    _: User = Depends(require_roles(Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    return await CatalogService(session).create_department(payload)


@router.put("/api/departments/{department_id}", response_model=DepartmentOut, summary="修改科室")
async def update_department(
    department_id: int,
    payload: DepartmentIn,
    _: User = Depends(require_roles(Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    return await CatalogService(session).update_department(department_id, payload)


@router.get("/api/doctors", response_model=list[DoctorOut], summary="医生列表")
async def list_doctors(
    department_id: int | None = None,
    keyword: str | None = None,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await CatalogService(session).list_doctors(department_id, keyword)


@router.post("/api/doctors", summary="新增医生档案")
async def create_doctor(
    payload: DoctorIn,
    _: User = Depends(require_roles(Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    doctor = await CatalogService(session).create_doctor(payload)
    return {"id": doctor.id, "message": "医生档案已创建"}


@router.get("/api/schedules", response_model=list[ScheduleOut], summary="号源查询")
async def list_schedules(
    doctor_id: int | None = None,
    department_id: int | None = None,
    work_date: date | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    only_available: bool = Query(default=False),
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await CatalogService(session).list_schedules(
        doctor_id=doctor_id,
        department_id=department_id,
        work_date=work_date,
        date_from=date_from,
        date_to=date_to,
        only_available=only_available,
    )


@router.post("/api/schedules/generate", summary="批量生成排班")
async def generate_schedules(
    payload: GenerateScheduleIn,
    _: User = Depends(require_roles(Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    count = await CatalogService(session).generate_schedules(payload)
    return {"created": count, "message": f"已生成 {count} 个号源"}


@router.put("/api/schedules/{schedule_id}/status", summary="停诊或恢复")
async def set_schedule_status(
    schedule_id: int,
    payload: ScheduleStatusIn,
    _: User = Depends(require_roles(Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    await CatalogService(session).set_status(schedule_id, payload.status)
    return {"message": "排班状态已更新"}
