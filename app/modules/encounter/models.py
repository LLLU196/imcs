from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.common.enums import EncounterStatus
from app.common.models import Base, IdMixin, TimestampMixin


class Encounter(Base, IdMixin, TimestampMixin):
    """一次就诊的病历记录，由医生在接诊时创建。"""

    __tablename__ = "encounters"

    appointment_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("appointments.id"), unique=True, index=True
    )
    patient_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), index=True)
    doctor_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("doctors.id"), index=True)
    chief_complaint: Mapped[str | None] = mapped_column(Text, default=None)
    present_illness: Mapped[str | None] = mapped_column(Text, default=None)
    past_history: Mapped[str | None] = mapped_column(Text, default=None)
    examination: Mapped[str | None] = mapped_column(Text, default=None)
    diagnosis: Mapped[str | None] = mapped_column(Text, default=None)
    treatment_advice: Mapped[str | None] = mapped_column(Text, default=None)
    status: Mapped[str] = mapped_column(String(20), default=EncounterStatus.DRAFT.value)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
