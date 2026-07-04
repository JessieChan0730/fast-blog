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


async def test_sync_rbac_includes_cms_menu_create_delete_permissions(
    db_session: AsyncSession,
) -> None:
    await user_services.sync_rbac(db_session)

    create_permission = await user_services.get_permission_by_code(
        db_session,
        Permissions.CMS_MENU_CREATE,
    )
    delete_permission = await user_services.get_permission_by_code(
        db_session,
        Permissions.CMS_MENU_DELETE,
    )

    assert create_permission is not None
    assert delete_permission is not None


async def test_permission_delete_rejects_builtin_permission(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await user_services.create_user(
        db_session,
        username="admin",
        password="admin-pass-123",
        is_super=True,
    )
    await user_services.sync_rbac(db_session)
    permission = await user_services.get_permission_by_code(db_session, Permissions.USER_READ)
    assert permission is not None

    response = await client.delete(
        f"{API}/permissions/{permission.id}",
        headers=_auth(admin),
    )

    assert response.status_code == 409
    assert "built-in permission cannot be deleted" in response.json()["err"]


async def test_permission_create_and_delete_custom_permission(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await user_services.create_user(
        db_session,
        username="admin",
        password="admin-pass-123",
        is_super=True,
    )

    create_response = await client.post(
        f"{API}/permissions",
        headers=_auth(admin),
        json={
            "code": "custom_report:read",
            "name": "Read custom report",
            "group": "custom_report",
        },
    )

    assert create_response.status_code == 201
    permission_id = create_response.json()["data"]["id"]

    delete_response = await client.delete(
        f"{API}/permissions/{permission_id}",
        headers=_auth(admin),
    )

    assert delete_response.status_code == 204
    assert await user_services.get_permission_by_code(db_session, "custom_report:read") is None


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
    assert response.json() == {"code": 409, "err": "用户名已被占用：'cheng'"}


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
