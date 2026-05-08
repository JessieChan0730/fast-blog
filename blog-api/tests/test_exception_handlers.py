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


def _request(path: str = "/api/v1/test") -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": path,
            "root_path": "",
            "scheme": "http",
            "server": ("testserver", 80),
            "client": ("testclient", 50000),
            "headers": [(b"host", b"testserver")],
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


async def test_http_exception_handler_returns_err_and_preserves_headers() -> None:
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
        "err": "Could not validate credentials",
    }


@pytest.mark.parametrize(
    ("error_msg", "expected_err"),
    [
        ("Duplicate entry 'admin' for key 'user.username'", "Data already exists"),
        ("FOREIGN KEY constraint failed", "Related data does not exist"),
        (
            "CHECK constraint failed",
            "Data constraint conflict; please check your input",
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


async def test_sqlalchemy_error_handler_hides_debug_data_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "APP_DEBUG", False)

    response = await sqlalchemy_error_handler(
        _request(), SQLAlchemyError("database unavailable")
    )

    assert response.status_code == 500
    assert _body(response) == {
        "code": 500,
        "err": "Database operation failed; please try again later",
    }


async def test_general_exception_handler_includes_debug_data_when_enabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "APP_DEBUG", True)

    response = await general_exception_handler(_request(), RuntimeError("boom"))
    body = _body(response)

    assert response.status_code == 500
    assert body["code"] == 500
    assert body["err"] == "Internal server error"
    assert body["data"]["error_type"] == "RuntimeError"
    assert body["data"]["error_detail"] == "boom"
    assert "RuntimeError: boom" in body["data"]["traceback"]
