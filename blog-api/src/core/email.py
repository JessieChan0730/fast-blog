"""SMTP / outbound email.

Wraps `fastapi-mail` with a lazy singleton and two helpers for the
password-reset code flow:

- `send_password_reset_code_email` — emails the 6-digit code directly to
  the requesting super-user.
- `send_password_reset_admin_notice_email` — notifies every super-user
  when a normal user requests a reset, including the code they need to
  relay back to the requester.

If `MAIL_SERVER` or `MAIL_FROM` is blank the mailer is intentionally
not constructed and both helpers become no-ops — the password-reset
endpoint still returns 204 so account existence isn't leaked. The code
is logged at WARNING level in that case so a developer running without
SMTP can still complete the flow by reading it from the log.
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


_CODE_HTML_TEMPLATE = """\
<div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 520px; margin: 0 auto; padding: 24px;">
  <h2 style="color: #111; margin: 0 0 16px;">{app_name} — Password Reset Code</h2>
  <p style="color: #333;">Hi <strong>{username}</strong>,</p>
  <p style="color: #333;">
    Use the verification code below to reset your password. It expires in
    {ttl_minutes} minutes and can only be used once.
  </p>
  <p style="margin: 32px 0; text-align: center;">
    <span style="display: inline-block; font-size: 28px; letter-spacing: 8px;
                 font-weight: 700; color: #111; background: #f4f4f5;
                 padding: 12px 24px; border-radius: 8px; font-family: ui-monospace, SFMono-Regular, Consolas, monospace;">
      {code}
    </span>
  </p>
  <hr style="border: none; border-top: 1px solid #eee; margin: 24px 0;">
  <p style="color: #999; font-size: 12px;">
    If you didn't request this, you can safely ignore this email — your
    password will not change.
  </p>
</div>
"""


_ADMIN_NOTICE_HTML_TEMPLATE = """\
<div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 560px; margin: 0 auto; padding: 24px;">
  <h2 style="color: #111; margin: 0 0 16px;">{app_name} — Password Reset Request</h2>
  <p style="color: #333;">
    A user has requested a password reset and needs the verification code
    below to complete it.
  </p>
  <table style="margin: 16px 0; color: #333;">
    <tr><td style="padding: 4px 16px 4px 0; color: #666;">User</td>
        <td><strong>{requesting_username}</strong></td></tr>
    <tr><td style="padding: 4px 16px 4px 0; color: #666;">Email</td>
        <td>{requesting_email}</td></tr>
  </table>
  <p style="margin: 24px 0; text-align: center;">
    <span style="display: inline-block; font-size: 28px; letter-spacing: 8px;
                 font-weight: 700; color: #111; background: #f4f4f5;
                 padding: 12px 24px; border-radius: 8px; font-family: ui-monospace, SFMono-Regular, Consolas, monospace;">
      {code}
    </span>
  </p>
  <p style="color: #333;">
    The code is valid for {ttl_minutes} minutes. Verify the requester's
    identity through another channel before passing it on.
  </p>
  <hr style="border: none; border-top: 1px solid #eee; margin: 24px 0;">
  <p style="color: #999; font-size: 12px;">
    You're receiving this because you're a super-administrator of
    {app_name}. The same notice is available in the admin notifications
    inbox.
  </p>
</div>
"""


async def send_password_reset_code_email(
    *, to: str, code: str, username: str, ttl_minutes: int
) -> None:
    """Email the 6-digit reset code directly to a super-user requesting
    their own password reset. Silently no-ops when SMTP isn't configured.
    """
    mailer = _mailer()
    if mailer is None:
        logger.warning(
            "MAIL_SERVER not configured; skipping password-reset code email to %s. Code: %s",
            to,
            code,
        )
        return

    body = _CODE_HTML_TEMPLATE.format(
        app_name=settings.APP_NAME,
        username=username,
        code=code,
        ttl_minutes=ttl_minutes,
    )
    msg = MessageSchema(
        subject=f"Your {settings.APP_NAME} password reset code",
        recipients=[to],
        body=body,
        subtype=MessageType.html,
    )
    try:
        await mailer.send_message(msg)
    except Exception:
        logger.exception("Failed to send password-reset code email to %s", to)


async def send_password_reset_admin_notice_email(
    *,
    to: str,
    code: str,
    requesting_username: str,
    requesting_email: str,
    ttl_minutes: int,
) -> None:
    """Notify a super-user that a normal user has requested a password
    reset, including the 6-digit code the admin must relay out-of-band.
    Silently no-ops when SMTP isn't configured.
    """
    mailer = _mailer()
    if mailer is None:
        logger.warning(
            "MAIL_SERVER not configured; skipping password-reset admin notice to %s. "
            "Requester: %s <%s>. Code: %s",
            to,
            requesting_username,
            requesting_email,
            code,
        )
        return

    body = _ADMIN_NOTICE_HTML_TEMPLATE.format(
        app_name=settings.APP_NAME,
        requesting_username=requesting_username,
        requesting_email=requesting_email or "(none)",
        code=code,
        ttl_minutes=ttl_minutes,
    )
    msg = MessageSchema(
        subject=f"[{settings.APP_NAME}] Password reset request from {requesting_username}",
        recipients=[to],
        body=body,
        subtype=MessageType.html,
    )
    try:
        await mailer.send_message(msg)
    except Exception:
        logger.exception("Failed to send password-reset admin notice to %s", to)
