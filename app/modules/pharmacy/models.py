from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import PrescriptionStatus
from app.common.models import Base, IdMixin, TimestampMixin


class Drug(Base, IdMixin, TimestampMixin):
    __tablename__ = "drugs"

    name: Mapped[str] = mapped_column(String(100), index=True)
    spec: Mapped[str] = mapped_column(String(50), default="")
    unit: Mapped[str] = mapped_column(String(20), default="盒")
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    stock: Mapped[int] = mapped_column(Integer, default=0)
    category: Mapped[str | None] = mapped_column(String(50), default=None)
    usage_note: Mapped[str | None] = mapped_column(Text, default=None)
    is_active: Mapped[bool] = mapped_column(default=True)


class Prescription(Base, IdMixin, TimestampMixin):
    __tablename__ = "prescriptions"

    prescription_no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    encounter_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("encounters.id"), index=True)
    patient_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), index=True)
    doctor_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("doctors.id"))
    status: Mapped[str] = mapped_column(String(20), default=PrescriptionStatus.PENDING_PAYMENT.value)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    dispensed_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id"), default=None)
    dispensed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

    items: Mapped[list["PrescriptionItem"]] = relationship(
        back_populates="prescription", cascade="all, delete-orphan", lazy="selectin"
    )


class PrescriptionItem(Base, IdMixin):
    __tablename__ = "prescription_items"

    prescription_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("prescriptions.id"), index=True)
    drug_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("drugs.id"))
    drug_name: Mapped[str] = mapped_column(String(100))
    spec: Mapped[str] = mapped_column(String(50), default="")
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    dosage: Mapped[str | None] = mapped_column(String(50), default=None)
    frequency: Mapped[str | None] = mapped_column(String(50), default=None)
    days: Mapped[int | None] = mapped_column(Integer, default=None)

    prescription: Mapped[Prescription] = relationship(back_populates="items")
