from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class DrugIn(BaseModel):
    name: str = Field(max_length=100)
    spec: str = ""
    unit: str = "盒"
    price: Decimal = Decimal("0")
    stock: int = 0
    category: str | None = None
    usage_note: str | None = None
    is_active: bool = True


class DrugOut(DrugIn):
    id: int


class PrescriptionItemIn(BaseModel):
    drug_id: int
    quantity: int = Field(ge=1, le=99)
    dosage: str | None = None
    frequency: str | None = None
    days: int | None = Field(default=None, ge=1, le=90)


class PrescriptionIn(BaseModel):
    encounter_id: int
    items: list[PrescriptionItemIn]


class PrescriptionItemOut(BaseModel):
    drug_id: int
    drug_name: str
    spec: str
    quantity: int
    unit_price: Decimal
    amount: Decimal
    dosage: str | None = None
    frequency: str | None = None
    days: int | None = None


class PrescriptionOut(BaseModel):
    id: int
    prescription_no: str
    encounter_id: int
    patient_id: int
    patient_name: str
    doctor_name: str
    status: str
    status_label: str = ""
    total_amount: Decimal
    items: list[PrescriptionItemOut]
    created_at: datetime
    dispensed_at: datetime | None = None
