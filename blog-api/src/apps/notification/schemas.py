"""Pydantic schemas for the notification app."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NotificationRead(BaseModel):
    id: int
    type: str
    title: str
    content: str | None = None
    read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaginatedNotifications(BaseModel):
    total: int
    page: int
    size: int
    items: list[NotificationRead] = Field(default_factory=list)


class UnreadCountResponse(BaseModel):
    unread: int
