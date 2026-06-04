"""Tests for CMS-facing user API routes."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.user import services as user_services
from src.apps.user.models import User
from src.core.config import settings
from src.core.constants import Permissions
from src.core.security import create_access_token

API = settings.APP_PREFIX


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


async def test_create_user_wraps_success_response(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await user_services.create_user(
        db_session,
        username="admin",
        password="admin-pass-123",
        is_super=True,
    )

    response = await client.post(
        f"{API}/users",
        headers=_auth(admin),
        json={"username": "cheng1", "password": "new-pass-123"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["code"] == 200
    assert body["msg"] == "请求成功"
    assert body["data"]["username"] == "cheng1"


async def test_create_user_duplicate_username_returns_backend_err(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await user_services.create_user(
        db_session,
        username="admin",
        password="admin-pass-123",
        is_super=True,
    )
    await user_services.create_user(
        db_session,
        username="cheng",
        password="old-pass-123",
    )

    response = await client.post(
        f"{API}/users",
        headers=_auth(admin),
        json={"username": "cheng", "password": "new-pass-123"},
    )

    assert response.status_code == 409
    assert response.json() == {"code": 409, "err": "username already taken: 'cheng'"}


async def test_sync_rbac_includes_comment_update_permission(
    db_session: AsyncSession,
) -> None:
    await user_services.sync_rbac(db_session)

    permission = await user_services.get_permission_by_code(
        db_session,
        Permissions.COMMENT_UPDATE,
    )

    assert permission is not None
    assert permission.name == "审核评论"
