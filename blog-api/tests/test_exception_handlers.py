"""Tests for centralized exception handlers."""

from __future__ import annotations

import json

import pytest
from fastapi import FastAPI, HTTPException
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.requests import Request

from src.core.config import settings
from src.core.exception_handlers import register_exception_handlers
from src.core.exceptions import (
    general_exception_handler,
    http_exception_handler,
    integrity_error_handler,
    sqlalchemy_error_handler,
)


def _request(path: str = "/api/v1/test", *, accept_language: str | None = None) -> Request:
    headers = [(b"host", b"testserver")]
    if accept_language is not None:
        headers.append((b"accept-language", accept_language.encode("latin-1")))

    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": path,
            "root_path": "",
            "scheme": "http",
            "server": ("testserver", 80),
            "client": ("testclient", 50000),
            "headers": headers,
            "query_string": b"",
        }
    )


def _body(response) -> dict:
    return json.loads(response.body)


def test_register_exception_handlers_adds_all_core_handlers() -> None:
    app = FastAPI()

    register_exception_handlers(app)

    assert app.exception_handlers[HTTPException] is http_exception_handler
    assert app.exception_handlers[IntegrityError] is integrity_error_handler
    assert app.exception_handlers[SQLAlchemyError] is sqlalchemy_error_handler
    assert app.exception_handlers[Exception] is general_exception_handler


async def test_http_exception_handler_returns_default_chinese_err_and_preserves_headers() -> None:
    response = await http_exception_handler(
        _request(),
        HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ),
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert _body(response) == {
        "code": 401,
        "err": "无法验证凭据",
    }


async def test_http_exception_handler_uses_accept_language_header() -> None:
    response = await http_exception_handler(
        _request(accept_language="en-US,en;q=0.9"),
        HTTPException(status_code=404, detail="Blog not found"),
    )

    assert response.status_code == 404
    assert _body(response) == {
        "code": 404,
        "err": "Blog not found",
    }


@pytest.mark.parametrize(
    ("error_msg", "expected_err"),
    [
        ("Duplicate entry 'admin' for key 'user.username'", "数据已存在"),
        ("FOREIGN KEY constraint failed", "关联数据不存在"),
        (
            "CHECK constraint failed",
            "数据约束冲突，请检查输入",
        ),
    ],
)
async def test_integrity_error_handler_maps_constraint_errors(
    monkeypatch: pytest.MonkeyPatch, error_msg: str, expected_err: str
) -> None:
    monkeypatch.setattr(settings, "APP_DEBUG", True)
    exc = IntegrityError(statement=None, params=None, orig=Exception(error_msg))

    response = await integrity_error_handler(_request("/api/v1/users"), exc)
    body = _body(response)

    assert response.status_code == 400
    assert body["code"] == 400
    assert body["err"] == expected_err
    assert body["data"]["error_type"] == "IntegrityError"
    assert error_msg in body["data"]["error_detail"]
    assert body["data"]["path"] == "http://testserver/api/v1/users"


async def test_integrity_error_handler_supports_english() -> None:
    exc = IntegrityError(
        statement=None, params=None, orig=Exception("FOREIGN KEY constraint failed")
    )

    response = await integrity_error_handler(
        _request("/api/v1/users", accept_language="fr-FR, en;q=0.8"),
        exc,
    )
    body = _body(response)

    assert response.status_code == 400
    assert body["code"] == 400
    assert body["err"] == "Related data does not exist"


async def test_sqlalchemy_error_handler_hides_debug_data_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "APP_DEBUG", False)

    response = await sqlalchemy_error_handler(_request(), SQLAlchemyError("database unavailable"))

    assert response.status_code == 500
    assert _body(response) == {
        "code": 500,
        "err": "数据库操作失败，请稍后重试",
    }


async def test_general_exception_handler_includes_debug_data_when_enabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "APP_DEBUG", True)

    response = await general_exception_handler(_request(), RuntimeError("boom"))
    body = _body(response)

    assert response.status_code == 500
    assert body["code"] == 500
    assert body["err"] == "服务器内部错误"
    assert body["data"]["error_type"] == "RuntimeError"
    assert body["data"]["error_detail"] == "boom"
    assert "RuntimeError: boom" in body["data"]["traceback"]
