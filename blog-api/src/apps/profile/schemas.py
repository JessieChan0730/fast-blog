"""Pydantic schemas for public profile APIs.

Field aliases use camelCase so the JSON contract matches the front-end's
existing `siteConfig` shape in `blog-view/src/stores/app.store.ts`.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ProfileTagRead(BaseModel):
    id: int
    name: str
    slug: str
    color: str | None = None
    sort: int = 0

    model_config = ConfigDict(from_attributes=True)


class ProfileContactRead(BaseModel):
    id: int
    platform_key: str = Field(alias="platformKey")
    label: str | None = None
    icon: str | None = None
    url: str
    sort: int = 0

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class ProfileRead(BaseModel):
    id: int
    nickname: str
    avatar: str | None = None
    signature: str | None = None
    bio: str | None = None
    location: str | None = None
    mbti: str | None = None
    job: str | None = None
    contacts: list[ProfileContactRead] = Field(default_factory=list)
    tags: list[ProfileTagRead] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)
