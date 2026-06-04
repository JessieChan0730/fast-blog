"""HTTP routes for scheduled task management."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status
from redis.asyncio import Redis

from src.apps.operation_log import services as log_services
from src.apps.scheduled_task import services
from src.apps.scheduled_task.schemas import (
    PaginatedScheduledTaskRuns,
    PaginatedScheduledTasks,
    ScheduledTaskCreate,
    ScheduledTaskDetail,
    ScheduledTaskRunRead,
    ScheduledTaskSummary,
    ScheduledTaskUpdate,
)
from src.apps.user.models import User
from src.core.constants import Permissions, ScheduledTaskStatus, ScheduledTaskTriggerType
from src.core.deps import DBSession, require_permission
from src.core.redis import get_redis
from src.core.schemas import ApiResponse, success

router = APIRouter()

RedisClient = Annotated[Redis, Depends(get_redis)]
TaskReader = Annotated[User, Depends(require_permission(Permissions.SCHEDULED_TASK_READ))]
TaskCreator = Annotated[User, Depends(require_permission(Permissions.SCHEDULED_TASK_CREATE))]
TaskUpdater = Annotated[User, Depends(require_permission(Permissions.SCHEDULED_TASK_UPDATE))]
TaskDeleter = Annotated[User, Depends(require_permission(Permissions.SCHEDULED_TASK_DELETE))]
TaskExecutor = Annotated[User, Depends(require_permission(Permissions.SCHEDULED_TASK_EXECUTE))]


@router.get("", response_model=ApiResponse[PaginatedScheduledTasks])
async def list_scheduled_tasks_endpoint(
    db: DBSession,
    _: TaskReader,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status_filter: str | None = Query(None, alias="status"),
    keyword: str | None = Query(None),
) -> ApiResponse[PaginatedScheduledTasks]:
    items, total = await services.list_tasks(
        db,
        page=page,
        size=size,
        status_filter=status_filter,
        keyword=keyword,
    )
    return success(
        PaginatedScheduledTasks(
            total=total,
            page=page,
            size=size,
            items=[ScheduledTaskSummary.model_validate(item) for item in items],
        )
    )


@router.post("", response_model=ApiResponse[ScheduledTaskDetail])
async def create_scheduled_task_endpoint(
    payload: ScheduledTaskCreate,
    request: Request,
    db: DBSession,
    current_user: TaskCreator,
) -> ApiResponse[ScheduledTaskDetail]:
    task = await services.create_task(db, payload, user_id=current_user.id)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="scheduled_task",
        action="create",
        target_type="scheduled_task",
        target_id=task.id,
        detail={"name": task.name, "status": task.status},
        ip=log_services.get_client_ip(request),
    )
    return success(ScheduledTaskDetail.model_validate(task))


@router.get("/{task_id}", response_model=ApiResponse[ScheduledTaskDetail])
async def get_scheduled_task_endpoint(
    task_id: int,
    db: DBSession,
    _: TaskReader,
) -> ApiResponse[ScheduledTaskDetail]:
    task = await services.require_task(db, task_id)
    return success(ScheduledTaskDetail.model_validate(task))


@router.patch("/{task_id}", response_model=ApiResponse[ScheduledTaskDetail])
async def update_scheduled_task_endpoint(
    task_id: int,
    payload: ScheduledTaskUpdate,
    request: Request,
    db: DBSession,
    current_user: TaskUpdater,
) -> ApiResponse[ScheduledTaskDetail]:
    task = await services.require_task(db, task_id)
    task = await services.update_task(db, task, payload, user_id=current_user.id)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="scheduled_task",
        action="update",
        target_type="scheduled_task",
        target_id=task.id,
        detail={"fields": list(payload.model_dump(exclude_unset=True).keys())},
        ip=log_services.get_client_ip(request),
    )
    return success(ScheduledTaskDetail.model_validate(task))


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scheduled_task_endpoint(
    task_id: int,
    request: Request,
    db: DBSession,
    current_user: TaskDeleter,
) -> None:
    task = await services.require_task(db, task_id)
    task_name = task.name
    await services.delete_task(db, task)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="scheduled_task",
        action="delete",
        target_type="scheduled_task",
        target_id=task_id,
        detail={"name": task_name},
        ip=log_services.get_client_ip(request),
    )


@router.post("/{task_id}/enable", response_model=ApiResponse[ScheduledTaskDetail])
async def enable_scheduled_task_endpoint(
    task_id: int,
    request: Request,
    db: DBSession,
    current_user: TaskUpdater,
) -> ApiResponse[ScheduledTaskDetail]:
    task = await services.require_task(db, task_id)
    task = await services.set_task_status(
        db,
        task,
        status_value=ScheduledTaskStatus.ENABLED,
        user_id=current_user.id,
    )
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="scheduled_task",
        action="enable",
        target_type="scheduled_task",
        target_id=task.id,
        ip=log_services.get_client_ip(request),
    )
    return success(ScheduledTaskDetail.model_validate(task))


@router.post("/{task_id}/disable", response_model=ApiResponse[ScheduledTaskDetail])
async def disable_scheduled_task_endpoint(
    task_id: int,
    request: Request,
    db: DBSession,
    current_user: TaskUpdater,
) -> ApiResponse[ScheduledTaskDetail]:
    task = await services.require_task(db, task_id)
    task = await services.set_task_status(
        db,
        task,
        status_value=ScheduledTaskStatus.DISABLED,
        user_id=current_user.id,
    )
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="scheduled_task",
        action="disable",
        target_type="scheduled_task",
        target_id=task.id,
        ip=log_services.get_client_ip(request),
    )
    return success(ScheduledTaskDetail.model_validate(task))


@router.post("/{task_id}/run", response_model=ApiResponse[ScheduledTaskRunRead])
async def run_scheduled_task_endpoint(
    task_id: int,
    request: Request,
    db: DBSession,
    redis: RedisClient,
    current_user: TaskExecutor,
) -> ApiResponse[ScheduledTaskRunRead]:
    task = await services.require_task(db, task_id)
    current_user_id = current_user.id
    run = await services.execute_task(
        db,
        task,
        trigger_type=ScheduledTaskTriggerType.MANUAL,
        redis=redis,
        locked_by=f"user:{current_user_id}",
    )
    await log_services.audit_operation(
        db,
        user_id=current_user_id,
        module="scheduled_task",
        action="run",
        target_type="scheduled_task",
        target_id=task_id,
        detail={"run_id": run.id, "status": run.status},
        ip=log_services.get_client_ip(request),
    )
    return success(ScheduledTaskRunRead.model_validate(run))


@router.get("/{task_id}/runs", response_model=ApiResponse[PaginatedScheduledTaskRuns])
async def list_scheduled_task_runs_endpoint(
    task_id: int,
    db: DBSession,
    _: TaskReader,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status_filter: str | None = Query(None, alias="status"),
) -> ApiResponse[PaginatedScheduledTaskRuns]:
    await services.require_task(db, task_id)
    items, total = await services.list_task_runs(
        db,
        task_id=task_id,
        page=page,
        size=size,
        status_filter=status_filter,
    )
    return success(
        PaginatedScheduledTaskRuns(
            total=total,
            page=page,
            size=size,
            items=[ScheduledTaskRunRead.model_validate(item) for item in items],
        )
    )
