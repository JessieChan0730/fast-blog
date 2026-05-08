"""Centralized exception handlers for API responses."""

from __future__ import annotations

import traceback
from typing import Any

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from src.core.config import settings


def _debug_data(
    request: Request,
    exc: Exception,
    *,
    error_detail: str | None = None,
    include_traceback: bool = False,
) -> dict[str, str] | None:
    if not settings.APP_DEBUG:
        return None

    data = {
        "error_type": type(exc).__name__,
        "error_detail": error_detail if error_detail is not None else str(exc),
        "path": str(request.url),
    }
    if include_traceback:
        data["traceback"] = "".join(
            traceback.format_exception(type(exc), exc, exc.__traceback__)
        )
    return data


def _error_response(
    *,
    status_code: int,
    err: Any,
    data: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    content = {"code": status_code, "err": err}
    if data is not None:
        content["data"] = data
    return JSONResponse(status_code=status_code, content=content, headers=headers)


async def http_exception_handler(
    request: Request, exc: HTTPException
) -> JSONResponse:
    return _error_response(
        status_code=exc.status_code,
        err=exc.detail,
        headers=exc.headers,
    )


async def integrity_error_handler(
    request: Request, exc: IntegrityError
) -> JSONResponse:
    error_msg = str(exc.orig) if exc.orig is not None else str(exc)

    if "Duplicate entry" in error_msg:
        err = "Data already exists"
    elif "FOREIGN KEY" in error_msg or "foreign key constraint" in error_msg.lower():
        err = "Related data does not exist"
    else:
        err = "Data constraint conflict; please check your input"

    return _error_response(
        status_code=status.HTTP_400_BAD_REQUEST,
        err=err,
        data=_debug_data(request, exc, error_detail=error_msg),
    )


async def sqlalchemy_error_handler(
    request: Request, exc: SQLAlchemyError
) -> JSONResponse:
    return _error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        err="Database operation failed; please try again later",
        data=_debug_data(request, exc, include_traceback=True),
    )


async def general_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    return _error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        err="Internal server error",
        data=_debug_data(request, exc, include_traceback=True),
    )
