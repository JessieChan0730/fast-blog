"""Tests for the notification app routes.

The model is generic but the only producer right now is the password-reset
flow. These tests poke the CRUD-ish endpoints directly so we don't have to
go through that flow each time.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.notification import services as notification_services
from src.apps.notification.models import NotificationType
from src.apps.operation_log.models import OperationLog
from src.apps.user import services as user_services
from src.apps.user.models import User
from src.core.config import settings
from src.core.constants import Permissions, Roles
from src.core.security import create_access_token

API = settings.APP_PREFIX


async def _role_id(db: AsyncSession, role_code: str) -> int:
    await user_services.sync_rbac(db)
    role = await user_services.get_role_by_code(db, role_code)
    assert role is not None
    return role.id


async def _make_user(
    db: AsyncSession,
    *,
    username: str,
    email: str,
    role_code: str = Roles.NORMAL_USER,
) -> User:
    role_id = await _role_id(db, role_code)
    return await user_services.create_user(
        db,
        username=username,
        password="pw-test-123456",
        email=email,
        role_ids=[role_id],
    )


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _data(response) -> object:
    body = response.json()
    assert body["code"] == 200
    assert body["msg"] == "请求成功"
    return body["data"]


@pytest.fixture
async def alice_and_bob(db_session: AsyncSession) -> tuple[User, User]:
    alice = await _make_user(db_session, username="alice", email="a@example.com")
    bob = await _make_user(db_session, username="bob", email="b@example.com")
    return alice, bob


async def test_sync_rbac_seeds_notification_permissions_and_role_bindings(
    db_session: AsyncSession,
) -> None:
    result = await user_services.sync_rbac(db_session)
    expected_permissions = {
        Permissions.ARTICLE_READ,
        Permissions.CATEGORY_READ,
        Permissions.COMMENT_READ,
        Permissions.PHOTO_READ,
        Permissions.FRIEND_LINK_READ,
        Permissions.SITE_PROFILE_READ,
        Permissions.SITE_CONFIG_READ,
        Permissions.CMS_MENU_READ,
        Permissions.CMS_MENU_UPDATE,
        Permissions.NOTIFICATION_READ,
        Permissions.NOTIFICATION_DELETE,
    }
    assert expected_permissions.issubset(set(result["added_permissions"]))

    admin = await user_services.get_role_by_code(db_session, Roles.ADMIN)
    normal = await user_services.get_role_by_code(db_session, Roles.NORMAL_USER)
    assert admin is not None
    assert normal is not None

    admin_codes = {p.code for p in admin.permissions}
    normal_codes = {p.code for p in normal.permissions}
    assert expected_permissions.issubset(admin_codes)
    assert Permissions.NOTIFICATION_READ in normal_codes
    assert Permissions.CMS_MENU_READ not in normal_codes
    assert Permissions.USER_READ not in normal_codes
    assert Permissions.NOTIFICATION_DELETE not in normal_codes
    assert Permissions.SITE_CONFIG_READ not in normal_codes

    second_result = await user_services.sync_rbac(db_session)
    assert second_result == {
        "added_permissions": [],
        "added_roles": [],
        "added_bindings": [],
    }


async def test_routes_require_auth(client: AsyncClient) -> None:
    r = await client.get(f"{API}/notifications")
    assert r.status_code == 401
    r = await client.get(f"{API}/notifications/unread-count")
    assert r.status_code == 401
    r = await client.patch(f"{API}/notifications/1/read")
    assert r.status_code == 401
    r = await client.delete(f"{API}/notifications/1")
    assert r.status_code == 401
    r = await client.post(f"{API}/notifications/read-all")
    assert r.status_code == 401


async def test_list_filters_by_recipient(
    client: AsyncClient,
    db_session: AsyncSession,
    alice_and_bob: tuple[User, User],
) -> None:
    alice, bob = alice_and_bob
    await notification_services.create_notification(
        db_session,
        recipient_id=alice.id,
        type=NotificationType.PASSWORD_RESET_REQUEST,
        title="for alice",
        content="{}",
    )
    await notification_services.create_notification(
        db_session,
        recipient_id=bob.id,
        type=NotificationType.PASSWORD_RESET_REQUEST,
        title="for bob",
        content="{}",
    )

    r_alice = await client.get(f"{API}/notifications", headers=_auth(alice))
    assert r_alice.status_code == 200
    body = _data(r_alice)
    assert body["total"] == 1
    assert body["items"][0]["title"] == "for alice"

    r_bob = await client.get(f"{API}/notifications", headers=_auth(bob))
    assert _data(r_bob)["items"][0]["title"] == "for bob"


async def test_unread_count(
    client: AsyncClient,
    db_session: AsyncSession,
    alice_and_bob: tuple[User, User],
) -> None:
    alice, _ = alice_and_bob
    for i in range(3):
        await notification_services.create_notification(
            db_session,
            recipient_id=alice.id,
            type=NotificationType.PASSWORD_RESET_REQUEST,
            title=f"msg {i}",
        )

    r = await client.get(f"{API}/notifications/unread-count", headers=_auth(alice))
    assert r.status_code == 200
    assert _data(r) == {"unread": 3}


async def test_mark_read_flips_flag(
    client: AsyncClient,
    db_session: AsyncSession,
    alice_and_bob: tuple[User, User],
) -> None:
    alice, _ = alice_and_bob
    n = await notification_services.create_notification(
        db_session,
        recipient_id=alice.id,
        type=NotificationType.PASSWORD_RESET_REQUEST,
        title="hi",
    )
    assert n.read is False

    r = await client.patch(f"{API}/notifications/{n.id}/read", headers=_auth(alice))
    assert r.status_code == 200
    assert _data(r)["read"] is True

    r2 = await client.get(f"{API}/notifications/unread-count", headers=_auth(alice))
    assert _data(r2) == {"unread": 0}


async def test_mark_read_404_for_other_users_notification(
    client: AsyncClient,
    db_session: AsyncSession,
    alice_and_bob: tuple[User, User],
) -> None:
    alice, bob = alice_and_bob
    n = await notification_services.create_notification(
        db_session,
        recipient_id=alice.id,
        type=NotificationType.PASSWORD_RESET_REQUEST,
        title="alice only",
    )

    r = await client.patch(f"{API}/notifications/{n.id}/read", headers=_auth(bob))
    assert r.status_code == 404


async def test_mark_all_read(
    client: AsyncClient,
    db_session: AsyncSession,
    alice_and_bob: tuple[User, User],
) -> None:
    alice, bob = alice_and_bob
    for i in range(2):
        await notification_services.create_notification(
            db_session,
            recipient_id=alice.id,
            type=NotificationType.PASSWORD_RESET_REQUEST,
            title=f"a{i}",
        )
    bob_n = await notification_services.create_notification(
        db_session,
        recipient_id=bob.id,
        type=NotificationType.PASSWORD_RESET_REQUEST,
        title="bob",
    )

    r = await client.post(f"{API}/notifications/read-all", headers=_auth(alice))
    assert r.status_code == 200
    assert _data(r) == {"unread": 0}

    # Alice all read; Bob's notification still unread.
    r_bob = await client.get(f"{API}/notifications/unread-count", headers=_auth(bob))
    assert _data(r_bob) == {"unread": 1}
    assert bob_n.read is False


async def test_list_unread_only_filter(
    client: AsyncClient,
    db_session: AsyncSession,
    alice_and_bob: tuple[User, User],
) -> None:
    alice, _ = alice_and_bob
    n1 = await notification_services.create_notification(
        db_session,
        recipient_id=alice.id,
        type=NotificationType.PASSWORD_RESET_REQUEST,
        title="read",
    )
    await notification_services.mark_read(db_session, n1)
    await notification_services.create_notification(
        db_session,
        recipient_id=alice.id,
        type=NotificationType.PASSWORD_RESET_REQUEST,
        title="unread",
    )

    r_all = await client.get(f"{API}/notifications", headers=_auth(alice))
    assert _data(r_all)["total"] == 2

    r_unread = await client.get(f"{API}/notifications?unread_only=true", headers=_auth(alice))
    body = _data(r_unread)
    assert body["total"] == 1
    assert body["items"][0]["title"] == "unread"


async def test_delete_notification_removes_own_notification_and_logs_operation(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    alice = await _make_user(
        db_session,
        username="alice-admin",
        email="alice-admin@example.com",
        role_code=Roles.ADMIN,
    )
    n = await notification_services.create_notification(
        db_session,
        recipient_id=alice.id,
        type=NotificationType.PASSWORD_RESET_REQUEST,
        title="delete me",
        content='{"code":"123456"}',
    )

    r = await client.delete(f"{API}/notifications/{n.id}", headers=_auth(alice))
    assert r.status_code == 204
    assert r.content == b""

    r_list = await client.get(f"{API}/notifications", headers=_auth(alice))
    assert _data(r_list)["total"] == 0

    logs = (await db_session.execute(select(OperationLog))).scalars().all()
    assert len(logs) == 1
    log = logs[0]
    assert log.user_id == alice.id
    assert log.module == "notification"
    assert log.action == "delete"
    assert log.target_type == "notification"
    assert log.target_id == str(n.id)
    assert log.detail["title"] == "delete me"
    assert log.detail["type"] == NotificationType.PASSWORD_RESET_REQUEST


async def test_delete_notification_requires_delete_permission(
    client: AsyncClient,
    db_session: AsyncSession,
    alice_and_bob: tuple[User, User],
) -> None:
    alice, _ = alice_and_bob
    n = await notification_services.create_notification(
        db_session,
        recipient_id=alice.id,
        type=NotificationType.PASSWORD_RESET_REQUEST,
        title="cannot delete me",
    )

    r = await client.delete(f"{API}/notifications/{n.id}", headers=_auth(alice))
    assert r.status_code == 403

    r_list = await client.get(f"{API}/notifications", headers=_auth(alice))
    assert _data(r_list)["total"] == 1

    logs = (await db_session.execute(select(OperationLog))).scalars().all()
    assert logs == []


async def test_delete_notification_404_for_other_users_notification(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    alice = await _make_user(
        db_session,
        username="alice-admin",
        email="alice-admin@example.com",
        role_code=Roles.ADMIN,
    )
    bob = await _make_user(
        db_session,
        username="bob-admin",
        email="bob-admin@example.com",
        role_code=Roles.ADMIN,
    )
    n = await notification_services.create_notification(
        db_session,
        recipient_id=alice.id,
        type=NotificationType.PASSWORD_RESET_REQUEST,
        title="alice only",
    )

    r = await client.delete(f"{API}/notifications/{n.id}", headers=_auth(bob))
    assert r.status_code == 404

    r_alice = await client.get(f"{API}/notifications", headers=_auth(alice))
    assert _data(r_alice)["total"] == 1

    logs = (await db_session.execute(select(OperationLog))).scalars().all()
    assert logs == []
