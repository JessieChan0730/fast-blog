"""Tests for shared API response schemas."""

from __future__ import annotations

from src.core.schemas import ApiStatus, fail, success


def test_success_uses_enum_defaults() -> None:
    response = success({"id": 1})

    assert response.code == ApiStatus.SUCCESS.code
    assert response.message == ApiStatus.SUCCESS.message
    assert response.data == {"id": 1}


def test_fail_uses_error_enum_defaults() -> None:
    response = fail()

    assert response.code == ApiStatus.ERROR.code
    assert response.message == ApiStatus.ERROR.message
    assert response.data is None


def test_fail_allows_custom_message() -> None:
    response = fail(message="database unavailable")

    assert response.code == ApiStatus.ERROR.code
    assert response.message == "database unavailable"
