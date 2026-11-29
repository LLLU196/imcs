from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.common.enums import LabOrderStatus, ReportStatus
from app.common.models import Base, IdMixin, TimestampMixin


class LabOrder(Base, IdMixin, TimestampMixin):
    """医生开具的检查申请单。"""

    __tablename__ = "lab_orders"

    order_no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    encounter_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("encounters.id"), index=True)
    patient_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), index=True)
    doctor_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("doctors.id"))
    items: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)
    note: Mapped[str | None] = mapped_column(Text, default=None)
    status: Mapped[str] = mapped_column(String(20), default=LabOrderStatus.PENDING.value)


class LabReport(Base, IdMixin, TimestampMixin):
    """检验科出具的检查报告，包含 AI 解读结果。"""

    __tablename__ = "lab_reports"

    report_no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    order_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("lab_orders.id"), unique=True)
    encounter_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("encounters.id"), index=True)
    patient_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), index=True)
    doctor_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("doctors.id"))
    category: Mapped[str] = mapped_column(String(30), default="血常规")
    items: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)
    conclusion: Mapped[str | None] = mapped_column(Text, default=None)
    status: Mapped[str] = mapped_column(String(20), default=ReportStatus.SUBMITTED.value)
    ai_interpretation: Mapped[str | None] = mapped_column(Text, default=None)
    interpreted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"))
