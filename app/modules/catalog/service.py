from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import ScheduleStatus
from app.core.exceptions import BusinessError, NotFoundError
from app.modules.auth.models import Role, User
from app.modules.catalog.models import Department, Doctor, Schedule
from app.modules.catalog.schemas import DepartmentIn, DoctorIn, GenerateScheduleIn


class CatalogService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_departments(self, active_only: bool = True) -> list[Department]:
        stmt = select(Department).order_by(Department.id)
        if active_only:
            stmt = stmt.where(Department.is_active.is_(True))
        return list(await self.session.scalars(stmt))

    async def create_department(self, payload: DepartmentIn) -> Department:
        exists = await self.session.scalar(select(Department).where(Department.code == payload.code))
        if exists:
            raise BusinessError("科室编码已存在")
        department = Department(**payload.model_dump())
        self.session.add(department)
        await self.session.commit()
        await self.session.refresh(department)
        return department

    async def update_department(self, department_id: int, payload: DepartmentIn) -> Department:
        department = await self.session.get(Department, department_id)
        if not department:
            raise NotFoundError("科室不存在")
        for field, value in payload.model_dump().items():
            setattr(department, field, value)
        await self.session.commit()
        await self.session.refresh(department)
        return department

    async def _doctor_rows(self, department_id: int | None = None, keyword: str | None = None):
        stmt = (
            select(Doctor, User.full_name, Department.name)
            .join(User, User.id == Doctor.user_id)
            .join(Department, Department.id == Doctor.department_id)
            .where(Doctor.is_active.is_(True))
            .order_by(Doctor.id)
        )
        if department_id:
            stmt = stmt.where(Doctor.department_id == department_id)
        if keyword:
            stmt = stmt.where(Department.name.ilike(f"%{keyword}%") | User.full_name.ilike(f"%{keyword}%"))
        return list((await self.session.execute(stmt)).all())

    async def list_doctors(self, department_id: int | None = None, keyword: str | None = None) -> list[dict]:
        rows = await self._doctor_rows(department_id, keyword)
        return [
            {
                "id": doctor.id,
                "user_id": doctor.user_id,
                "name": name,
                "department_id": doctor.department_id,
                "department_name": dept_name,
                "title": doctor.title,
                "specialty": doctor.specialty,
                "intro": doctor.intro,
                "reg_fee": doctor.reg_fee,
                "is_active": doctor.is_active,
            }
            for doctor, name, dept_name in rows
        ]

    async def create_doctor(self, payload: DoctorIn) -> Doctor:
        user = await self.session.get(User, payload.user_id)
        if not user:
            raise NotFoundError("关联账号不存在")
        if user.role != Role.DOCTOR.value:
            raise BusinessError("只有医生角色可以创建医生档案")
        if await self.session.scalar(select(Doctor).where(Doctor.user_id == payload.user_id)):
            raise BusinessError("该账号已有医生档案")
        doctor = Doctor(**payload.model_dump())
        self.session.add(doctor)
        await self.session.commit()
        await self.session.refresh(doctor)
        return doctor

    async def generate_schedules(self, payload: GenerateScheduleIn) -> int:
        doctor = await self.session.get(Doctor, payload.doctor_id)
        if not doctor:
            raise NotFoundError("医生不存在")
        if payload.end_date < payload.start_date:
            raise BusinessError("结束日期不能早于开始日期")
        if (payload.end_date - payload.start_date).days > 30:
            raise BusinessError("单次最多生成 30 天排班")

        created = 0
        cursor = payload.start_date
        while cursor <= payload.end_date:
            for period in payload.periods:
                exists = await self.session.scalar(
                    select(Schedule).where(
                        Schedule.doctor_id == payload.doctor_id,
                        Schedule.work_date == cursor,
                        Schedule.period == period,
                    )
                )
                if exists:
                    continue
                self.session.add(
                    Schedule(
                        doctor_id=payload.doctor_id,
                        work_date=cursor,
                        period=period,
                        total_slots=payload.total_slots,
                    )
                )
                created += 1
            cursor += timedelta(days=1)
        await self.session.commit()
        return created

    async def list_schedules(
        self,
        *,
        doctor_id: int | None = None,
        department_id: int | None = None,
        work_date: date | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        only_available: bool = False,
    ) -> list[dict]:
        stmt = (
            select(Schedule, Doctor, User.full_name, Department)
            .join(Doctor, Doctor.id == Schedule.doctor_id)
            .join(User, User.id == Doctor.user_id)
            .join(Department, Department.id == Doctor.department_id)
            .where(Schedule.status != ScheduleStatus.CLOSED.value)
            .order_by(Schedule.work_date, Schedule.period, Schedule.doctor_id)
        )
        if doctor_id:
            stmt = stmt.where(Schedule.doctor_id == doctor_id)
        if department_id:
            stmt = stmt.where(Doctor.department_id == department_id)
        if work_date:
            stmt = stmt.where(Schedule.work_date == work_date)
        if date_from:
            stmt = stmt.where(Schedule.work_date >= date_from)
        if date_to:
            stmt = stmt.where(Schedule.work_date <= date_to)
        if only_available:
            stmt = stmt.where(Schedule.booked_slots < Schedule.total_slots)

        rows = (await self.session.execute(stmt)).all()
        return [
            {
                "id": schedule.id,
                "doctor_id": schedule.doctor_id,
                "doctor_name": doctor_name,
                "department_id": doctor.department_id,
                "department_name": department.name,
                "title": doctor.title,
                "work_date": schedule.work_date,
                "period": schedule.period,
                "total_slots": schedule.total_slots,
                "booked_slots": schedule.booked_slots,
                "remaining": max(schedule.total_slots - schedule.booked_slots, 0),
                "status": schedule.status,
                "reg_fee": doctor.reg_fee,
            }
            for schedule, doctor, doctor_name, department in rows
        ]

    async def set_status(self, schedule_id: int, status: str) -> Schedule:
        if status not in {item.value for item in ScheduleStatus}:
            raise BusinessError("无效的排班状态")
        schedule = await self.session.get(Schedule, schedule_id)
        if not schedule:
            raise NotFoundError("排班不存在")
        schedule.status = status
        await self.session.commit()
        await self.session.refresh(schedule)
        return schedule
