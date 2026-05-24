"""Password hashing and JWT helpers.

Routes/dependencies will compose these primitives; this module stays
free of FastAPI imports so it can be reused in scripts and tests.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from src.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_REFRESH = "refresh"
TOKEN_TYPE_PASSWORD_RESET = "password_reset"


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _create_token(
    subject: str | int,
    *,
    token_type: str,
    expires_delta: timedelta,
    extra: dict[str, Any] | None = None,
) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "iat": now,
        "exp": now + expires_delta,
        "type": token_type,
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(subject: str | int, extra: dict[str, Any] | None = None) -> str:
    return _create_token(
        subject,
        token_type=TOKEN_TYPE_ACCESS,
        expires_delta=timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES),
        extra=extra,
    )


def create_refresh_token(subject: str | int) -> str:
    return _create_token(
        subject,
        token_type=TOKEN_TYPE_REFRESH,
        expires_delta=timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS),
    )


def create_password_reset_token(subject: str | int, *, expires_minutes: int | None = None) -> str:
    """Mint a password-reset JWT.

    `expires_minutes` overrides the default
    `JWT_PASSWORD_RESET_EXPIRE_MINUTES` when supplied. The code-based
    forgot-password flow passes the shorter
    `JWT_PASSWORD_RESET_AFTER_CODE_EXPIRE_MINUTES` here so the token
    only stays valid long enough for the user to finish the reset form.
    """
    minutes = (
        expires_minutes
        if expires_minutes is not None
        else settings.JWT_PASSWORD_RESET_EXPIRE_MINUTES
    )
    return _create_token(
        subject,
        token_type=TOKEN_TYPE_PASSWORD_RESET,
        expires_delta=timedelta(minutes=minutes),
    )


class TokenError(Exception):
    """Raised when a token is malformed, expired, or has the wrong type."""


def decode_token(token: str, expected_type: str | None = None) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except JWTError as exc:
        raise TokenError(str(exc)) from exc

    if expected_type and payload.get("type") != expected_type:
        raise TokenError(f"unexpected token type: {payload.get('type')!r}")
    return payload
