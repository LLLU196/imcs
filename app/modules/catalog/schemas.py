from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class DepartmentIn(BaseModel):
    name: str = Field(max_length=50)
    code: str = Field(max_length=20)
    description: str | None = None
    location: str | None = None
    is_active: bool = True


class DepartmentOut(DepartmentIn):
    model_config = ConfigDict(from_attributes=True)

    id: int


class DoctorIn(BaseModel):
    user_id: int
    department_id: int
    title: str = "主治医师"
    specialty: str | None = None
    intro: str | None = None
    reg_fee: Decimal = Decimal("10.00")
    is_active: bool = True


class DoctorOut(BaseModel):
    id: int
    user_id: int
    name: str
    department_id: int
    department_name: str
    title: str
    specialty: str | None = None
    intro: str | None = None
    reg_fee: Decimal
    is_active: bool


class ScheduleOut(BaseModel):
    id: int
    doctor_id: int
    doctor_name: str
    department_id: int
    department_name: str
    title: str
    work_date: date
    period: str
    total_slots: int
    booked_slots: int
    remaining: int
    status: str
    reg_fee: Decimal


class GenerateScheduleIn(BaseModel):
    doctor_id: int
    start_date: date
    end_date: date
    periods: list[str] = ["am", "pm"]
    total_slots: int = 20


class ScheduleStatusIn(BaseModel):
    status: str
