"""HTTP routes for admin logs."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from src.apps.operation_log import services
from src.apps.operation_log.models import ExceptionLog, LoginLog, OperationLog, VisitorLog
from src.apps.operation_log.schemas import (
    ExceptionLogRead,
    LoginLogRead,
    OperationLogRead,
    PaginatedExceptionLogs,
    PaginatedLoginLogs,
    PaginatedOperationLogs,
    PaginatedVisitorLogs,
    VisitorLogCreate,
    VisitorLogRead,
)
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()
visitor_router = APIRouter()

OperationLogReader = Annotated[User, Depends(require_permission(Permissions.OPERATION_LOG_READ))]
OperationLogDeleter = Annotated[User, Depends(require_permission(Permissions.OPERATION_LOG_DELETE))]
ExceptionLogReader = Annotated[User, Depends(require_permission(Permissions.EXCEPTION_LOG_READ))]
ExceptionLogDeleter = Annotated[User, Depends(require_permission(Permissions.EXCEPTION_LOG_DELETE))]
VisitorLogReader = Annotated[User, Depends(require_permission(Permissions.VISITOR_LOG_READ))]
VisitorLogDeleter = Annotated[User, Depends(require_permission(Permissions.VISITOR_LOG_DELETE))]
LoginLogReader = Annotated[User, Depends(require_permission(Permissions.LOGIN_LOG_READ))]
LoginLogDeleter = Annotated[User, Depends(require_permission(Permissions.LOGIN_LOG_DELETE))]


@router.get("/operations", response_model=ApiResponse[PaginatedOperationLogs])
async def list_operation_logs_endpoint(
    db: DBSession,
    _: OperationLogReader,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    module: str | None = Query(None),
    action: str | None = Query(None),
    user_id: int | None = Query(None),
    target_type: str | None = Query(None),
) -> ApiResponse[PaginatedOperationLogs]:
    items, total = await services.list_operation_logs(
        db,
        page=page,
        size=size,
        module=module,
        action=action,
        user_id=user_id,
        target_type=target_type,
    )
    return success(
        PaginatedOperationLogs(
            total=total,
            page=page,
            size=size,
            items=[OperationLogRead.model_validate(item) for item in items],
        )
    )


@router.delete("/operations/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_operation_log_endpoint(
    log_id: int,
    db: DBSession,
    _: OperationLogDeleter,
) -> None:
    if not await services.delete_log(db, OperationLog, log_id):
        raise HTTPException(status_code=404, detail="Operation log not found")


@router.get("/exceptions", response_model=ApiResponse[PaginatedExceptionLogs])
async def list_exception_logs_endpoint(
    db: DBSession,
    _: ExceptionLogReader,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    path: str | None = Query(None),
    exception_type: str | None = Query(None),
) -> ApiResponse[PaginatedExceptionLogs]:
    items, total = await services.list_exception_logs(
        db,
        page=page,
        size=size,
        path=path,
        exception_type=exception_type,
    )
    return success(
        PaginatedExceptionLogs(
            total=total,
            page=page,
            size=size,
            items=[ExceptionLogRead.model_validate(item) for item in items],
        )
    )


@router.delete("/exceptions/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_exception_log_endpoint(
    log_id: int,
    db: DBSession,
    _: ExceptionLogDeleter,
) -> None:
    if not await services.delete_log(db, ExceptionLog, log_id):
        raise HTTPException(status_code=404, detail="Exception log not found")


@router.get("/visitors", response_model=ApiResponse[PaginatedVisitorLogs])
async def list_visitor_logs_endpoint(
    db: DBSession,
    _: VisitorLogReader,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    ip: str | None = Query(None),
    path: str | None = Query(None),
) -> ApiResponse[PaginatedVisitorLogs]:
    items, total = await services.list_visitor_logs(
        db,
        page=page,
        size=size,
        ip=ip,
        path=path,
    )
    return success(
        PaginatedVisitorLogs(
            total=total,
            page=page,
            size=size,
            items=[VisitorLogRead.model_validate(item) for item in items],
        )
    )


@router.delete("/visitors/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_visitor_log_endpoint(
    log_id: int,
    db: DBSession,
    _: VisitorLogDeleter,
) -> None:
    if not await services.delete_log(db, VisitorLog, log_id):
        raise HTTPException(status_code=404, detail="Visitor log not found")


@router.get("/logins", response_model=ApiResponse[PaginatedLoginLogs])
async def list_login_logs_endpoint(
    db: DBSession,
    _: LoginLogReader,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    username: str | None = Query(None),
    success_filter: bool | None = Query(None, alias="success"),
) -> ApiResponse[PaginatedLoginLogs]:
    items, total = await services.list_login_logs(
        db,
        page=page,
        size=size,
        username=username,
        success=success_filter,
    )
    return success(
        PaginatedLoginLogs(
            total=total,
            page=page,
            size=size,
            items=[LoginLogRead.model_validate(item) for item in items],
        )
    )


@router.delete("/logins/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_login_log_endpoint(
    log_id: int,
    db: DBSession,
    _: LoginLogDeleter,
) -> None:
    if not await services.delete_log(db, LoginLog, log_id):
        raise HTTPException(status_code=404, detail="Login log not found")


@visitor_router.post("/track", response_model=ApiResponse[VisitorLogRead])
async def track_visitor_endpoint(
    payload: VisitorLogCreate,
    request: Request,
    db: DBSession,
) -> ApiResponse[VisitorLogRead]:
    log = await services.record_visitor(db, request, path=payload.path, title=payload.title)
    return success(VisitorLogRead.model_validate(log))
