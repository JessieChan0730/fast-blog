"""Tests for the role-based code password-reset flow.

Covers:
    POST /api/v1/auth/password/forgot       — super path / normal path
    POST /api/v1/auth/password/verify-code  — exchanges code for a JWT
    POST /api/v1/auth/password/reset        — sets the new password

SMTP is stubbed via monkeypatching the two send_* coroutines that the
services layer calls. Redis is overridden by `conftest.fake_redis` so
the suite never touches a real Redis instance.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock

import pytest
from fakeredis.aioredis import FakeRedis
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.notification.models import Notification, NotificationType
from src.apps.user import services
from src.apps.user.models import User
from src.core.config import settings
from src.core.constants import UserStatus
from src.core.security import create_access_token, create_refresh_token

API = settings.APP_PREFIX


@pytest.fixture
def code_mail_stub(monkeypatch) -> AsyncMock:
    stub = AsyncMock(return_value=None)
    monkeypatch.setattr("src.apps.user.services.send_password_reset_code_email", stub)
    return stub


@pytest.fixture
def admin_mail_stub(monkeypatch) -> AsyncMock:
    stub = AsyncMock(return_value=None)
    monkeypatch.setattr("src.apps.user.services.send_password_reset_admin_notice_email", stub)
    return stub


async def _make_user(
    db: AsyncSession,
    *,
    username: str = "alice",
    email: str | None = "alice@example.com",
    password: str = "old-password-123",
    is_super: bool = False,
    status_value: str = UserStatus.NORMAL,
) -> User:
    user = await services.create_user(
        db,
        username=username,
        password=password,
        email=email,
        is_super=is_super,
    )
    if status_value != UserStatus.NORMAL:
        user.status = status_value
        await db.commit()
    return user


def _code_key(user_id: int) -> str:
    return f"pwd_reset:code:{user_id}"


def _cooldown_key(user_id: int) -> str:
    return f"pwd_reset:cooldown:{user_id}"


def _data(response) -> object:
    body = response.json()
    assert body["code"] == 200
    assert body["msg"] == "请求成功"
    return body["data"]


# ---------------------------------------------------------------------------
# /auth/password/forgot — super path
# ---------------------------------------------------------------------------


async def test_forgot_super_path_emails_named_super_user_only(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis: FakeRedis,
    code_mail_stub: AsyncMock,
    admin_mail_stub: AsyncMock,
) -> None:
    named = await _make_user(
        db_session, username="admin1", email="picked@example.com", is_super=True
    )
    # Second super-admin must NOT receive anything when the requester names admin1.
    await _make_user(db_session, username="admin2", email="other@example.com", is_super=True)

    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "super", "username": named.username},
        headers={"Accept-Language": "en-US"},
    )
    assert response.status_code == 204

    stored = await fake_redis.get(_code_key(named.id))
    assert stored is not None and len(stored) == 6

    assert code_mail_stub.await_count == 1
    assert code_mail_stub.await_args.kwargs["to"] == named.email
    assert code_mail_stub.await_args.kwargs["code"] == stored
    assert code_mail_stub.await_args.kwargs["locale"] == "en-US"

    # Admin-notice path must not fire on the super branch.
    assert admin_mail_stub.await_count == 0

    # No notifications on the super branch.
    rows = (await db_session.execute(select(Notification))).scalars().all()
    assert list(rows) == []


async def test_forgot_super_path_unknown_username_returns_400(
    client: AsyncClient,
    fake_redis: FakeRedis,
    code_mail_stub: AsyncMock,
) -> None:
    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "super", "username": "ghost"},
    )
    assert response.status_code == 400
    assert response.json()["err"] == "未找到匹配的超级管理员用户"
    assert code_mail_stub.await_count == 0
    assert await fake_redis.keys("pwd_reset:*") == []


async def test_forgot_super_path_rejects_non_super(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis: FakeRedis,
    code_mail_stub: AsyncMock,
) -> None:
    """Naming a normal user via the super branch must not leak a code
    to them — would otherwise let any caller drive a self-service reset
    on any account."""
    normal = await _make_user(db_session, username="bob", email="b@example.com")
    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "super", "username": normal.username},
    )
    assert response.status_code == 400
    assert response.json()["err"] == "未找到匹配的超级管理员用户"
    assert code_mail_stub.await_count == 0
    assert await fake_redis.get(_code_key(normal.id)) is None


async def test_forgot_super_path_super_without_email_is_silent(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis: FakeRedis,
    code_mail_stub: AsyncMock,
) -> None:
    sup = await _make_user(db_session, username="admin1", email=None, is_super=True)
    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "super", "username": sup.username},
    )
    assert response.status_code == 400
    assert response.json()["err"] == "该超级管理员账号未配置邮箱"
    assert code_mail_stub.await_count == 0
    assert await fake_redis.get(_code_key(sup.id)) is None


# ---------------------------------------------------------------------------
# /auth/password/forgot — normal path
# ---------------------------------------------------------------------------


async def test_forgot_normal_path_notifies_super_users(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis: FakeRedis,
    code_mail_stub: AsyncMock,
    admin_mail_stub: AsyncMock,
) -> None:
    super_a = await _make_user(db_session, username="admin1", email="a@example.com", is_super=True)
    super_b = await _make_user(db_session, username="admin2", email="b@example.com", is_super=True)
    user = await _make_user(db_session, username="bob", email="bob@example.com")

    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "normal", "username": user.username},
        headers={"Accept-Language": "zh-CN"},
    )
    assert response.status_code == 204

    stored = await fake_redis.get(_code_key(user.id))
    assert stored is not None and len(stored) == 6

    # Code email to the user themselves: NOT sent on the normal branch.
    assert code_mail_stub.await_count == 0

    # One admin-notice email per super-user.
    assert admin_mail_stub.await_count == 2
    recipients = sorted(call.kwargs["to"] for call in admin_mail_stub.await_args_list)
    assert recipients == sorted([super_a.email, super_b.email])
    for call in admin_mail_stub.await_args_list:
        assert call.kwargs["code"] == stored
        assert call.kwargs["requesting_username"] == user.username
        assert call.kwargs["locale"] == "zh-CN"

    rows = list(
        (await db_session.execute(select(Notification).order_by(Notification.recipient_id.asc())))
        .scalars()
        .all()
    )
    assert len(rows) == 2
    for row in rows:
        assert row.type == NotificationType.PASSWORD_RESET_REQUEST
        payload = json.loads(row.content)
        assert payload["code"] == stored
        assert payload["user_id"] == user.id
        assert payload["username"] == user.username


async def test_forgot_normal_path_unknown_username_returns_400(
    client: AsyncClient,
    fake_redis: FakeRedis,
    code_mail_stub: AsyncMock,
    admin_mail_stub: AsyncMock,
) -> None:
    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "normal", "username": "ghost"},
    )
    assert response.status_code == 400
    assert response.json()["err"] == "未找到匹配的普通用户"
    assert code_mail_stub.await_count == 0
    assert admin_mail_stub.await_count == 0
    assert await fake_redis.keys("pwd_reset:*") == []


async def test_forgot_normal_path_rejects_super_user(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis: FakeRedis,
    admin_mail_stub: AsyncMock,
) -> None:
    """A super-admin who picks the 'I'm a normal user' branch must not
    accidentally trigger the admin-fanout against themselves."""
    sup = await _make_user(db_session, username="admin1", email="a@example.com", is_super=True)
    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "normal", "username": sup.username},
    )
    assert response.status_code == 400
    assert response.json()["err"] == "未找到匹配的普通用户"
    assert admin_mail_stub.await_count == 0
    assert await fake_redis.get(_code_key(sup.id)) is None


async def test_forgot_disabled_user_is_silent(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis: FakeRedis,
    admin_mail_stub: AsyncMock,
) -> None:
    user = await _make_user(db_session, status_value=UserStatus.DISABLED)
    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "normal", "username": user.username},
    )
    assert response.status_code == 400
    assert response.json()["err"] == "未找到匹配的普通用户"
    assert admin_mail_stub.await_count == 0
    assert await fake_redis.get(_code_key(user.id)) is None


async def test_forgot_rejects_missing_identifier(client: AsyncClient) -> None:
    r1 = await client.post(f"{API}/auth/password/forgot", json={"role": "super"})
    assert r1.status_code == 422

    r2 = await client.post(f"{API}/auth/password/forgot", json={"role": "normal"})
    assert r2.status_code == 422


async def test_forgot_cooldown_silently_skips_second_call(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis: FakeRedis,
    code_mail_stub: AsyncMock,
) -> None:
    sup = await _make_user(db_session, username="admin1", email="a@example.com", is_super=True)

    r1 = await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "super", "username": sup.username},
    )
    assert r1.status_code == 204
    first_code = await fake_redis.get(_code_key(sup.id))
    assert first_code is not None
    assert code_mail_stub.await_count == 1

    r2 = await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "super", "username": sup.username},
    )
    assert r2.status_code == 204
    # No second send and the code wasn't refreshed.
    assert code_mail_stub.await_count == 1
    assert await fake_redis.get(_code_key(sup.id)) == first_code


# ---------------------------------------------------------------------------
# /auth/password/verify-code
# ---------------------------------------------------------------------------


async def test_verify_code_returns_token_and_deletes_key(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis: FakeRedis,
    code_mail_stub: AsyncMock,
) -> None:
    sup = await _make_user(db_session, username="admin1", email="a@example.com", is_super=True)
    await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "super", "username": sup.username},
    )
    code = await fake_redis.get(_code_key(sup.id))
    assert code is not None

    response = await client.post(
        f"{API}/auth/password/verify-code",
        json={"username": sup.username, "code": code},
    )
    assert response.status_code == 200
    assert _data(response)["token"]

    # Single-use — key gone after a successful verification.
    assert await fake_redis.get(_code_key(sup.id)) is None


async def test_verify_code_wrong_code_returns_400(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis: FakeRedis,
    code_mail_stub: AsyncMock,
) -> None:
    sup = await _make_user(db_session, username="admin1", email="a@example.com", is_super=True)
    await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "super", "username": sup.username},
    )

    response = await client.post(
        f"{API}/auth/password/verify-code",
        json={"username": sup.username, "code": "000000"},
    )
    assert response.status_code == 400
    assert response.json()["err"] == "验证码无效或已过期"
    # Wrong attempt does NOT consume the key.
    assert await fake_redis.get(_code_key(sup.id)) is not None


async def test_verify_code_no_key_returns_400(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    sup = await _make_user(db_session, username="admin1", email="a@example.com", is_super=True)
    response = await client.post(
        f"{API}/auth/password/verify-code",
        json={"username": sup.username, "code": "123456"},
    )
    assert response.status_code == 400


async def test_verify_code_unknown_username_returns_400(client: AsyncClient) -> None:
    response = await client.post(
        f"{API}/auth/password/verify-code",
        json={"username": "ghost", "code": "123456"},
    )
    assert response.status_code == 400


async def test_verify_code_disabled_user_returns_400(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis: FakeRedis,
) -> None:
    user = await _make_user(db_session)
    await fake_redis.set(_code_key(user.id), "123456", ex=300)
    user.status = UserStatus.DISABLED
    await db_session.commit()

    response = await client.post(
        f"{API}/auth/password/verify-code",
        json={"username": user.username, "code": "123456"},
    )
    assert response.status_code == 400


async def test_verify_code_rejects_non_six_digits(client: AsyncClient) -> None:
    r1 = await client.post(
        f"{API}/auth/password/verify-code",
        json={"username": "alice", "code": "12a456"},
    )
    assert r1.status_code == 422

    r2 = await client.post(
        f"{API}/auth/password/verify-code",
        json={"username": "alice", "code": "12345"},
    )
    assert r2.status_code == 422


# ---------------------------------------------------------------------------
# /auth/password/reset (end-to-end)
# ---------------------------------------------------------------------------


async def test_full_flow_super_user_can_reset_and_login(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis: FakeRedis,
    code_mail_stub: AsyncMock,
) -> None:
    sup = await _make_user(db_session, username="admin1", email="a@example.com", is_super=True)

    r1 = await client.post(
        f"{API}/auth/password/forgot",
        json={"role": "super", "username": sup.username},
    )
    assert r1.status_code == 204
    code = await fake_redis.get(_code_key(sup.id))

    r2 = await client.post(
        f"{API}/auth/password/verify-code",
        json={"username": sup.username, "code": code},
    )
    assert r2.status_code == 200
    token = _data(r2)["token"]

    r3 = await client.post(
        f"{API}/auth/password/reset",
        json={"token": token, "new_password": "brand-new-pass-456"},
    )
    assert r3.status_code == 204

    bad = await client.post(
        f"{API}/auth/login/json",
        json={"username": sup.username, "password": "old-password-123"},
    )
    assert bad.status_code == 401

    good = await client.post(
        f"{API}/auth/login/json",
        json={"username": sup.username, "password": "brand-new-pass-456"},
    )
    assert good.status_code == 200
    assert _data(good)["access_token"]


async def test_reset_rejects_garbage_token(client: AsyncClient) -> None:
    response = await client.post(
        f"{API}/auth/password/reset",
        json={"token": "not.a.real.jwt", "new_password": "whatever-123"},
    )
    assert response.status_code == 401


async def test_reset_rejects_wrong_token_type(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    user = await _make_user(db_session)
    access = create_access_token(user.id)

    r1 = await client.post(
        f"{API}/auth/password/reset",
        json={"token": access, "new_password": "whatever-123"},
    )
    assert r1.status_code == 401

    refresh = create_refresh_token(user.id)
    r2 = await client.post(
        f"{API}/auth/password/reset",
        json={"token": refresh, "new_password": "whatever-123"},
    )
    assert r2.status_code == 401


async def test_reset_enforces_min_length(client: AsyncClient) -> None:
    response = await client.post(
        f"{API}/auth/password/reset",
        json={"token": "anything", "new_password": "short"},
    )
    assert response.status_code == 422
