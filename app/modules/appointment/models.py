from datetime import date

from sqlalchemy import BigInteger, Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.common.enums import AppointmentSource, AppointmentStatus
from app.common.models import Base, IdMixin, TimestampMixin


class Appointment(Base, IdMixin, TimestampMixin):
    __tablename__ = "appointments"

    appointment_no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    patient_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), index=True)
    patient_name: Mapped[str] = mapped_column(String(50))
    department_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("departments.id"))
    doctor_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("doctors.id"), index=True)
    schedule_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("schedules.id"))
    visit_date: Mapped[date] = mapped_column(Date, index=True)
    period: Mapped[str] = mapped_column(String(4))
    queue_no: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default=AppointmentStatus.WAITING.value, index=True)
    source: Mapped[str] = mapped_column(String(20), default=AppointmentSource.SELF.value)
    symptom: Mapped[str | None] = mapped_column(Text, default=None)
    triage_summary: Mapped[str | None] = mapped_column(Text, default=None)
