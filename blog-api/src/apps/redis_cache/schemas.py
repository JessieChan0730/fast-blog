"""Pydantic schemas for Redis cache inspection."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RedisSortedSetItem(BaseModel):
    value: str
    score: float


RedisCacheValue = str | list[str] | dict[str, str] | list[RedisSortedSetItem] | None


class RedisCacheKeySummary(BaseModel):
    key: str
    type: str
    ttl: int
    value: RedisCacheValue
    length: int | None = Field(
        default=None,
        description="Total item count, or string length for string keys.",
    )
    truncated: bool = False


class RedisCacheKeyPage(BaseModel):
    cursor: int
    pattern: str
    count: int
    items: list[RedisCacheKeySummary]


class RedisCacheKeyDetail(BaseModel):
    key: str
    type: str
    ttl: int
    value: RedisCacheValue
    length: int | None = Field(
        default=None,
        description="Total item count, or string length for string keys.",
    )
    truncated: bool = False
