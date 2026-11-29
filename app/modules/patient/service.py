from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.patient.models import PatientProfile
from app.modules.patient.schemas import PatientProfileIn


class PatientService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_profile(self, user_id: int) -> PatientProfile:
        profile = await self.session.scalar(select(PatientProfile).where(PatientProfile.user_id == user_id))
        if not profile:
            profile = PatientProfile(user_id=user_id)
            self.session.add(profile)
            await self.session.commit()
            await self.session.refresh(profile)
        return profile

    async def update_profile(self, user_id: int, payload: PatientProfileIn) -> PatientProfile:
        profile = await self.get_profile(user_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(profile, field, value)
        await self.session.commit()
        await self.session.refresh(profile)
        return profile
