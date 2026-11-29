from datetime import date

from sqlalchemy import BigInteger, Date, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, IdMixin, TimestampMixin


class PatientProfile(Base, IdMixin, TimestampMixin):
    __tablename__ = "patient_profiles"

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), unique=True, index=True)
    gender: Mapped[str | None] = mapped_column(String(10), default=None)
    birth_date: Mapped[date | None] = mapped_column(Date, default=None)
    id_card: Mapped[str | None] = mapped_column(String(32), default=None)
    phone: Mapped[str | None] = mapped_column(String(20), default=None)
    address: Mapped[str | None] = mapped_column(String(200), default=None)
    allergy_history: Mapped[str | None] = mapped_column(Text, default=None)
    medical_history: Mapped[str | None] = mapped_column(Text, default=None)
    emergency_contact: Mapped[str | None] = mapped_column(String(50), default=None)
