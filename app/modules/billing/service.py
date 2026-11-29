from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import STATUS_LABELS, BillStatus, PrescriptionStatus
from app.core.exceptions import BusinessError, NotFoundError
from app.modules.auth.models import User
from app.modules.billing.models import Bill
from app.modules.pharmacy.models import Prescription


class BillingService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def _rows(self, stmt):
        result = await self.session.execute(stmt.join(User, User.id == Bill.patient_id).add_columns(User.full_name))
        return [
            {
                "id": bill.id,
                "bill_no": bill.bill_no,
                "patient_id": bill.patient_id,
                "patient_name": patient_name,
                "category": bill.category,
                "title": bill.title,
                "amount": bill.amount,
                "status": bill.status,
                "status_label": STATUS_LABELS["bill"].get(bill.status, bill.status),
                "items": bill.items or [],
                "created_at": bill.created_at,
                "paid_at": bill.paid_at,
            }
            for bill, patient_name in result.all()
        ]

    async def list_bills(
        self,
        *,
        status: str | None = None,
        keyword: str | None = None,
        bill_date: date | None = None,
    ) -> list[dict]:
        stmt = select(Bill).order_by(Bill.id.desc()).limit(200)
        if status:
            stmt = stmt.where(Bill.status == status)
        if keyword:
            stmt = stmt.where(Bill.bill_no.ilike(f"%{keyword}%"))
        if bill_date:
            stmt = stmt.where(func.date(Bill.created_at) == bill_date)
        return await self._rows(stmt)

    async def mine(self, patient_id: int) -> list[dict]:
        return await self._rows(
            select(Bill).where(Bill.patient_id == patient_id).order_by(Bill.id.desc()).limit(100)
        )

    async def pay(self, bill_id: int, cashier: User) -> Bill:
        bill = await self.session.get(Bill, bill_id)
        if not bill:
            raise NotFoundError("账单不存在")
        if bill.status == BillStatus.PAID.value:
            raise BusinessError("该账单已缴费")
        if bill.status == BillStatus.REFUNDED.value:
            raise BusinessError("该账单已退费")

        bill.status = BillStatus.PAID.value
        bill.paid_at = datetime.now(UTC)
        bill.cashier_id = cashier.id

        if bill.prescription_id:
            prescription = await self.session.get(Prescription, bill.prescription_id)
            if prescription and prescription.status == PrescriptionStatus.PENDING_PAYMENT.value:
                prescription.status = PrescriptionStatus.PAID.value

        await self.session.commit()
        await self.session.refresh(bill)
        return bill

    async def refund(self, bill_id: int, cashier: User) -> Bill:
        bill = await self.session.get(Bill, bill_id)
        if not bill:
            raise NotFoundError("账单不存在")
        if bill.status != BillStatus.PAID.value:
            raise BusinessError("只有已缴费账单可以退费")

        bill.status = BillStatus.REFUNDED.value
        bill.cashier_id = cashier.id

        if bill.prescription_id:
            prescription = await self.session.get(Prescription, bill.prescription_id)
            if prescription and prescription.status == PrescriptionStatus.PAID.value:
                prescription.status = PrescriptionStatus.CANCELLED.value

        await self.session.commit()
        await self.session.refresh(bill)
        return bill

    async def summary(self, day: date | None = None) -> dict:
        target = day or date.today()
        paid = await self.session.execute(
            select(func.count(Bill.id), func.coalesce(func.sum(Bill.amount), 0)).where(
                Bill.status == BillStatus.PAID.value, func.date(Bill.paid_at) == target
            )
        )
        unpaid = await self.session.execute(
            select(func.count(Bill.id), func.coalesce(func.sum(Bill.amount), 0)).where(
                Bill.status == BillStatus.UNPAID.value, func.date(Bill.created_at) == target
            )
        )
        paid_count, paid_amount = paid.one()
        unpaid_count, unpaid_amount = unpaid.one()
        return {
            "bill_date": target,
            "paid_count": int(paid_count),
            "paid_amount": Decimal(str(paid_amount)),
            "unpaid_count": int(unpaid_count),
            "unpaid_amount": Decimal(str(unpaid_amount)),
        }
