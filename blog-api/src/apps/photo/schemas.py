"""Pydantic schemas for public photo APIs."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PhotoRead(BaseModel):
    id: int
    src: str
    thumb: str | None = None
    width: int | None = None
    height: int | None = None
    title: str | None = None
    description: str | None = None
    taken_at: datetime | None = Field(default=None, alias="takenAt")
    location: str | None = None
    tags: list[str] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)


class PaginatedPhotos(BaseModel):
    list: list[PhotoRead]
    total: int
    page: int
    page_size: int = Field(alias="pageSize")
    has_more: bool = Field(alias="hasMore")

    model_config = ConfigDict(populate_by_name=True)
