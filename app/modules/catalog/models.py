from datetime import date
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, Date, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, IdMixin, TimestampMixin


class Department(Base, IdMixin, TimestampMixin):
    __tablename__ = "departments"

    name: Mapped[str] = mapped_column(String(50), unique=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    location: Mapped[str | None] = mapped_column(String(100), default=None)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Doctor(Base, IdMixin, TimestampMixin):
    __tablename__ = "doctors"

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), unique=True, index=True)
    department_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("departments.id"), index=True)
    title: Mapped[str] = mapped_column(String(30), default="主治医师")
    specialty: Mapped[str | None] = mapped_column(String(200), default=None)
    intro: Mapped[str | None] = mapped_column(Text, default=None)
    reg_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("10.00"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Schedule(Base, IdMixin, TimestampMixin):
    __tablename__ = "schedules"
    __table_args__ = (UniqueConstraint("doctor_id", "work_date", "period", name="uq_schedule_slot"),)

    doctor_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("doctors.id"), index=True)
    work_date: Mapped[date] = mapped_column(Date, index=True)
    period: Mapped[str] = mapped_column(String(4), default="am")
    total_slots: Mapped[int] = mapped_column(Integer, default=20)
    booked_slots: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(10), default="open")

    @property
    def remaining(self) -> int:
        return max(self.total_slots - self.booked_slots, 0)
