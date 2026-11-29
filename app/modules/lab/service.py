import secrets
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import STATUS_LABELS, LabOrderStatus, ReportStatus
from app.core.exceptions import BusinessError, NotFoundError
from app.modules.auth.models import User
from app.modules.catalog.models import Department, Doctor
from app.modules.encounter.models import Encounter
from app.modules.lab.models import LabOrder, LabReport
from app.modules.lab.schemas import LabOrderIn, LabReportIn


def _no(prefix: str) -> str:
    return f"{prefix}{date.today():%Y%m%d}{secrets.randbelow(9000) + 1000}"


class LabService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_order(self, user: User, payload: LabOrderIn) -> LabOrder:
        encounter = await self.session.get(Encounter, payload.encounter_id)
        if not encounter:
            raise NotFoundError("接诊记录不存在")
        doctor = await self.session.scalar(select(Doctor).where(Doctor.user_id == user.id))
        if not doctor or doctor.id != encounter.doctor_id:
            raise BusinessError("只能为本人接诊的患者开检查")
        if not payload.items:
            raise BusinessError("至少选择一项检查")

        order = LabOrder(
            order_no=_no("JC"),
            encounter_id=encounter.id,
            patient_id=encounter.patient_id,
            doctor_id=doctor.id,
            items=[item.model_dump() for item in payload.items],
            note=payload.note,
        )
        self.session.add(order)
        await self.session.commit()
        await self.session.refresh(order)
        return order

    async def _order_rows(self, stmt):
        result = await self.session.execute(
            stmt.join(Encounter, Encounter.id == LabOrder.encounter_id)
            .join(Doctor, Doctor.id == LabOrder.doctor_id)
            .join(User, User.id == Doctor.user_id)
            .join(Department, Department.id == Doctor.department_id)
            .add_columns(Encounter.patient_id, User.full_name, Department.name)
        )
        return [
            {
                "id": order.id,
                "order_no": order.order_no,
                "encounter_id": order.encounter_id,
                "patient_id": order.patient_id,
                "patient_name": "",
                "doctor_name": doctor_name,
                "department_name": dept_name,
                "items": order.items,
                "note": order.note,
                "status": order.status,
                "status_label": STATUS_LABELS["lab_order"].get(order.status, order.status),
                "created_at": order.created_at,
            }
            for order, _encounter_patient_id, doctor_name, dept_name in result.all()
        ]

    async def list_orders(self, status: str | None = None) -> list[dict]:
        stmt = select(LabOrder).order_by(LabOrder.id.desc())
        if status:
            stmt = stmt.where(LabOrder.status == status)
        rows = await self._order_rows(stmt)
        await self._fill_patient_names(rows)
        return rows

    async def _fill_patient_names(self, rows: list[dict]) -> None:
        if not rows:
            return
        ids = {row["patient_id"] for row in rows}
        users = await self.session.scalars(select(User).where(User.id.in_(ids)))
        name_map = {user.id: user.full_name for user in users}
        for row in rows:
            row["patient_name"] = name_map.get(row["patient_id"], "")

    async def sample(self, order_id: int) -> LabOrder:
        order = await self.session.get(LabOrder, order_id)
        if not order:
            raise NotFoundError("检查申请不存在")
        if order.status != LabOrderStatus.PENDING.value:
            raise BusinessError("该申请已采样")
        order.status = LabOrderStatus.SAMPLED.value
        await self.session.commit()
        return order

    async def orders_of_encounter(self, encounter_id: int) -> list[dict]:
        rows = await self._order_rows(select(LabOrder).where(LabOrder.encounter_id == encounter_id))
        await self._fill_patient_names(rows)
        return rows

    async def create_report(self, user: User, payload: LabReportIn) -> LabReport:
        order = await self.session.get(LabOrder, payload.order_id)
        if not order:
            raise NotFoundError("检查申请不存在")
        if await self.session.scalar(select(LabReport).where(LabReport.order_id == order.id)):
            raise BusinessError("该申请已出具报告")
        if not payload.items:
            raise BusinessError("请填写检查结果")

        report = LabReport(
            report_no=_no("BG"),
            order_id=order.id,
            encounter_id=order.encounter_id,
            patient_id=order.patient_id,
            doctor_id=order.doctor_id,
            category=payload.category,
            items=[item.model_dump() for item in payload.items],
            conclusion=payload.conclusion,
            status=ReportStatus.SUBMITTED.value,
            created_by=user.id,
        )
        order.status = LabOrderStatus.REPORTED.value
        self.session.add(report)
        await self.session.commit()
        await self.session.refresh(report)

        from app.tasks.report_tasks import enqueue_interpretation

        enqueue_interpretation(report.id)
        return report

    async def _report_rows(self, stmt):
        result = await self.session.execute(
            stmt.join(Doctor, Doctor.id == LabReport.doctor_id)
            .join(User, User.id == Doctor.user_id)
            .add_columns(User.full_name)
        )
        rows = [
            {
                "id": report.id,
                "report_no": report.report_no,
                "order_id": report.order_id,
                "encounter_id": report.encounter_id,
                "patient_id": report.patient_id,
                "patient_name": "",
                "doctor_name": doctor_name,
                "category": report.category,
                "items": report.items,
                "conclusion": report.conclusion,
                "status": report.status,
                "status_label": STATUS_LABELS["report"].get(report.status, report.status),
                "ai_interpretation": report.ai_interpretation,
                "interpreted_at": report.interpreted_at,
                "created_at": report.created_at,
            }
            for report, doctor_name in result.all()
        ]
        await self._fill_patient_names(rows)
        return rows

    async def list_reports(self, patient_id: int | None = None, status: str | None = None) -> list[dict]:
        stmt = select(LabReport).order_by(LabReport.id.desc())
        if patient_id:
            stmt = stmt.where(LabReport.patient_id == patient_id)
        if status:
            stmt = stmt.where(LabReport.status == status)
        return await self._report_rows(stmt)

    async def get_report(self, report_id: int) -> dict:
        rows = await self._report_rows(select(LabReport).where(LabReport.id == report_id))
        if not rows:
            raise NotFoundError("报告不存在")
        return rows[0]

    async def save_interpretation(self, report_id: int, text: str) -> None:
        report = await self.session.get(LabReport, report_id)
        if not report:
            raise NotFoundError("报告不存在")
        report.ai_interpretation = text
        report.status = ReportStatus.INTERPRETED.value
        report.interpreted_at = datetime.now(UTC)
        await self.session.commit()

    async def mark_failed(self, report_id: int) -> None:
        report = await self.session.get(LabReport, report_id)
        if report:
            report.status = ReportStatus.FAILED.value
            await self.session.commit()
