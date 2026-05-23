"""Pydantic schemas for the tag app."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class TagRead(BaseModel):
    id: int
    name: str
    slug: str
    color: str | None = None

    model_config = ConfigDict(from_attributes=True)
