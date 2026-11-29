from enum import StrEnum

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, IdMixin, TimestampMixin


class Role(StrEnum):
    PATIENT = "patient"
    DOCTOR = "doctor"
    LAB = "lab"
    CASHIER = "cashier"
    PHARMACIST = "pharmacist"
    ADMIN = "admin"


ROLE_LABELS = {
    Role.PATIENT: "患者",
    Role.DOCTOR: "医生",
    Role.LAB: "检验科",
    Role.CASHIER: "收费员",
    Role.PHARMACIST: "药师",
    Role.ADMIN: "超级管理员",
}


class User(Base, IdMixin, TimestampMixin):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(50))
    role: Mapped[str] = mapped_column(String(20), default=Role.PATIENT.value, index=True)
    phone: Mapped[str | None] = mapped_column(String(20), default=None)
    email: Mapped[str | None] = mapped_column(String(120), default=None)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    @property
    def role_label(self) -> str:
        return ROLE_LABELS.get(self.role, self.role)
