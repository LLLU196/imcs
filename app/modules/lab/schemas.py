from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class LabItemIn(BaseModel):
    name: str
    code: str | None = None


class LabResultItem(BaseModel):
    name: str
    value: str
    unit: str | None = None
    ref_range: str | None = None
    flag: str | None = Field(default=None, description="偏高/偏低/正常")


class LabOrderIn(BaseModel):
    encounter_id: int
    items: list[LabItemIn]
    note: str | None = None


class LabOrderOut(BaseModel):
    id: int
    order_no: str
    encounter_id: int
    patient_id: int
    patient_name: str
    doctor_name: str
    department_name: str
    items: list[dict[str, Any]]
    note: str | None = None
    status: str
    status_label: str = ""
    created_at: datetime


class LabReportIn(BaseModel):
    order_id: int
    category: str = "血常规"
    items: list[LabResultItem]
    conclusion: str | None = None


class LabReportOut(BaseModel):
    id: int
    report_no: str
    order_id: int
    encounter_id: int
    patient_id: int
    patient_name: str
    doctor_name: str
    category: str
    items: list[dict[str, Any]]
    conclusion: str | None = None
    status: str
    status_label: str = ""
    ai_interpretation: str | None = None
    interpreted_at: datetime | None = None
    created_at: datetime
