from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class BillOut(BaseModel):
    id: int
    bill_no: str
    patient_id: int
    patient_name: str
    category: str
    title: str
    amount: Decimal
    status: str
    status_label: str = ""
    items: list[dict[str, Any]] = []
    created_at: datetime
    paid_at: datetime | None = None


class BillSummary(BaseModel):
    bill_date: date
    paid_count: int
    paid_amount: Decimal
    unpaid_count: int
    unpaid_amount: Decimal
