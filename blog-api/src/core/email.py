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


_FRIEND_LINK_REJECTION_HTML_TEMPLATE = """\
<div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 560px; margin: 0 auto; padding: 24px;">
  <h2 style="color: #111; margin: 0 0 16px;">{app_name} 友情链接申请审核结果</h2>
  <p style="color: #333;">你好 <strong>{applicant_name}</strong>，</p>
  <p style="color: #333;">
    感谢你向 <strong>{app_name}</strong> 提交友情链接申请。很遗憾，
    本次申请未能通过审核。
  </p>
  <table style="margin: 16px 0; color: #333;">
    <tr><td style="padding: 4px 16px 4px 0; color: #666; vertical-align: top;">站点</td>
        <td><a href="{site_url_attr}" style="color: #2563eb; word-break: break-all;">{site_url_text}</a></td></tr>
    <tr><td style="padding: 4px 16px 4px 0; color: #666; vertical-align: top;">拒绝原因</td>
        <td style="white-space: pre-wrap;">{reason}</td></tr>
  </table>
  <p style="color: #333;">
    如果你认为以上原因可以改进，欢迎调整后再次提交申请。
  </p>
  <hr style="border: none; border-top: 1px solid #eee; margin: 24px 0;">
  <p style="color: #999; font-size: 12px;">
    此邮件由 {app_name} 自动发送，请勿直接回复。
  </p>
</div>
"""


async def send_friend_link_rejection_email(
    *, to: str, applicant_name: str, site_url: str, reason: str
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

    body = _FRIEND_LINK_REJECTION_HTML_TEMPLATE.format(
        app_name=html.escape(settings.APP_NAME),
        applicant_name=html.escape(applicant_name),
        site_url_attr=html.escape(site_url, quote=True),
        site_url_text=html.escape(site_url),
        reason=html.escape(reason),
    )
    msg = MessageSchema(
        subject=f"[{settings.APP_NAME}] 你的友情链接申请未通过",
        recipients=[to],
        body=body,
        subtype=MessageType.html,
    )
    try:
        await mailer.send_message(msg)
    except Exception:
        logger.exception("Failed to send friend-link rejection email to %s", to)


_COMMENT_REPLY_HTML_TEMPLATE = """\
<div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 560px; margin: 0 auto; padding: 24px;">
  <h2 style="color: #111; margin: 0 0 16px;">{app_name} 评论回复通知</h2>
  <p style="color: #333;">你好 <strong>{recipient_name}</strong>，</p>
  <p style="color: #333;">
    你在 <strong>{app_name}</strong> 上订阅的评论收到了新的回复。
  </p>
  <table style="margin: 16px 0; color: #333;">
    <tr><td style="padding: 4px 16px 4px 0; color: #666; vertical-align: top;">文章</td>
        <td>#{blog_id}</td></tr>
    <tr><td style="padding: 4px 16px 4px 0; color: #666; vertical-align: top;">回复者</td>
        <td><strong>{reply_author}</strong></td></tr>
    <tr><td style="padding: 4px 16px 4px 0; color: #666; vertical-align: top;">回复内容</td>
        <td style="white-space: pre-wrap;">{reply_excerpt}</td></tr>
  </table>
  <p style="color: #333;">
    欢迎前往文章页查看完整回复并继续参与讨论。
  </p>
  <hr style="border: none; border-top: 1px solid #eee; margin: 24px 0;">
  <p style="color: #999; font-size: 12px;">
    你收到此邮件是因为发表评论时勾选了「订阅回复」。此邮件由 {app_name}
    自动发送，请勿直接回复。
  </p>
</div>
"""


async def send_comment_reply_notification_email(
    *,
    to: str,
    recipient_name: str,
    blog_id: int,
    reply_author: str,
    reply_excerpt: str,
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

    body = _COMMENT_REPLY_HTML_TEMPLATE.format(
        app_name=html.escape(settings.APP_NAME),
        recipient_name=html.escape(recipient_name),
        blog_id=blog_id,
        reply_author=html.escape(reply_author),
        reply_excerpt=html.escape(reply_excerpt),
    )
    msg = MessageSchema(
        subject=f"[{settings.APP_NAME}] 你的评论收到了新回复",
        recipients=[to],
        body=body,
        subtype=MessageType.html,
    )
    try:
        await mailer.send_message(msg)
    except Exception:
        logger.exception("Failed to send comment-reply notification email to %s", to)
