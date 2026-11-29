from datetime import date

from pydantic import BaseModel, ConfigDict


class PatientProfileIn(BaseModel):
    gender: str | None = None
    birth_date: date | None = None
    id_card: str | None = None
    phone: str | None = None
    address: str | None = None
    allergy_history: str | None = None
    medical_history: str | None = None
    emergency_contact: str | None = None


class PatientProfileOut(PatientProfileIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
