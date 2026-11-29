import secrets
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import (
    STATUS_LABELS,
    AppointmentStatus,
    BillCategory,
    BillStatus,
    EncounterStatus,
)
from app.core.exceptions import BusinessError, NotFoundError, PermissionDeniedError
from app.modules.appointment.models import Appointment
from app.modules.appointment.schemas import AppointmentIn
from app.modules.auth.models import User
from app.modules.billing.models import Bill
from app.modules.catalog.models import Department, Doctor, Schedule
from app.modules.encounter.models import Encounter


def _no(prefix: str) -> str:
    return f"{prefix}{date.today():%Y%m%d}{secrets.randbelow(9000) + 1000}"


class AppointmentService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def _doctor_of_user(self, user_id: int) -> Doctor:
        doctor = await self.session.scalar(select(Doctor).where(Doctor.user_id == user_id))
        if not doctor:
            raise NotFoundError("当前账号未绑定医生档案")
        return doctor

    async def book(self, patient: User, payload: AppointmentIn) -> Appointment:
        schedule = await self.session.scalar(
            select(Schedule).where(Schedule.id == payload.schedule_id).with_for_update()
        )
        if not schedule:
            raise NotFoundError("号源不存在")
        if schedule.status != "open":
            raise BusinessError("该号源已停诊")
        if schedule.booked_slots >= schedule.total_slots:
            raise BusinessError("该号源已约满")

        duplicate = await self.session.scalar(
            select(Appointment).where(
                Appointment.patient_id == patient.id,
                Appointment.schedule_id == schedule.id,
                Appointment.status != AppointmentStatus.CANCELLED.value,
            )
        )
        if duplicate:
            raise BusinessError("您已预约该时段，请勿重复挂号")

        doctor = await self.session.get(Doctor, schedule.doctor_id)
        if not doctor:
            raise NotFoundError("医生不存在")

        schedule.booked_slots += 1
        if schedule.booked_slots >= schedule.total_slots:
            schedule.status = "full"

        appointment = Appointment(
            appointment_no=_no("GH"),
            patient_id=patient.id,
            patient_name=patient.full_name,
            department_id=doctor.department_id,
            doctor_id=doctor.id,
            schedule_id=schedule.id,
            visit_date=schedule.work_date,
            period=schedule.period,
            queue_no=schedule.booked_slots,
            source=payload.source,
            symptom=payload.symptom,
            triage_summary=payload.triage_summary,
        )
        self.session.add(appointment)
        await self.session.flush()

        self.session.add(
            Bill(
                bill_no=_no("SF"),
                patient_id=patient.id,
                appointment_id=appointment.id,
                category=BillCategory.REGISTRATION.value,
                amount=doctor.reg_fee,
                status=BillStatus.UNPAID.value,
                title=f"{doctor.title}挂号费",
            )
        )
        await self.session.commit()
        await self.session.refresh(appointment)
        return appointment

    async def _rows(self, stmt):
        result = await self.session.execute(
            stmt.join(Department, Department.id == Appointment.department_id)
            .join(Doctor, Doctor.id == Appointment.doctor_id)
            .join(User, User.id == Doctor.user_id)
            .add_columns(Department.name, User.full_name, Doctor.title, Doctor.reg_fee)
        )
        raw_rows = result.all()

        bill_map: dict[int, str] = {}
        appointment_ids = [row[0].id for row in raw_rows]
        if appointment_ids:
            bills = await self.session.scalars(
                select(Bill).where(
                    Bill.appointment_id.in_(appointment_ids),
                    Bill.category == BillCategory.REGISTRATION.value,
                )
            )
            bill_map = {bill.appointment_id: bill.status for bill in bills}

        rows = []
        for row in raw_rows:
            appointment: Appointment = row[0]
            rows.append(
                {
                    "id": appointment.id,
                    "appointment_no": appointment.appointment_no,
                    "patient_id": appointment.patient_id,
                    "patient_name": appointment.patient_name,
                    "department_id": appointment.department_id,
                    "department_name": row[1],
                    "doctor_id": appointment.doctor_id,
                    "doctor_name": row[2],
                    "doctor_title": row[3],
                    "visit_date": appointment.visit_date,
                    "period": appointment.period,
                    "queue_no": appointment.queue_no,
                    "status": appointment.status,
                    "status_label": STATUS_LABELS["appointment"].get(appointment.status, appointment.status),
                    "source": appointment.source,
                    "symptom": appointment.symptom,
                    "triage_summary": appointment.triage_summary,
                    "reg_fee": row[4],
                    "bill_status": bill_map.get(appointment.id),
                }
            )
        return rows

    async def list_mine(self, patient_id: int) -> list[dict]:
        stmt = select(Appointment).where(Appointment.patient_id == patient_id).order_by(
            Appointment.visit_date.desc(), Appointment.id.desc()
        )
        return await self._rows(stmt)

    async def list_all(self, visit_date: date | None = None, status: str | None = None) -> list[dict]:
        stmt = select(Appointment).order_by(Appointment.visit_date.desc(), Appointment.id.desc())
        if visit_date:
            stmt = stmt.where(Appointment.visit_date == visit_date)
        if status:
            stmt = stmt.where(Appointment.status == status)
        return await self._rows(stmt)

    async def detail(self, appointment_id: int) -> dict:
        stmt = select(Appointment).where(Appointment.id == appointment_id)
        rows = await self._rows(stmt)
        if not rows:
            raise NotFoundError("预约记录不存在")
        return rows[0]

    async def cancel(self, appointment_id: int, user: User) -> None:
        appointment = await self.session.get(Appointment, appointment_id)
        if not appointment:
            raise NotFoundError("预约记录不存在")
        if appointment.patient_id != user.id and user.role != "admin":
            raise PermissionDeniedError("只能取消本人的预约")
        if appointment.status != AppointmentStatus.WAITING.value:
            raise BusinessError("当前状态不可取消")

        appointment.status = AppointmentStatus.CANCELLED.value
        schedule = await self.session.get(Schedule, appointment.schedule_id)
        if schedule:
            schedule.booked_slots = max(schedule.booked_slots - 1, 0)
            if schedule.status == "full" and schedule.booked_slots < schedule.total_slots:
                schedule.status = "open"

        bill = await self.session.scalar(
            select(Bill).where(
                Bill.appointment_id == appointment.id,
                Bill.category == BillCategory.REGISTRATION.value,
            )
        )
        if bill and bill.status == BillStatus.UNPAID.value:
            bill.status = BillStatus.REFUNDED.value

        await self.session.commit()

    async def doctor_queue(self, user: User, visit_date: date | None = None) -> list[dict]:
        doctor = await self._doctor_of_user(user.id)
        stmt = select(Appointment).where(
            Appointment.doctor_id == doctor.id,
            Appointment.visit_date == (visit_date or date.today()),
        ).order_by(Appointment.queue_no)
        return await self._rows(stmt)

    async def start_consult(self, appointment_id: int, user: User) -> Encounter:
        appointment = await self.session.get(Appointment, appointment_id)
        if not appointment:
            raise NotFoundError("预约记录不存在")

        doctor = await self._doctor_of_user(user.id)
        if appointment.doctor_id != doctor.id:
            raise PermissionDeniedError("只能接诊本人的号源")
        if appointment.status == AppointmentStatus.CANCELLED.value:
            raise BusinessError("该预约已取消")

        appointment.status = AppointmentStatus.CONSULTING.value
        encounter = await self.session.scalar(
            select(Encounter).where(Encounter.appointment_id == appointment.id)
        )
        if not encounter:
            encounter = Encounter(
                appointment_id=appointment.id,
                patient_id=appointment.patient_id,
                doctor_id=doctor.id,
                status=EncounterStatus.DRAFT.value,
            )
            self.session.add(encounter)
        await self.session.commit()
        await self.session.refresh(encounter)
        return encounter
