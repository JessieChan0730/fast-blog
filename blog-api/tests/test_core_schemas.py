"""Tests for shared API response schemas."""

from __future__ import annotations

import pytest

from src.core.i18n import reset_locale, set_locale
from src.core.schemas import ApiStatus, fail, success


@pytest.fixture
def english_locale():
    token = set_locale("en-US")
    try:
        yield
    finally:
        reset_locale(token)


def test_success_uses_enum_defaults() -> None:
    response = success({"id": 1})

    assert response.code == ApiStatus.SUCCESS.code
    assert response.msg == "请求成功"
    assert response.data == {"id": 1}


def test_success_uses_current_locale(english_locale) -> None:
    response = success({"id": 1})

    assert response.code == ApiStatus.SUCCESS.code
    assert response.msg == "Request successful"
    assert response.data == {"id": 1}


def test_fail_uses_error_enum_defaults() -> None:
    response = fail()

    assert response.code == ApiStatus.ERROR.code
    assert response.msg == "错误"
    assert response.data is None


def test_fail_allows_custom_msg(english_locale) -> None:
    response = fail(msg="database unavailable")

    assert response.code == ApiStatus.ERROR.code
    assert response.msg == "database unavailable"


def test_fail_keeps_message_argument_for_compatibility(english_locale) -> None:
    response = fail(message="Internal server error")

    assert response.code == ApiStatus.ERROR.code
    assert response.msg == "Internal server error"
