"""Common FastAPI dependencies.

`DBSession` is the typed async session injection used by every route.

`get_current_user` decodes the bearer token, loads the user, and rejects
disabled / soft-deleted accounts. `require_permission(code)` builds on
that and 403s when the user lacks the named permission. Super-users
(`User.is_super`) bypass the permission check.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.user.models import User
from src.apps.user.services import check_user_permission, get_user_by_id
from src.core.config import settings
from src.core.constants import UserStatus
from src.core.database import get_db
from src.core.security import TOKEN_TYPE_ACCESS, TokenError, decode_token

DBSession = Annotated[AsyncSession, Depends(get_db)]

# tokenUrl is what Swagger's "Authorize" form posts to; keep it in sync
# with the auth router prefix below in src/api.py.
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.APP_PREFIX}/auth/login",
    auto_error=True,
)


async def get_current_user(
    db: DBSession,
    token: Annotated[str, Depends(oauth2_scheme)],
) -> User:
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_token(token, expected_type=TOKEN_TYPE_ACCESS)
    except TokenError as exc:
        raise credentials_exc from exc

    sub = payload.get("sub")
    if sub is None:
        raise credentials_exc
    try:
        user_id = int(sub)
    except (TypeError, ValueError) as exc:
        raise credentials_exc from exc

    user = await get_user_by_id(db, user_id)
    if user is None:
        raise credentials_exc
    if user.status != UserStatus.NORMAL:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_permission(permission_code: str) -> Callable:
    """Dependency factory: returns a dependency that 403s unless the
    current user has `permission_code` (super-users always pass).

    Usage:
        @router.delete("/users/{user_id}")
        async def delete_user(
            user_id: int,
            current_user: Annotated[User, Depends(require_permission("user:delete"))],
        ): ...
    """

    async def checker(
        db: DBSession,
        current_user: CurrentUser,
    ) -> User:
        if current_user.is_super:
            return current_user
        ok = await check_user_permission(
            db, user_id=current_user.id, permission_code=permission_code
        )
        if not ok:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied",
            )
        return current_user

    return checker
