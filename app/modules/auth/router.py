from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.infra.database import get_session
from app.modules.auth.models import ROLE_LABELS, Role, User
from app.modules.auth.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    RoleOption,
    StaffCreateRequest,
    TokenOut,
    UserOut,
)
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/api/auth", tags=["认证"])


def _to_out(user: User) -> UserOut:
    data = UserOut.model_validate(user)
    data.role_label = ROLE_LABELS.get(user.role, user.role)
    return data


@router.post("/register", response_model=TokenOut, summary="患者注册")
async def register(payload: RegisterRequest, session: AsyncSession = Depends(get_session)):
    service = AuthService(session)
    user = await service.register(
        payload.username, payload.password, payload.full_name, payload.phone, Role.PATIENT.value
    )
    token, _ = await service.login(payload.username, payload.password)
    return TokenOut(access_token=token, user=_to_out(user))


@router.post("/login", response_model=TokenOut, summary="登录")
async def login(payload: LoginRequest, session: AsyncSession = Depends(get_session)):
    service = AuthService(session)
    token, user = await service.login(payload.username, payload.password)
    return TokenOut(access_token=token, user=_to_out(user))


@router.get("/me", response_model=UserOut, summary="当前登录用户")
async def me(user: User = Depends(get_current_user)):
    return _to_out(user)


@router.post("/password", summary="修改密码")
async def change_password(
    payload: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await AuthService(session).change_password(user, payload.old_password, payload.new_password)
    return {"message": "密码已更新"}


@router.get("/roles", response_model=list[RoleOption], summary="角色字典")
async def roles():
    return [RoleOption(value=role.value, label=label) for role, label in ROLE_LABELS.items()]


@router.post("/staff", response_model=UserOut, summary="新增员工账号")
async def create_staff(
    payload: StaffCreateRequest,
    _: User = Depends(require_roles(Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    service = AuthService(session)
    user = await service.register(
        payload.username, payload.password, payload.full_name, payload.phone, payload.role.value
    )
    return _to_out(user)


@router.get("/users", response_model=list[UserOut], summary="用户列表")
async def list_users(
    role: str | None = None,
    keyword: str | None = None,
    _: User = Depends(require_roles(Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    users = await AuthService(session).list_users(role, keyword)
    return [_to_out(item) for item in users]


@router.post("/users/{user_id}/toggle", response_model=UserOut, summary="启用或停用账号")
async def toggle_user(
    user_id: int,
    _: User = Depends(require_roles(Role.ADMIN.value)),
    session: AsyncSession = Depends(get_session),
):
    user = await AuthService(session).toggle_active(user_id)
    return _to_out(user)
