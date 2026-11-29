from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.infra.database import get_session
from app.modules.auth.models import Role, User
from app.modules.pharmacy.schemas import DrugIn, DrugOut, PrescriptionIn, PrescriptionOut
from app.modules.pharmacy.service import PharmacyService

router = APIRouter(tags=["药房"])


@router.get("/api/drugs", response_model=list[DrugOut], summary="药品目录")
async def list_drugs(
    keyword: str | None = None,
    active_only: bool = True,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await PharmacyService(session).list_drugs(keyword, active_only)


@router.post("/api/drugs", response_model=DrugOut, summary="新增药品")
async def create_drug(
    payload: DrugIn,
    _: User = Depends(require_roles(Role.ADMIN.value, Role.PHARMACIST.value)),
    session: AsyncSession = Depends(get_session),
):
    return await PharmacyService(session).create_drug(payload)


@router.put("/api/drugs/{drug_id}", response_model=DrugOut, summary="修改药品")
async def update_drug(
    drug_id: int,
    payload: DrugIn,
    _: User = Depends(require_roles(Role.ADMIN.value, Role.PHARMACIST.value)),
    session: AsyncSession = Depends(get_session),
):
    return await PharmacyService(session).update_drug(drug_id, payload)


@router.post("/api/prescriptions", response_model=PrescriptionOut, summary="开具处方")
async def create_prescription(
    payload: PrescriptionIn,
    user: User = Depends(require_roles(Role.DOCTOR.value)),
    session: AsyncSession = Depends(get_session),
):
    service = PharmacyService(session)
    prescription = await service.create_prescription(user, payload)
    return await service.get(prescription.id)


@router.get("/api/prescriptions", response_model=list[PrescriptionOut], summary="处方列表")
async def list_prescriptions(
    status: str | None = None,
    patient_id: int | None = None,
    _: User = Depends(require_roles(Role.PHARMACIST.value, Role.ADMIN.value, Role.DOCTOR.value)),
    session: AsyncSession = Depends(get_session),
):
    return await PharmacyService(session).list_prescriptions(status, patient_id)


@router.get("/api/prescriptions/mine", response_model=list[PrescriptionOut], summary="我的处方")
async def my_prescriptions(
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    return await PharmacyService(session).list_prescriptions(patient_id=user.id)


@router.get("/api/prescriptions/{prescription_id}", response_model=PrescriptionOut, summary="处方详情")
async def prescription_detail(
    prescription_id: int,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await PharmacyService(session).get(prescription_id)


@router.post("/api/prescriptions/{prescription_id}/dispense", response_model=PrescriptionOut, summary="发药")
async def dispense(
    prescription_id: int,
    user: User = Depends(require_roles(Role.PHARMACIST.value)),
    session: AsyncSession = Depends(get_session),
):
    return await PharmacyService(session).dispense(prescription_id, user)


@router.post("/api/prescriptions/{prescription_id}/cancel", summary="作废处方")
async def cancel(
    prescription_id: int,
    _: User = Depends(require_roles(Role.DOCTOR.value, Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    await PharmacyService(session).cancel(prescription_id)
    return {"message": "处方已作废"}
