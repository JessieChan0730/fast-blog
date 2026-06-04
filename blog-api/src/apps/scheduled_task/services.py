"""Business logic for scheduled tasks."""

from __future__ import annotations

import socket
import uuid
from datetime import timedelta
from typing import Any

from fastapi import HTTPException, status
from redis.asyncio import Redis
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.scheduled_task.cron import compute_next_run_at, utc_now, validate_cron_expr
from src.apps.scheduled_task.models import ScheduledTask, ScheduledTaskRun
from src.apps.scheduled_task.runner import (
    ScriptValidationError,
    format_script_exception,
    run_script,
)
from src.apps.scheduled_task.schemas import ScheduledTaskCreate, ScheduledTaskUpdate
from src.core.config import settings
from src.core.constants import ScheduledTaskRunStatus, ScheduledTaskStatus, ScheduledTaskTriggerType

TASK_LOCK_PREFIX = "scheduled_task:lock:"
DEFAULT_LOCKED_BY = f"{socket.gethostname()}:{uuid.uuid4().hex[:12]}"


def _truncate(value: str | None, limit: int | None = None) -> str | None:
    if value is None:
        return None
    max_chars = limit or settings.SCHEDULED_TASK_LOG_MAX_CHARS
    if max_chars <= 0 or len(value) <= max_chars:
        return value
    return value[:max_chars] + "\n...[truncated]"


def _validate_status(value: str) -> str:
    if value not in {ScheduledTaskStatus.ENABLED, ScheduledTaskStatus.DISABLED}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"unsupported scheduled task status: {value}",
        )
    return value


def _validate_schedule(cron_expr: str, timezone: str) -> None:
    try:
        validate_cron_expr(cron_expr, timezone)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


def _next_run_for(task: ScheduledTask) -> object | None:
    if task.status != ScheduledTaskStatus.ENABLED:
        return None
    return compute_next_run_at(task.cron_expr, task.timezone)


async def get_task(db: AsyncSession, task_id: int) -> ScheduledTask | None:
    return await db.get(ScheduledTask, task_id)


