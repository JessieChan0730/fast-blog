"""Tests for the password-reset flow.

Covers POST /api/v1/auth/password/forgot and POST /api/v1/auth/password/reset.
SMTP is stubbed out via monkeypatching `src.core.email.send_password_reset_email`
so the suite never touches a real mail server.
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.user import services
from src.apps.user.models import User
from src.core.config import settings
from src.core.constants import UserStatus
from src.core.security import (
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
)

API = settings.APP_PREFIX


@pytest.fixture
def mail_stub(monkeypatch) -> AsyncMock:
    """Replace the SMTP-sending coroutine so the suite never tries to talk
    to a real mail server. Returns the AsyncMock so individual tests can
    inspect call arguments."""
    stub = AsyncMock(return_value=None)
    monkeypatch.setattr("src.apps.user.routes.send_password_reset_email", stub)
    return stub


async def _make_user(
    db: AsyncSession,
    *,
    username: str = "alice",
    email: str = "alice@example.com",
    password: str = "old-password-123",
    status_value: str = UserStatus.NORMAL,
) -> User:
    user = await services.create_user(db, username=username, password=password, email=email)
    if status_value != UserStatus.NORMAL:
        user.status = status_value
        await db.commit()
    return user


async def test_forgot_password_existing_email_sends_mail(
    client: AsyncClient, db_session: AsyncSession, mail_stub: AsyncMock
) -> None:
    await _make_user(db_session)

    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"email": "alice@example.com"},
    )
    assert response.status_code == 204
    # BackgroundTasks are flushed when AsyncClient finishes the request.
    assert mail_stub.await_count == 1
    kwargs = mail_stub.await_args.kwargs
    assert kwargs["to"] == "alice@example.com"
    assert kwargs["username"] == "alice"
    assert kwargs["reset_url"].startswith(
        f"{settings.FRONTEND_BASE_URL.rstrip('/')}{settings.PASSWORD_RESET_PATH}?token="
    )


async def test_forgot_password_unknown_email_is_silent(
    client: AsyncClient, mail_stub: AsyncMock
) -> None:
    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"email": "ghost@example.com"},
    )
    # Same 204 as the happy path — endpoint must not leak whether the email
    # is registered. And no mail is sent.
    assert response.status_code == 204
    assert mail_stub.await_count == 0


async def test_forgot_password_disabled_user_is_silent(
    client: AsyncClient, db_session: AsyncSession, mail_stub: AsyncMock
) -> None:
    await _make_user(db_session, status_value=UserStatus.DISABLED)

    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"email": "alice@example.com"},
    )
    assert response.status_code == 204
    assert mail_stub.await_count == 0


async def test_forgot_password_rejects_invalid_email(
    client: AsyncClient, mail_stub: AsyncMock
) -> None:
    response = await client.post(
        f"{API}/auth/password/forgot",
        json={"email": "not-an-email"},
    )
    assert response.status_code == 422
    assert mail_stub.await_count == 0


async def test_reset_password_succeeds_and_allows_login(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    user = await _make_user(db_session)
    token = create_password_reset_token(user.id)

    response = await client.post(
        f"{API}/auth/password/reset",
        json={"token": token, "new_password": "brand-new-pass-456"},
    )
    assert response.status_code == 204

    # Old password rejected, new password accepted.
    bad_login = await client.post(
        f"{API}/auth/login/json",
        json={"username": "alice", "password": "old-password-123"},
    )
    assert bad_login.status_code == 401

    good_login = await client.post(
        f"{API}/auth/login/json",
        json={"username": "alice", "password": "brand-new-pass-456"},
    )
    assert good_login.status_code == 200
    body = good_login.json()
    assert body["access_token"]
    assert body["refresh_token"]


async def test_reset_password_rejects_garbage_token(client: AsyncClient) -> None:
    response = await client.post(
        f"{API}/auth/password/reset",
        json={"token": "not.a.real.jwt", "new_password": "whatever-123"},
    )
    assert response.status_code == 401


async def test_reset_password_rejects_wrong_token_type(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """An access token must not double as a password-reset token, even if
    forged with the same secret — `type` claim is checked."""
    user = await _make_user(db_session)
    access = create_access_token(user.id)

    response = await client.post(
        f"{API}/auth/password/reset",
        json={"token": access, "new_password": "whatever-123"},
    )
    assert response.status_code == 401

    refresh = create_refresh_token(user.id)
    response2 = await client.post(
        f"{API}/auth/password/reset",
        json={"token": refresh, "new_password": "whatever-123"},
    )
    assert response2.status_code == 401


async def test_reset_password_rejects_disabled_user(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    user = await _make_user(db_session)
    token = create_password_reset_token(user.id)
    user.status = UserStatus.DISABLED
    await db_session.commit()

    response = await client.post(
        f"{API}/auth/password/reset",
        json={"token": token, "new_password": "whatever-123"},
    )
    assert response.status_code == 401


async def test_reset_password_enforces_min_length(client: AsyncClient) -> None:
    response = await client.post(
        f"{API}/auth/password/reset",
        json={"token": "anything", "new_password": "short"},
    )
    assert response.status_code == 422
