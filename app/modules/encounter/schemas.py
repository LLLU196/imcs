from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class EncounterSaveIn(BaseModel):
    chief_complaint: str | None = Field(default=None, max_length=500)
    present_illness: str | None = None
    past_history: str | None = None
    examination: str | None = None
    diagnosis: str | None = None
    treatment_advice: str | None = None


class EncounterSubmitIn(EncounterSaveIn):
    treatment_fee: Decimal = Decimal("0")


class EncounterOut(BaseModel):
    id: int
    appointment_id: int
    patient_id: int
    patient_name: str
    patient_gender: str | None = None
    patient_age: int | None = None
    doctor_id: int
    doctor_name: str
    department_name: str
    visit_date: datetime | None = None
    chief_complaint: str | None = None
    present_illness: str | None = None
    past_history: str | None = None
    examination: str | None = None
    diagnosis: str | None = None
    treatment_advice: str | None = None
    status: str
    submitted_at: datetime | None = None