async def require_task(db: AsyncSession, task_id: int) -> ScheduledTask:
    task = await get_task(db, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Scheduled task not found")
    return task


async def _paginate[T](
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


async def list_tasks(
    db: AsyncSession,
    *,
    page: int,
    size: int,
    status_filter: str | None = None,
    keyword: str | None = None,
) -> tuple[list[ScheduledTask], int]:
    stmt = select(ScheduledTask)
    if status_filter:
        stmt = stmt.where(ScheduledTask.status == _validate_status(status_filter))
    if keyword:
        stmt = stmt.where(ScheduledTask.name.like(f"%{keyword}%"))
    return await _paginate(db, stmt, ScheduledTask, page=page, size=size)


async def list_due_tasks(db: AsyncSession) -> list[ScheduledTask]:
    now = utc_now()
    return list(
        (
            await db.execute(
                select(ScheduledTask)
                .where(ScheduledTask.status == ScheduledTaskStatus.ENABLED)
                .where(ScheduledTask.next_run_at.is_not(None))
                .where(ScheduledTask.next_run_at <= now)
                .order_by(ScheduledTask.next_run_at, ScheduledTask.id)
            )
        )
        .scalars()
        .all()
    )


async def ensure_enabled_tasks_have_next_run(db: AsyncSession) -> int:
    tasks = list(
        (
            await db.execute(
                select(ScheduledTask)
                .where(ScheduledTask.status == ScheduledTaskStatus.ENABLED)
                .where(ScheduledTask.next_run_at.is_(None))
            )
        )
        .scalars()
        .all()
    )
    for task in tasks:
        task.next_run_at = _next_run_for(task)
    if tasks:
        await db.commit()
    return len(tasks)


async def create_task(
    db: AsyncSession,
    payload: ScheduledTaskCreate,
    *,
    user_id: int | None,
) -> ScheduledTask:
    status_value = _validate_status(payload.status)
    _validate_schedule(payload.cron_expr, payload.timezone)
    task = ScheduledTask(
        name=payload.name.strip(),
        description=payload.description,
        cron_expr=payload.cron_expr.strip(),
        timezone=payload.timezone,
        code=payload.code,
        params=payload.params,
        status=status_value,
        timeout_seconds=payload.timeout_seconds,
        created_by=user_id,
        updated_by=user_id,
    )
    task.next_run_at = _next_run_for(task)
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


async def update_task(
    db: AsyncSession,
    task: ScheduledTask,
    payload: ScheduledTaskUpdate,
    *,
    user_id: int | None,
) -> ScheduledTask:
    values = payload.model_dump(exclude_unset=True)
    next_cron = values.get("cron_expr", task.cron_expr)
    next_timezone = values.get("timezone", task.timezone)
    next_status = values.get("status", task.status)

    _validate_status(next_status)
    _validate_schedule(next_cron, next_timezone)

    for field, value in values.items():
        if isinstance(value, str) and field in {"name", "cron_expr"}:
            value = value.strip()
        setattr(task, field, value)
    task.updated_by = user_id
    task.next_run_at = _next_run_for(task)
    await db.commit()
    await db.refresh(task)
    return task


async def set_task_status(
    db: AsyncSession,
    task: ScheduledTask,
    *,
    status_value: str,
    user_id: int | None,
) -> ScheduledTask:
    task.status = _validate_status(status_value)
    task.updated_by = user_id
    task.next_run_at = _next_run_for(task)
    await db.commit()
    await db.refresh(task)
    return task


async def delete_task(db: AsyncSession, task: ScheduledTask) -> None:
    await db.delete(task)
    await db.commit()


async def list_task_runs(
    db: AsyncSession,
    *,
    task_id: int,
    page: int,
    size: int,
    status_filter: str | None = None,
) -> tuple[list[ScheduledTaskRun], int]:
    stmt = select(ScheduledTaskRun).where(ScheduledTaskRun.task_id == task_id)
    if status_filter:
        stmt = stmt.where(ScheduledTaskRun.status == status_filter)
    return await _paginate(db, stmt, ScheduledTaskRun, page=page, size=size)


async def _has_active_run(db: AsyncSession, task: ScheduledTask) -> bool:
    cutoff = utc_now() - timedelta(seconds=max(task.timeout_seconds, 1) + 60)
    existing = (
        await db.execute(
            select(ScheduledTaskRun.id)
            .where(ScheduledTaskRun.task_id == task.id)
            .where(ScheduledTaskRun.status == ScheduledTaskRunStatus.RUNNING)
            .where(ScheduledTaskRun.started_at >= cutoff)
            .limit(1)
        )
    ).scalar_one_or_none()
    return existing is not None


async def _create_run(
    db: AsyncSession,
    task: ScheduledTask,
    *,
    trigger_type: str,
    status_value: str,
    locked_by: str | None,
    error: str | None = None,
) -> ScheduledTaskRun:
    now = utc_now()
    run = ScheduledTaskRun(
        task_id=task.id,
        trigger_type=trigger_type,
        status=status_value,
        started_at=now,
        finished_at=now if status_value == ScheduledTaskRunStatus.SKIPPED else None,
        duration_ms=0 if status_value == ScheduledTaskRunStatus.SKIPPED else None,
        stdout=None,
        stderr=None,
        error=_truncate(error),
        result=None,
        locked_by=locked_by,
    )
    db.add(run)
    if status_value == ScheduledTaskRunStatus.SKIPPED:
        task.next_run_at = _next_run_for(task)
    await db.commit()
    await db.refresh(run)
    return run


async def _acquire_lock(
    redis: Redis | None,
    task: ScheduledTask,
    locked_by: str,
) -> bool:
    if redis is None:
        return True
    ttl = max(task.timeout_seconds + 60, 60)
    result = await redis.set(f"{TASK_LOCK_PREFIX}{task.id}", locked_by, nx=True, ex=ttl)
    return bool(result)


async def _release_lock(redis: Redis | None, task_id: int, locked_by: str) -> None:
    if redis is None:
        return
    key = f"{TASK_LOCK_PREFIX}{task_id}"
    current = await redis.get(key)
    if current == locked_by:
        await redis.delete(key)


async def _mark_run_finished(
    db: AsyncSession,
    task: ScheduledTask,
    run: ScheduledTaskRun,
    *,
    status_value: str,
    started_at: object,
    stdout: str | None = None,
    stderr: str | None = None,
    error: str | None = None,
    result: Any | None = None,
) -> ScheduledTaskRun:
    finished_at = utc_now()
    run.status = status_value
    run.finished_at = finished_at
    run.duration_ms = int((finished_at - started_at).total_seconds() * 1000)  # type: ignore[arg-type]
    run.stdout = _truncate(stdout)
    run.stderr = _truncate(stderr)
    run.error = _truncate(error)
    run.result = result
    task.last_run_at = started_at
    task.next_run_at = _next_run_for(task)
    await db.commit()
    await db.refresh(run)
    return run


async def execute_task(
    db: AsyncSession,
    task: ScheduledTask,
    *,
    trigger_type: str,
    redis: Redis | None = None,
    locked_by: str = DEFAULT_LOCKED_BY,
) -> ScheduledTaskRun:
    if trigger_type not in {ScheduledTaskTriggerType.SCHEDULE, ScheduledTaskTriggerType.MANUAL}:
        raise ValueError(f"unsupported trigger type: {trigger_type}")

    task_id = task.id
    lock_value = f"{locked_by}:{uuid.uuid4().hex}"
    if not await _acquire_lock(redis, task, lock_value):
        return await _create_run(
            db,
            task,
            trigger_type=trigger_type,
            status_value=ScheduledTaskRunStatus.SKIPPED,
            locked_by=lock_value,
            error="previous run is still active",
        )

    try:
        if await _has_active_run(db, task):
            return await _create_run(
                db,
                task,
                trigger_type=trigger_type,
                status_value=ScheduledTaskRunStatus.SKIPPED,
                locked_by=lock_value,
                error="previous run is still active",
            )

        run = await _create_run(
            db,
            task,
            trigger_type=trigger_type,
            status_value=ScheduledTaskRunStatus.RUNNING,
            locked_by=lock_value,
        )
        started_at = run.started_at
        run_id = run.id
        try:
            result = await run_script(
                task.code,
                params=task.params or {},
                db=db,
                redis=redis,
                timeout_seconds=task.timeout_seconds,
            )
        except TimeoutError:
            await db.rollback()
            run = await db.get(ScheduledTaskRun, run_id) or run
            task = await db.get(ScheduledTask, task_id) or task
            return await _mark_run_finished(
                db,
                task,
                run,
                status_value=ScheduledTaskRunStatus.TIMEOUT,
                started_at=started_at,
                error=f"task exceeded timeout of {task.timeout_seconds} seconds",
            )
        except ScriptValidationError as exc:
            await db.rollback()
            run = await db.get(ScheduledTaskRun, run_id) or run
            task = await db.get(ScheduledTask, task_id) or task
            return await _mark_run_finished(
                db,
                task,
                run,
                status_value=ScheduledTaskRunStatus.FAILED,
                started_at=started_at,
                error=str(exc),
            )
        except Exception as exc:
            await db.rollback()
            run = await db.get(ScheduledTaskRun, run_id) or run
            task = await db.get(ScheduledTask, task_id) or task
            return await _mark_run_finished(
                db,
                task,
                run,
                status_value=ScheduledTaskRunStatus.FAILED,
                started_at=started_at,
                error=format_script_exception(exc),
            )

        run = await db.get(ScheduledTaskRun, run_id) or run
        task = await db.get(ScheduledTask, task_id) or task
        return await _mark_run_finished(
            db,
            task,
            run,
            status_value=ScheduledTaskRunStatus.SUCCESS,
            started_at=started_at,
            stdout=result.stdout,
            stderr=result.stderr,
            result=result.result,
        )
    finally:
        await _release_lock(redis, task_id, lock_value)
