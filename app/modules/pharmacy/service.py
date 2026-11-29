import secrets
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import (
    STATUS_LABELS,
    BillCategory,
    BillStatus,
    PrescriptionStatus,
)
from app.core.exceptions import BusinessError, NotFoundError, PermissionDeniedError
from app.modules.auth.models import User
from app.modules.billing.models import Bill
from app.modules.catalog.models import Doctor
from app.modules.encounter.models import Encounter
from app.modules.pharmacy.models import Drug, Prescription, PrescriptionItem
from app.modules.pharmacy.schemas import DrugIn, PrescriptionIn


def _no(prefix: str) -> str:
    return f"{prefix}{date.today():%Y%m%d}{secrets.randbelow(9000) + 1000}"


class PharmacyService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_drugs(self, keyword: str | None = None, active_only: bool = True) -> list[Drug]:
        stmt = select(Drug).order_by(Drug.id.desc())
        if keyword:
            stmt = stmt.where(Drug.name.ilike(f"%{keyword}%"))
        if active_only:
            stmt = stmt.where(Drug.is_active.is_(True))
        return list(await self.session.scalars(stmt))

    async def create_drug(self, payload: DrugIn) -> Drug:
        drug = Drug(**payload.model_dump())
        self.session.add(drug)
        await self.session.commit()
        await self.session.refresh(drug)
        return drug

    async def update_drug(self, drug_id: int, payload: DrugIn) -> Drug:
        drug = await self.session.get(Drug, drug_id)
        if not drug:
            raise NotFoundError("药品不存在")
        for field, value in payload.model_dump().items():
            setattr(drug, field, value)
        await self.session.commit()
        await self.session.refresh(drug)
        return drug

    async def create_prescription(self, user: User, payload: PrescriptionIn) -> Prescription:
        encounter = await self.session.get(Encounter, payload.encounter_id)
        if not encounter:
            raise NotFoundError("接诊记录不存在")
        doctor = await self.session.scalar(select(Doctor).where(Doctor.user_id == user.id))
        if not doctor or doctor.id != encounter.doctor_id:
            raise PermissionDeniedError("只能为本人接诊的患者开处方")
        if not payload.items:
            raise BusinessError("处方不能为空")

        drugs = {
            drug.id: drug
            for drug in await self.session.scalars(
                select(Drug).where(Drug.id.in_([item.drug_id for item in payload.items]))
            )
        }
        total = Decimal("0")
        items: list[PrescriptionItem] = []
        for item in payload.items:
            drug = drugs.get(item.drug_id)
            if not drug:
                raise BusinessError(f"药品 {item.drug_id} 不存在")
            if drug.stock < item.quantity:
                raise BusinessError(f"{drug.name} 库存不足，当前库存 {drug.stock}")
            amount = drug.price * item.quantity
            total += amount
            items.append(
                PrescriptionItem(
                    drug_id=drug.id,
                    drug_name=drug.name,
                    spec=drug.spec,
                    quantity=item.quantity,
                    unit_price=drug.price,
                    amount=amount,
                    dosage=item.dosage,
                    frequency=item.frequency,
                    days=item.days,
                )
            )

        prescription = Prescription(
            prescription_no=_no("CF"),
            encounter_id=encounter.id,
            patient_id=encounter.patient_id,
            doctor_id=doctor.id,
            total_amount=total,
            items=items,
        )
        self.session.add(prescription)
        await self.session.flush()

        self.session.add(
            Bill(
                bill_no=_no("SF"),
                patient_id=encounter.patient_id,
                encounter_id=encounter.id,
                prescription_id=prescription.id,
                category=BillCategory.DRUG.value,
                title="药品费用",
                amount=total,
                status=BillStatus.UNPAID.value,
                items=[
                    {"name": item.drug_name, "quantity": item.quantity, "amount": str(item.amount)}
                    for item in items
                ],
            )
        )
        await self.session.commit()
        await self.session.refresh(prescription)
        return prescription

    async def _rows(self, stmt):
        result = await self.session.execute(
            stmt.join(Doctor, Doctor.id == Prescription.doctor_id)
            .join(User, User.id == Doctor.user_id)
            .add_columns(User.full_name)
        )
        prescriptions = result.all()
        if not prescriptions:
            return []

        patient_ids = {prescription.patient_id for prescription, _ in prescriptions}
        patients = await self.session.scalars(select(User).where(User.id.in_(patient_ids)))
        name_map = {patient.id: patient.full_name for patient in patients}

        return [
            {
                "id": prescription.id,
                "prescription_no": prescription.prescription_no,
                "encounter_id": prescription.encounter_id,
                "patient_id": prescription.patient_id,
                "patient_name": name_map.get(prescription.patient_id, ""),
                "doctor_name": doctor_name,
                "status": prescription.status,
                "status_label": STATUS_LABELS["prescription"].get(prescription.status, prescription.status),
                "total_amount": prescription.total_amount,
                "items": [
                    {
                        "drug_id": item.drug_id,
                        "drug_name": item.drug_name,
                        "spec": item.spec,
                        "quantity": item.quantity,
                        "unit_price": item.unit_price,
                        "amount": item.amount,
                        "dosage": item.dosage,
                        "frequency": item.frequency,
                        "days": item.days,
                    }
                    for item in prescription.items
                ],
                "created_at": prescription.created_at,
                "dispensed_at": prescription.dispensed_at,
            }
            for prescription, doctor_name in prescriptions
        ]

    async def list_prescriptions(self, status: str | None = None, patient_id: int | None = None) -> list[dict]:
        stmt = select(Prescription).order_by(Prescription.id.desc()).limit(100)
        if status:
            stmt = stmt.where(Prescription.status == status)
        if patient_id:
            stmt = stmt.where(Prescription.patient_id == patient_id)
        return await self._rows(stmt)

    async def get(self, prescription_id: int) -> dict:
        rows = await self._rows(select(Prescription).where(Prescription.id == prescription_id))
        if not rows:
            raise NotFoundError("处方不存在")
        return rows[0]

    async def dispense(self, prescription_id: int, user: User) -> dict:
        prescription = await self.session.get(Prescription, prescription_id)
        if not prescription:
            raise NotFoundError("处方不存在")
        if prescription.status == PrescriptionStatus.DISPENSED.value:
            raise BusinessError("该处方已发药")
        if prescription.status != PrescriptionStatus.PAID.value:
            raise BusinessError("处方尚未缴费，不能发药")

        for item in prescription.items:
            drug = await self.session.get(Drug, item.drug_id)
            if not drug:
                raise NotFoundError(f"药品 {item.drug_name} 已下架")
            if drug.stock < item.quantity:
                raise BusinessError(f"{drug.name} 库存不足，剩余 {drug.stock}")
            drug.stock -= item.quantity

        prescription.status = PrescriptionStatus.DISPENSED.value
        prescription.dispensed_by = user.id
        prescription.dispensed_at = datetime.now(UTC)
        await self.session.commit()
        return await self.get(prescription_id)

    async def cancel(self, prescription_id: int) -> None:
        prescription = await self.session.get(Prescription, prescription_id)
        if not prescription:
            raise NotFoundError("处方不存在")
        if prescription.status == PrescriptionStatus.DISPENSED.value:
            raise BusinessError("已发药处方不能作废")
        prescription.status = PrescriptionStatus.CANCELLED.value
        bill = await self.session.scalar(
            select(Bill).where(Bill.prescription_id == prescription.id)
        )
        if bill and bill.status == BillStatus.UNPAID.value:
            bill.status = BillStatus.REFUNDED.value
        await self.session.commit()
