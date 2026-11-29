from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError, NotFoundError
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth.models import Role, User


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_username(self, username: str) -> User | None:
        return await self.session.scalar(select(User).where(User.username == username))

    async def register(self, username: str, password: str, full_name: str, phone: str | None, role: str) -> User:
        if await self.get_by_username(username):
            raise BusinessError("用户名已存在")
        user = User(
            username=username,
            hashed_password=hash_password(password),
            full_name=full_name,
            phone=phone,
            role=role,
        )
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def login(self, username: str, password: str) -> tuple[str, User]:
        user = await self.get_by_username(username)
        if not user or not verify_password(password, user.hashed_password):
            raise BusinessError("用户名或密码错误", code="INVALID_CREDENTIALS")
        if not user.is_active:
            raise BusinessError("账号已被禁用，请联系管理员")
        token = create_access_token(user.id, user.role, {"name": user.full_name})
        return token, user

    async def change_password(self, user: User, old_password: str, new_password: str) -> None:
        if not verify_password(old_password, user.hashed_password):
            raise BusinessError("原密码不正确")
        user.hashed_password = hash_password(new_password)
        await self.session.commit()

    async def list_users(self, role: str | None = None, keyword: str | None = None) -> list[User]:
        stmt = select(User).order_by(User.id.desc())
        if role:
            stmt = stmt.where(User.role == role)
        if keyword:
            stmt = stmt.where(User.full_name.ilike(f"%{keyword}%") | User.username.ilike(f"%{keyword}%"))
        return list(await self.session.scalars(stmt))

    async def toggle_active(self, user_id: int) -> User:
        user = await self.session.get(User, user_id)
        if not user:
            raise NotFoundError("用户不存在")
        if user.role == Role.ADMIN.value:
            raise BusinessError("不能停用管理员账号")
        user.is_active = not user.is_active
        await self.session.commit()
        await self.session.refresh(user)
        return user
