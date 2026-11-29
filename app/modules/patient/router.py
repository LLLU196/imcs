from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_roles
from app.infra.database import get_session
from app.modules.auth.models import Role, User
from app.modules.patient.schemas import PatientProfileIn, PatientProfileOut
from app.modules.patient.service import PatientService

router = APIRouter(prefix="/api/patient", tags=["患者档案"])


@router.get("/profile", response_model=PatientProfileOut, summary="我的就诊档案")
async def get_profile(
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    return await PatientService(session).get_profile(user.id)


@router.put("/profile", response_model=PatientProfileOut, summary="更新就诊档案")
async def update_profile(
    payload: PatientProfileIn,
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    return await PatientService(session).update_profile(user.id, payload)


@router.get("/patients/{user_id}/profile", response_model=PatientProfileOut, summary="医生查看患者档案")
async def get_patient_profile(
    user_id: int,
    _: User = Depends(require_roles(Role.DOCTOR.value, Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    return await PatientService(session).get_profile(user_id)
