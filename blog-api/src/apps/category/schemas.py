"""Pydantic schemas for category APIs (public + admin)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CategoryRead(BaseModel):
    id: int
    type: str
    name: str
    slug: str
    description: str | None = None
    count: int | None = None

    model_config = ConfigDict(from_attributes=True)


class CategoryUsage(BaseModel):
    blogs: int = 0
    photos: int = 0
    total: int = 0


class CategoryDetail(BaseModel):
    id: int
    type: str
    name: str
    slug: str
    sort: int
    created_at: datetime
    updated_at: datetime
    usage: CategoryUsage = Field(default_factory=CategoryUsage)

    model_config = ConfigDict(from_attributes=True)


class CategoryCreate(BaseModel):
    type: str = Field(..., min_length=1, max_length=16)
    name: str = Field(..., min_length=1, max_length=64)
    slug: str | None = Field(default=None, max_length=64)
    sort: int = Field(default=0, ge=0)


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    slug: str | None = Field(default=None, max_length=64)
    sort: int | None = Field(default=None, ge=0)
