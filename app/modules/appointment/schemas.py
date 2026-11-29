from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class AppointmentIn(BaseModel):
    schedule_id: int
    symptom: str | None = Field(default=None, max_length=500)
    source: str = "self"
    triage_summary: str | None = None


class AppointmentOut(BaseModel):
    id: int
    appointment_no: str
    patient_id: int
    patient_name: str
    department_id: int
    department_name: str
    doctor_id: int
    doctor_name: str
    doctor_title: str
    visit_date: date
    period: str
    queue_no: int
    status: str
    status_label: str
    source: str
    symptom: str | None = None
    triage_summary: str | None = None
    reg_fee: Decimal = Decimal("0")
    bill_status: str | None = None
