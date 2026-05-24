"""Pydantic schemas for the tag app."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TagRead(BaseModel):
    id: int
    name: str
    slug: str
    color: str | None = None

    model_config = ConfigDict(from_attributes=True)


class TagUsage(BaseModel):
    blogs: int = 0
    photos: int = 0
    profiles: int = 0
    total: int = 0


class TagDetail(BaseModel):
    id: int
    name: str
    slug: str
    color: str | None = None
    created_at: datetime
    usage: TagUsage = Field(default_factory=TagUsage)

    model_config = ConfigDict(from_attributes=True)


class TagCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    slug: str | None = Field(default=None, max_length=64)
    color: str | None = Field(default=None, max_length=16)


class TagUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    slug: str | None = Field(default=None, max_length=64)
    color: str | None = Field(default=None, max_length=16)
