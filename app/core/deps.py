from collections.abc import Sequence

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.core.security import decode_token
from app.infra.database import get_session

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_session),
):
    from app.modules.auth.models import User

    token = credentials.credentials if credentials else request.query_params.get("token")
    if not token:
        raise AuthenticationError("缺少访问凭证")

    payload = decode_token(token)
    user_id = int(payload["sub"])

    user = await session.scalar(select(User).where(User.id == user_id))
    if not user or not user.is_active:
        raise AuthenticationError("账号不存在或已被禁用")

    request.state.user_id = user.id
    return user


def require_roles(*roles: str):
    """角色校验依赖，用法：Depends(require_roles("doctor", "admin"))。"""

    async def _checker(user=Depends(get_current_user)):
        if roles and user.role not in roles:
            raise PermissionDeniedError(f"该操作仅限 {'/'.join(roles)} 角色")
        return user

    return _checker


def has_any_role(user, roles: Sequence[str]) -> bool:
    return bool(user) and user.role in roles
