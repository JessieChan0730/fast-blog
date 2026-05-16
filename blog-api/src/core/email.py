"""SMTP / outbound email.

Wraps `fastapi-mail` with a lazy singleton and a single helper for the
password-reset email. SMTP credentials live in settings (see `MAIL_*`
keys in `core.config`).

If `MAIL_SERVER` or `MAIL_FROM` is blank the mailer is intentionally not
constructed and `send_password_reset_email` becomes a no-op — the
password-reset endpoint still returns 204 so account-existence isn't
leaked. The reset URL is logged at WARNING level in that case so a
developer running without SMTP can still complete the flow by copying
the link from the log.
"""

from __future__ import annotations

import logging
from functools import lru_cache

from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType

from src.core.config import settings

logger = logging.getLogger(__name__)


def _is_configured() -> bool:
    return bool(settings.MAIL_SERVER and settings.MAIL_FROM)


@lru_cache
def _mailer() -> FastMail | None:
    if not _is_configured():
        return None
    config = ConnectionConfig(
        MAIL_USERNAME=settings.MAIL_USERNAME,
        MAIL_PASSWORD=settings.MAIL_PASSWORD,
        MAIL_FROM=settings.MAIL_FROM,
        MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
        MAIL_PORT=settings.MAIL_PORT,
        MAIL_SERVER=settings.MAIL_SERVER,
        MAIL_STARTTLS=settings.MAIL_STARTTLS,
        MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
        TIMEOUT=settings.MAIL_TIMEOUT,
        USE_CREDENTIALS=bool(settings.MAIL_USERNAME and settings.MAIL_PASSWORD),
        VALIDATE_CERTS=True,
    )
    return FastMail(config)


_RESET_HTML_TEMPLATE = """\
<div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 520px; margin: 0 auto; padding: 24px;">
  <h2 style="color: #111; margin: 0 0 16px;">{app_name} — Password Reset</h2>
  <p style="color: #333;">Hi <strong>{username}</strong>,</p>
  <p style="color: #333;">
    We received a request to reset your password. Click the button below to
    choose a new one. This link will expire in {expires_minutes} minutes.
  </p>
  <p style="margin: 32px 0;">
    <a href="{reset_url}"
       style="background:#111; color:#fff; padding:12px 24px;
              text-decoration:none; border-radius:6px; display:inline-block;">
      Reset Password
    </a>
  </p>
  <p style="color: #666; font-size: 12px; word-break: break-all;">
    Or copy this URL into your browser:<br>{reset_url}
  </p>
  <hr style="border: none; border-top: 1px solid #eee; margin: 24px 0;">
  <p style="color: #999; font-size: 12px;">
    If you didn't request this, you can safely ignore this email — your
    password will not change.
  </p>
</div>
"""


async def send_password_reset_email(*, to: str, reset_url: str, username: str) -> None:
    """Send the password-reset link to `to`.

    Returns silently when SMTP isn't configured so dev environments without
    a mail server don't 500. Failures are logged rather than raised because
    callers schedule this through `BackgroundTasks`.
    """
    mailer = _mailer()
    if mailer is None:
        logger.warning(
            "MAIL_SERVER not configured; skipping password-reset email to %s. Reset URL: %s",
            to,
            reset_url,
        )
        return

    body = _RESET_HTML_TEMPLATE.format(
        app_name=settings.APP_NAME,
        username=username,
        reset_url=reset_url,
        expires_minutes=settings.JWT_PASSWORD_RESET_EXPIRE_MINUTES,
    )
    msg = MessageSchema(
        subject=f"Reset your {settings.APP_NAME} password",
        recipients=[to],
        body=body,
        subtype=MessageType.html,
    )
    try:
        await mailer.send_message(msg)
    except Exception:
        logger.exception("Failed to send password-reset email to %s", to)
