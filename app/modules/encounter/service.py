from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import (
    AppointmentStatus,
    BillCategory,
    BillStatus,
    EncounterStatus,
)
from app.core.exceptions import BusinessError, NotFoundError, PermissionDeniedError
from app.modules.appointment.models import Appointment
from app.modules.auth.models import User
from app.modules.billing.models import Bill
from app.modules.catalog.models import Department, Doctor
from app.modules.encounter.models import Encounter
from app.modules.encounter.schemas import EncounterSaveIn, EncounterSubmitIn
from app.modules.patient.models import PatientProfile


class EncounterService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def _rows(self, stmt):
        result = await self.session.execute(
            stmt.join(Appointment, Appointment.id == Encounter.appointment_id)
            .join(Doctor, Doctor.id == Encounter.doctor_id)
            .join(User, User.id == Doctor.user_id)
            .join(Department, Department.id == Doctor.department_id)
            .add_columns(
                Appointment.patient_name,
                Appointment.visit_date,
                User.full_name,
                Department.name,
                Appointment.status,
            )
        )
        rows = []
        for row in result.all():
            encounter: Encounter = row[0]
            profile = await self.session.scalar(
                select(PatientProfile).where(PatientProfile.user_id == encounter.patient_id)
            )
            age = None
            if profile and profile.birth_date:
                today = date.today()
                age = today.year - profile.birth_date.year - (
                    (today.month, today.day) < (profile.birth_date.month, profile.birth_date.day)
                )
            rows.append(
                {
                    "id": encounter.id,
                    "appointment_id": encounter.appointment_id,
                    "patient_id": encounter.patient_id,
                    "patient_name": row[1],
                    "patient_gender": profile.gender if profile else None,
                    "patient_age": age,
                    "doctor_id": encounter.doctor_id,
                    "doctor_name": row[3],
                    "department_name": row[4],
                    "visit_date": row[2],
                    "chief_complaint": encounter.chief_complaint,
                    "present_illness": encounter.present_illness,
                    "past_history": encounter.past_history,
                    "examination": encounter.examination,
                    "diagnosis": encounter.diagnosis,
                    "treatment_advice": encounter.treatment_advice,
                    "status": encounter.status,
                    "submitted_at": encounter.submitted_at,
                }
            )
        return rows

    async def get(self, encounter_id: int) -> dict:
        rows = await self._rows(select(Encounter).where(Encounter.id == encounter_id))
        if not rows:
            raise NotFoundError("病历不存在")
        return rows[0]

    async def get_by_appointment(self, appointment_id: int) -> dict:
        rows = await self._rows(select(Encounter).where(Encounter.appointment_id == appointment_id))
        if not rows:
            raise NotFoundError("该预约还没有接诊记录")
        return rows[0]

    async def list_mine(self, patient_id: int) -> list[dict]:
        stmt = (
            select(Encounter)
            .where(Encounter.patient_id == patient_id)
            .order_by(Encounter.id.desc())
        )
        return await self._rows(stmt)

    async def save(self, encounter_id: int, payload: EncounterSaveIn, user: User) -> dict:
        encounter = await self.session.get(Encounter, encounter_id)
        if not encounter:
            raise NotFoundError("病历不存在")
        await self._assert_owner(encounter, user)
        if encounter.status == EncounterStatus.SUBMITTED.value:
            raise BusinessError("病历已提交，不能再修改")

        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(encounter, field, value)
        await self.session.commit()
        return await self.get(encounter_id)

    async def submit(self, encounter_id: int, payload: EncounterSubmitIn, user: User) -> dict:
        encounter = await self.session.get(Encounter, encounter_id)
        if not encounter:
            raise NotFoundError("病历不存在")
        await self._assert_owner(encounter, user)
        if encounter.status == EncounterStatus.SUBMITTED.value:
            raise BusinessError("病历已提交")
        if not payload.diagnosis:
            raise BusinessError("提交前必须填写诊断结论")

        for field, value in payload.model_dump(exclude={"treatment_fee"}, exclude_unset=True).items():
            setattr(encounter, field, value)
        encounter.status = EncounterStatus.SUBMITTED.value
        encounter.submitted_at = datetime.now(UTC)

        appointment = await self.session.get(Appointment, encounter.appointment_id)
        if appointment:
            appointment.status = AppointmentStatus.FINISHED.value

        if payload.treatment_fee and payload.treatment_fee > 0:
            self.session.add(
                Bill(
                    bill_no=f"SF{date.today():%Y%m%d}{encounter.id:04d}",
                    patient_id=encounter.patient_id,
                    encounter_id=encounter.id,
                    category=BillCategory.TREATMENT.value,
                    amount=payload.treatment_fee,
                    status=BillStatus.UNPAID.value,
                    title="诊疗费",
                )
            )
        await self.session.commit()
        return await self.get(encounter_id)

    async def _assert_owner(self, encounter: Encounter, user: User) -> None:
        doctor = await self.session.scalar(select(Doctor).where(Doctor.user_id == user.id))
        if not doctor or doctor.id != encounter.doctor_id:
            raise PermissionDeniedError("只能操作本人的接诊病历")
