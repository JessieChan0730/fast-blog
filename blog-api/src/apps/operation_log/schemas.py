"""Pydantic schemas for admin log APIs."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OperationLogRead(BaseModel):
    id: int
    user_id: int | None = None
    module: str | None = None
    action: str | None = None
    target_type: str | None = None
    target_id: str | None = None
    detail: dict | None = None
    ip: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExceptionLogRead(BaseModel):
    id: int
    method: str | None = None
    path: str | None = None
    query_string: str | None = None
    status_code: int | None = None
    exception_type: str
    message: str | None = None
    traceback: str | None = None
    ip: str | None = None
    user_agent: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VisitorLogRead(BaseModel):
    id: int
    ip: str | None = None
    method: str | None = None
    path: str
    title: str | None = None
    referer: str | None = None
    user_agent: str | None = None
    browser: str | None = None
    os: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LoginLogRead(BaseModel):
    id: int
    user_id: int | None = None
    username: str | None = None
    success: bool
    reason: str | None = None
    ip: str | None = None
    user_agent: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaginatedOperationLogs(BaseModel):
    total: int
    page: int
    size: int
    items: list[OperationLogRead] = Field(default_factory=list)


class PaginatedExceptionLogs(BaseModel):
    total: int
    page: int
    size: int
    items: list[ExceptionLogRead] = Field(default_factory=list)


class PaginatedVisitorLogs(BaseModel):
    total: int
    page: int
    size: int
    items: list[VisitorLogRead] = Field(default_factory=list)


class PaginatedLoginLogs(BaseModel):
    total: int
    page: int
    size: int
    items: list[LoginLogRead] = Field(default_factory=list)


class VisitorLogCreate(BaseModel):
    path: str = Field(..., min_length=1, max_length=255)
    title: str | None = Field(default=None, max_length=255)
