from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.infra.database import get_session
from app.modules.auth.models import Role, User
from app.modules.encounter.schemas import EncounterOut, EncounterSaveIn, EncounterSubmitIn
from app.modules.encounter.service import EncounterService

router = APIRouter(prefix="/api/encounters", tags=["接诊与病历"])


@router.get("/mine", response_model=list[EncounterOut], summary="我的病历")
async def my_encounters(
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    return await EncounterService(session).list_mine(user.id)


@router.get("/by-appointment/{appointment_id}", response_model=EncounterOut, summary="按预约取病历")
async def by_appointment(
    appointment_id: int,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await EncounterService(session).get_by_appointment(appointment_id)


@router.get("/{encounter_id}", response_model=EncounterOut, summary="病历详情")
async def detail(
    encounter_id: int,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await EncounterService(session).get(encounter_id)


@router.put("/{encounter_id}", response_model=EncounterOut, summary="保存病历草稿")
async def save(
    encounter_id: int,
    payload: EncounterSaveIn,
    user: User = Depends(require_roles(Role.DOCTOR.value)),
    session: AsyncSession = Depends(get_session),
):
    return await EncounterService(session).save(encounter_id, payload, user)


@router.post("/{encounter_id}/submit", response_model=EncounterOut, summary="提交病历")
async def submit(
    encounter_id: int,
    payload: EncounterSubmitIn,
    user: User = Depends(require_roles(Role.DOCTOR.value)),
    session: AsyncSession = Depends(get_session),
):
    return await EncounterService(session).submit(encounter_id, payload, user)
