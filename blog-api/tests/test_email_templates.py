from __future__ import annotations

import pytest

from src.core import email
from src.core.i18n import parse_email_locale


class MailerStub:
    def __init__(self) -> None:
        self.messages = []

    async def send_message(self, message) -> None:
        self.messages.append(message)


@pytest.fixture
def mailer_stub(monkeypatch) -> MailerStub:
    stub = MailerStub()
    monkeypatch.setattr(email, "_mailer", lambda: stub)
    email._load_template.cache_clear()
    return stub


async def test_password_reset_code_email_uses_chinese_template(mailer_stub: MailerStub) -> None:
    await email.send_password_reset_code_email(
        to="admin@example.com",
        code="123456",
        username="admin",
        ttl_minutes=5,
        locale="zh-CN",
    )

    message = mailer_stub.messages[0]
    assert message.subject == f"你的 {email.settings.APP_NAME} 密码重置验证码"
    assert "密码重置验证码" in message.body
    assert "Password Reset Code" not in message.body


async def test_password_reset_code_email_uses_english_for_non_chinese_locale(
    mailer_stub: MailerStub,
) -> None:
    await email.send_password_reset_code_email(
        to="admin@example.com",
        code="123456",
        username="admin",
        ttl_minutes=5,
        locale="fr-FR",
    )

    message = mailer_stub.messages[0]
    assert message.subject == f"Your {email.settings.APP_NAME} password reset code"
    assert "Password Reset Code" in message.body
    assert "密码重置验证码" not in message.body


async def test_friend_link_rejection_email_subject_is_localized(
    mailer_stub: MailerStub,
) -> None:
    await email.send_friend_link_rejection_email(
        to="friend@example.com",
        applicant_name="Friend",
        site_url="https://example.com",
        reason="Not relevant",
        locale="en-US",
    )

    message = mailer_stub.messages[0]
    assert (
        message.subject == f"[{email.settings.APP_NAME}] Your friend link application was rejected"
    )
    assert "Friend Link Review Result" in message.body


async def test_comment_reply_email_subject_is_localized(mailer_stub: MailerStub) -> None:
    await email.send_comment_reply_notification_email(
        to="reader@example.com",
        recipient_name="Reader",
        blog_id=1,
        reply_author="Author",
        reply_excerpt="Thanks",
        locale="zh-CN",
    )

    message = mailer_stub.messages[0]
    assert message.subject == f"[{email.settings.APP_NAME}] 你的评论收到了新回复"
    assert "评论回复通知" in message.body


def test_parse_email_locale_only_uses_chinese_for_chinese_preferences() -> None:
    assert parse_email_locale("zh-CN,zh;q=0.9,en;q=0.8") == "zh-CN"
    assert parse_email_locale("en-US,en;q=0.9,zh;q=0.8") == "en-US"
    assert parse_email_locale("fr-FR,fr;q=0.9") == "en-US"
    assert parse_email_locale(None) == "en-US"
