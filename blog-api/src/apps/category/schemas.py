"""Pydantic schemas for public category APIs."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class CategoryRead(BaseModel):
    id: int
    type: str
    name: str
    slug: str
    description: str | None = None
    count: int | None = None

    model_config = ConfigDict(from_attributes=True)
