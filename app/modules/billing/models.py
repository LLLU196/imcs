from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.common.enums import BillStatus
from app.common.models import Base, IdMixin, TimestampMixin


class Bill(Base, IdMixin, TimestampMixin):
    __tablename__ = "bills"

    bill_no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    patient_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), index=True)
    appointment_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("appointments.id"), default=None)
    encounter_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("encounters.id"), default=None)
    prescription_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("prescriptions.id"), default=None
    )
    category: Mapped[str] = mapped_column(String(20), default="registration")
    title: Mapped[str] = mapped_column(String(100), default="医疗费用")
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(20), default=BillStatus.UNPAID.value, index=True)
    items: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    cashier_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id"), default=None)
