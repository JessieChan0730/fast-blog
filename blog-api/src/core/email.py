"""SMTP / outbound email.

Wraps `fastapi-mail` with a lazy singleton and a small set of helpers:

- `send_password_reset_code_email` — emails the 6-digit code directly to
  the requesting super-user.
- `send_password_reset_admin_notice_email` — notifies every super-user
  when a normal user requests a reset, including the code they need to
  relay back to the requester.
- `send_friend_link_rejection_email` — notifies a friend-link applicant
  that their submission was rejected, including the reason the admin
  entered during review.
- `send_comment_reply_notification_email` — notifies a commenter that
  someone replied to their comment, when they originally subscribed
  to replies on that comment.

If `MAIL_SERVER` or `MAIL_FROM` is blank the mailer is intentionally
not constructed and all helpers become no-ops — endpoints still return
their normal status so caller behavior doesn't leak SMTP configuration.
The relevant payload is logged at WARNING level in that case so a
developer running without SMTP can still complete the flow by reading
it from the log.
"""

from __future__ import annotations

import html
import logging
from functools import lru_cache
from pathlib import Path

from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType

from src.core.config import settings
from src.core.i18n import get_email_locale, parse_email_locale

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_EMAIL_TEMPLATE_DIR = _PROJECT_ROOT / "template" / "email"
_EMAIL_LOCALES = ("zh-CN", "en-US")

_SUBJECTS = {
    "password_reset_code": {
        "zh-CN": "你的 {app_name} 密码重置验证码",
        "en-US": "Your {app_name} password reset code",
    },
    "password_reset_admin_notice": {
        "zh-CN": "[{app_name}] 来自 {requesting_username} 的密码重置申请",
        "en-US": "[{app_name}] Password reset request from {requesting_username}",
    },
    "friend_link_rejection": {
        "zh-CN": "[{app_name}] 你的友情链接申请未通过",
        "en-US": "[{app_name}] Your friend link application was rejected",
    },
    "comment_reply_notification": {
        "zh-CN": "[{app_name}] 你的评论收到了新回复",
        "en-US": "[{app_name}] Your comment received a new reply",
    },
}


def _is_configured() -> bool:
    return bool(settings.MAIL_SERVER and settings.MAIL_FROM)


@lru_cache
def _load_template(locale: str, filename: str) -> str:
    return (_EMAIL_TEMPLATE_DIR / locale / filename).read_text(encoding="utf-8")


def _email_locale(locale: str | None = None) -> str:
    target = parse_email_locale(locale) if locale is not None else get_email_locale()
    return target if target in _EMAIL_LOCALES else "en-US"


def _subject(template_name: str, locale: str | None = None, **context: object) -> str:
    return _SUBJECTS[template_name][_email_locale(locale)].format(**context)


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


async def send_password_reset_code_email(
    *, to: str, code: str, username: str, ttl_minutes: int, locale: str | None = None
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

    email_locale = _email_locale(locale)
    body = _load_template(email_locale, "password_reset_code.html").format(
        app_name=settings.APP_NAME,
        username=username,
        code=code,
        ttl_minutes=ttl_minutes,
    )
    msg = MessageSchema(
        subject=_subject("password_reset_code", email_locale, app_name=settings.APP_NAME),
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
    locale: str | None = None,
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

    email_locale = _email_locale(locale)
    body = _load_template(email_locale, "password_reset_admin_notice.html").format(
        app_name=settings.APP_NAME,
        requesting_username=requesting_username,
        requesting_email=requesting_email or "(none)",
        code=code,
        ttl_minutes=ttl_minutes,
    )
    msg = MessageSchema(
        subject=_subject(
            "password_reset_admin_notice",
            email_locale,
            app_name=settings.APP_NAME,
            requesting_username=requesting_username,
        ),
        recipients=[to],
        body=body,
        subtype=MessageType.html,
    )
    try:
        await mailer.send_message(msg)
    except Exception:
        logger.exception("Failed to send password-reset admin notice to %s", to)


async def send_friend_link_rejection_email(
    *, to: str, applicant_name: str, site_url: str, reason: str, locale: str | None = None
) -> None:
    """Notify a friend-link applicant that their submission was rejected,
    including the reason the reviewing admin entered. Silently no-ops
    when SMTP isn't configured.
    """
    mailer = _mailer()
    if mailer is None:
        logger.warning(
            "MAIL_SERVER not configured; skipping friend-link rejection email to %s. "
            "Applicant: %s <%s>. Reason: %s",
            to,
            applicant_name,
            site_url,
            reason,
        )
        return

    email_locale = _email_locale(locale)
    body = _load_template(email_locale, "friend_link_rejection.html").format(
        app_name=html.escape(settings.APP_NAME),
        applicant_name=html.escape(applicant_name),
        site_url_attr=html.escape(site_url, quote=True),
        site_url_text=html.escape(site_url),
        reason=html.escape(reason),
    )
    msg = MessageSchema(
        subject=_subject("friend_link_rejection", email_locale, app_name=settings.APP_NAME),
        recipients=[to],
        body=body,
        subtype=MessageType.html,
    )
    try:
        await mailer.send_message(msg)
    except Exception:
        logger.exception("Failed to send friend-link rejection email to %s", to)


async def send_comment_reply_notification_email(
    *,
    to: str,
    recipient_name: str,
    blog_id: int,
    reply_author: str,
    reply_excerpt: str,
    locale: str | None = None,
) -> None:
    """Notify a commenter that someone replied to their comment.

    Triggered for any reply (visitor or admin) when the parent commenter
    set `subscribe_reply=True`. Silently no-ops when SMTP isn't configured.
    """
    mailer = _mailer()
    if mailer is None:
        logger.warning(
            "MAIL_SERVER not configured; skipping comment-reply notification to %s. "
            "Recipient: %s. Blog: %s. Reply author: %s.",
            to,
            recipient_name,
            blog_id,
            reply_author,
        )
        return

    email_locale = _email_locale(locale)
    body = _load_template(email_locale, "comment_reply_notification.html").format(
        app_name=html.escape(settings.APP_NAME),
        recipient_name=html.escape(recipient_name),
        blog_id=blog_id,
        reply_author=html.escape(reply_author),
        reply_excerpt=html.escape(reply_excerpt),
    )
    msg = MessageSchema(
        subject=_subject("comment_reply_notification", email_locale, app_name=settings.APP_NAME),
        recipients=[to],
        body=body,
        subtype=MessageType.html,
    )
    try:
        await mailer.send_message(msg)
    except Exception:
        logger.exception("Failed to send comment-reply notification email to %s", to)
