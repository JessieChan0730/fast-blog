"""Service helpers for admin log storage and retrieval."""

from __future__ import annotations

import traceback as traceback_module
from typing import Any, TypeVar

from fastapi import Request
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.operation_log.models import ExceptionLog, LoginLog, OperationLog, VisitorLog

LogModel = TypeVar("LogModel", OperationLog, ExceptionLog, VisitorLog, LoginLog)


def get_client_ip(request: Request) -> str | None:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",", 1)[0].strip() or None
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip
    return request.client.host if request.client else None


def _sanitize_detail(value: Any) -> Any:
    if isinstance(value, dict):
        sensitive = {"password", "password_hash", "token", "access_token", "refresh_token"}
        return {
            str(key): _sanitize_detail(item)
            for key, item in value.items()
            if str(key).lower() not in sensitive
        }
    if isinstance(value, list):
        return [_sanitize_detail(item) for item in value]
    if isinstance(value, tuple | set):
        return [_sanitize_detail(item) for item in value]
    if isinstance(value, str | int | float | bool) or value is None:
        return value
    return str(value)


async def audit_operation(
    db: AsyncSession,
    *,
    user_id: int | None,
    module: str,
    action: str,
    target_type: str,
    target_id: int | str | None = None,
    detail: dict[str, Any] | None = None,
    ip: str | None = None,
    commit: bool = True,
) -> OperationLog:
    log = OperationLog(
        user_id=user_id,
        module=module,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id is not None else None,
        detail=_sanitize_detail(detail) if detail is not None else None,
        ip=ip,
    )
    db.add(log)
    if commit:
        await db.commit()
        await db.refresh(log)
    return log


async def record_exception(
    db: AsyncSession,
    request: Request,
    exc: Exception,
    *,
    status_code: int,
) -> None:
    log = ExceptionLog(
        method=request.method,
        path=request.url.path,
        query_string=request.url.query or None,
        status_code=status_code,
        exception_type=type(exc).__name__,
        message=str(exc)[:4000] if str(exc) else None,
        traceback="".join(traceback_module.format_exception(type(exc), exc, exc.__traceback__))[
            :16000
        ],
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.add(log)
    await db.commit()


async def record_login(
    db: AsyncSession,
    request: Request,
    *,
    username: str,
    user_id: int | None,
    success: bool,
    reason: str | None = None,
) -> None:
    db.add(
        LoginLog(
            user_id=user_id,
            username=username,
            success=success,
            reason=reason,
            ip=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    )
    await db.commit()


def parse_user_agent(user_agent: str | None) -> tuple[str | None, str | None]:
    if not user_agent:
        return None, None

    ua = user_agent.lower()
    if "edg/" in ua:
        browser = "Edge"
    elif "chrome/" in ua and "chromium" not in ua:
        browser = "Chrome"
    elif "firefox/" in ua:
        browser = "Firefox"
    elif "safari/" in ua and "chrome/" not in ua:
        browser = "Safari"
    elif "opera/" in ua or "opr/" in ua:
        browser = "Opera"
    else:
        browser = "Unknown"

    if "windows" in ua:
        os = "Windows"
    elif "mac os" in ua or "macintosh" in ua:
        os = "macOS"
    elif "android" in ua:
        os = "Android"
    elif "iphone" in ua or "ipad" in ua or "ios" in ua:
        os = "iOS"
    elif "linux" in ua:
        os = "Linux"
    else:
        os = "Unknown"

    return browser, os


async def record_visitor(
    db: AsyncSession,
    request: Request,
    *,
    path: str,
    title: str | None = None,
) -> VisitorLog:
    user_agent = request.headers.get("user-agent")
    browser, os = parse_user_agent(user_agent)
    log = VisitorLog(
        ip=get_client_ip(request),
        method=request.method,
        path=path,
        title=title,
        referer=request.headers.get("referer"),
        user_agent=user_agent,
        browser=browser,
        os=os,
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return log


async def _paginate[T: LogModel](
    db: AsyncSession,
    stmt: Select[tuple[T]],
    model: type[T],
    *,
    page: int,
    size: int,
) -> tuple[list[T], int]:
    page = max(page, 1)
    size = max(min(size, 100), 1)
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = (await db.execute(count_stmt)).scalar_one()
    items = list(
        (await db.execute(stmt.order_by(model.id.desc()).offset((page - 1) * size).limit(size)))
        .scalars()
        .all()
    )
    return items, total


async def list_operation_logs(
    db: AsyncSession,
    *,
    page: int,
    size: int,
    module: str | None = None,
    action: str | None = None,
    user_id: int | None = None,
    target_type: str | None = None,
) -> tuple[list[OperationLog], int]:
    stmt = select(OperationLog)
    if module:
        stmt = stmt.where(OperationLog.module == module)
    if action:
        stmt = stmt.where(OperationLog.action == action)
    if user_id is not None:
        stmt = stmt.where(OperationLog.user_id == user_id)
    if target_type:
        stmt = stmt.where(OperationLog.target_type == target_type)
    return await _paginate(db, stmt, OperationLog, page=page, size=size)


async def list_exception_logs(
    db: AsyncSession,
    *,
    page: int,
    size: int,
    path: str | None = None,
    exception_type: str | None = None,
) -> tuple[list[ExceptionLog], int]:
    stmt = select(ExceptionLog)
    if path:
        stmt = stmt.where(ExceptionLog.path.like(f"%{path}%"))
    if exception_type:
        stmt = stmt.where(ExceptionLog.exception_type == exception_type)
    return await _paginate(db, stmt, ExceptionLog, page=page, size=size)


async def list_visitor_logs(
    db: AsyncSession,
    *,
    page: int,
    size: int,
    ip: str | None = None,
    path: str | None = None,
) -> tuple[list[VisitorLog], int]:
    stmt = select(VisitorLog)
    if ip:
        stmt = stmt.where(VisitorLog.ip == ip)
    if path:
        stmt = stmt.where(VisitorLog.path.like(f"%{path}%"))
    return await _paginate(db, stmt, VisitorLog, page=page, size=size)


async def list_login_logs(
    db: AsyncSession,
    *,
    page: int,
    size: int,
    username: str | None = None,
    success: bool | None = None,
) -> tuple[list[LoginLog], int]:
    stmt = select(LoginLog)
    if username:
        stmt = stmt.where(LoginLog.username.like(f"%{username}%"))
    if success is not None:
        stmt = stmt.where(LoginLog.success.is_(success))
    return await _paginate(db, stmt, LoginLog, page=page, size=size)


async def delete_log[T: LogModel](db: AsyncSession, model: type[T], log_id: int) -> bool:
    log = await db.get(model, log_id)
    if log is None:
        return False
    await db.delete(log)
    await db.commit()
    return True
