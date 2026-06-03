"""Pydantic schemas for scheduled task APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ScheduledTaskBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    description: str | None = Field(default=None, max_length=512)
    cron_expr: str = Field(..., min_length=1, max_length=64)
    timezone: str = Field(default="Asia/Shanghai", min_length=1, max_length=64)
    code: str = Field(..., min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)
    status: str = Field(default="disabled")
    timeout_seconds: int = Field(default=300, ge=1, le=86_400)


class ScheduledTaskCreate(ScheduledTaskBase):
    pass


class ScheduledTaskUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    description: str | None = Field(default=None, max_length=512)
    cron_expr: str | None = Field(default=None, min_length=1, max_length=64)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    code: str | None = Field(default=None, min_length=1)
    params: dict[str, Any] | None = None
    status: str | None = None
    timeout_seconds: int | None = Field(default=None, ge=1, le=86_400)


class ScheduledTaskSummary(BaseModel):
    id: int
    name: str
    description: str | None = None
    cron_expr: str
    timezone: str
    status: str
    timeout_seconds: int
    last_run_at: datetime | None = None
    next_run_at: datetime | None = None
    created_by: int | None = None
    updated_by: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScheduledTaskDetail(ScheduledTaskSummary):
    code: str
    params: dict[str, Any]


class ScheduledTaskRunRead(BaseModel):
    id: int
    task_id: int
    trigger_type: str
    status: str
    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_ms: int | None = None
    stdout: str | None = None
    stderr: str | None = None
    error: str | None = None
    result: Any | None = None
    locked_by: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaginatedScheduledTasks(BaseModel):
    items: list[ScheduledTaskSummary]
    total: int
    page: int
    size: int


class PaginatedScheduledTaskRuns(BaseModel):
    items: list[ScheduledTaskRunRead]
    total: int
    page: int
    size: int
