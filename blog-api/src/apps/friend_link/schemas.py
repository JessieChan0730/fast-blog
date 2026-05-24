"""Pydantic schemas for public friend-link APIs.

Field aliases use camelCase so the JSON contract matches
`blog-view/src/types/friendLink.ts`.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def _blank_to_none(value: object) -> object:
    if isinstance(value, str):
        value = value.strip()
        if value == "":
            return None
    return value


def _validate_http_url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("URL must be a valid http or https URL")
    return value


class FriendLinkRead(BaseModel):
    id: int
    name: str
    url: str
    avatar: str | None = None
    description: str | None = None
    approved: bool = True
    created_at: datetime = Field(alias="createdAt")

    model_config = ConfigDict(populate_by_name=True)


class FriendLinkApply(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    url: str = Field(min_length=1, max_length=512)
    avatar: str | None = Field(default=None, max_length=512)
    description: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=128)

    @field_validator("name", "url", mode="before")
    @classmethod
    def strip_required_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("avatar", "description", "email", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        return _blank_to_none(value)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return _validate_http_url(value)

    @field_validator("avatar")
    @classmethod
    def validate_avatar(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_http_url(value)


class FriendLinkApplyResult(BaseModel):
    id: int


class FriendLinkAdminItem(BaseModel):
    id: int
    name: str
    url: str
    avatar: str | None = None
    description: str | None = None
    email: str | None = None
    status: str
    reject_reason: str | None = None
    sort: int
    reviewed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FriendLinkReview(BaseModel):
    status: Literal["approved", "rejected"]
    reject_reason: str | None = Field(default=None, max_length=255)

    @field_validator("reject_reason", mode="before")
    @classmethod
    def normalize_reject_reason(cls, value: object) -> object:
        return _blank_to_none(value)
