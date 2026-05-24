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


class ProfileContactWrite(BaseModel):
    """Input schema for a single contact row when updating the profile.

    Replaces the full contacts list in one shot (see `ProfileUpdate`);
    no stable id is exchanged because the rows are torn down and
    rebuilt on every save.
    """

    platform_key: str = Field(alias="platformKey", min_length=1, max_length=32)
    label: str | None = Field(default=None, max_length=64)
    icon: str | None = Field(default=None, max_length=255)
    url: str = Field(min_length=1, max_length=512)
    sort: int = 0

    model_config = ConfigDict(populate_by_name=True)


class ProfileUpdate(BaseModel):
    """Partial update payload for the singleton profile.

    Scalar fields use PATCH semantics (only fields explicitly set are
    applied). `contacts` and `tag_ids`, when provided, **replace** the
    full collection — pass an empty list to clear it, omit it to leave
    the relationship untouched.
    """

    nickname: str | None = Field(default=None, min_length=1, max_length=64)
    avatar: str | None = Field(default=None, max_length=512)
    signature: str | None = Field(default=None, max_length=255)
    bio: str | None = None
    location: str | None = Field(default=None, max_length=128)
    mbti: str | None = Field(default=None, max_length=8)
    job: str | None = Field(default=None, max_length=64)
    contacts: list[ProfileContactWrite] | None = None
    tag_ids: list[int] | None = Field(default=None, alias="tagIds")

    model_config = ConfigDict(populate_by_name=True)
