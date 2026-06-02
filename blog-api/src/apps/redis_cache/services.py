"""Business logic for Redis cache inspection."""

from __future__ import annotations

from redis.asyncio import Redis
from redis.client import NEVER_DECODE

from src.apps.redis_cache.schemas import (
    RedisCacheKeyDetail,
    RedisCacheKeyPage,
    RedisCacheKeySummary,
    RedisCacheValue,
    RedisSortedSetItem,
)

STRING_PREVIEW_LIMIT = 64 * 1024
COLLECTION_PREVIEW_LIMIT = 200
RawRedisKey = bytes | str


def _raw_options() -> dict[str, list[object]]:
    return {NEVER_DECODE: []}


def _to_text(value: object) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


async def _ttl(redis: Redis, key: RawRedisKey) -> int:
    return int(await redis.ttl(key))


async def _key_type(redis: Redis, key: RawRedisKey) -> str:
    return _to_text(await redis.execute_command("TYPE", key, **_raw_options()))


async def list_keys(
    redis: Redis,
    *,
    cursor: int = 0,
    pattern: str = "*",
    count: int = 100,
) -> RedisCacheKeyPage:
    normalized_pattern = pattern.strip() or "*"
    next_cursor, keys = await redis.scan(
        cursor=cursor,
        match=normalized_pattern,
        count=count,
        **_raw_options(),
    )

    items: list[RedisCacheKeySummary] = []
    for raw_key in keys:
        key = _to_text(raw_key)
        key_type = await _key_type(redis, raw_key)
        ttl = await _ttl(redis, raw_key)
        if key_type == "none" or ttl == -2:
            continue
        value, length, truncated = await _read_key_value(redis, key=raw_key, key_type=key_type)
        items.append(
            RedisCacheKeySummary(
                key=key,
                type=key_type,
                ttl=ttl,
                value=value,
                length=length,
                truncated=truncated,
            )
        )

    items.sort(key=lambda item: item.key)
    return RedisCacheKeyPage(
        cursor=int(next_cursor),
        pattern=normalized_pattern,
        count=count,
        items=items,
    )


async def get_key_detail(redis: Redis, key: str) -> RedisCacheKeyDetail | None:
    key_type = await _key_type(redis, key)
    if key_type == "none":
        return None

    ttl = await _ttl(redis, key)
    if ttl == -2:
        return None

    value, length, truncated = await _read_key_value(redis, key=key, key_type=key_type)

    return RedisCacheKeyDetail(
        key=key,
        type=key_type,
        ttl=ttl,
        value=value,
        length=length,
        truncated=truncated,
    )


async def delete_key(redis: Redis, key: str) -> bool:
    return bool(await redis.delete(key))


async def _read_key_value(
    redis: Redis,
    *,
    key: RawRedisKey,
    key_type: str,
) -> tuple[RedisCacheValue, int | None, bool]:
    truncated = False

    if key_type == "string":
        raw_value = await redis.execute_command("GET", key, **_raw_options())
        value = "" if raw_value is None else _to_text(raw_value)
        length = len(value)
        if length > STRING_PREVIEW_LIMIT:
            value = value[:STRING_PREVIEW_LIMIT]
            truncated = True
    elif key_type == "hash":
        length = int(await redis.hlen(key))
        value = await _scan_hash(redis, key, limit=COLLECTION_PREVIEW_LIMIT)
        truncated = length > len(value)
    elif key_type == "list":
        length = int(await redis.llen(key))
        raw_items = await redis.execute_command(
            "LRANGE",
            key,
            0,
            COLLECTION_PREVIEW_LIMIT - 1,
            **_raw_options(),
        )
        value = [_to_text(item) for item in raw_items]
        truncated = length > len(value)
    elif key_type == "set":
        length = int(await redis.scard(key))
        value = await _scan_set(redis, key, limit=COLLECTION_PREVIEW_LIMIT)
        truncated = length > len(value)
    elif key_type == "zset":
        length = int(await redis.zcard(key))
        raw_items = await redis.execute_command(
            "ZRANGE",
            key,
            0,
            COLLECTION_PREVIEW_LIMIT - 1,
            "WITHSCORES",
            **{
                "score_cast_func": float,
                "withscores": True,
                **_raw_options(),
            },
        )
        value = [
            RedisSortedSetItem(value=_to_text(member), score=float(score))
            for member, score in raw_items
        ]
        truncated = length > len(value)
    else:
        value = None
        length = None

    return value, length, truncated


async def _scan_hash(redis: Redis, key: RawRedisKey, *, limit: int) -> dict[str, str]:
    cursor = 0
    values: dict[str, str] = {}
    while len(values) < limit:
        cursor, batch = await redis.execute_command(
            "HSCAN",
            key,
            cursor,
            "COUNT",
            limit,
            no_values=False,
            **_raw_options(),
        )
        for field, value in batch.items():
            values[_to_text(field)] = _to_text(value)
            if len(values) >= limit:
                break
        if int(cursor) == 0:
            break
    return dict(sorted(values.items(), key=lambda item: item[0]))


async def _scan_set(redis: Redis, key: RawRedisKey, *, limit: int) -> list[str]:
    cursor = 0
    values: list[str] = []
    while len(values) < limit:
        cursor, batch = await redis.execute_command(
            "SSCAN",
            key,
            cursor,
            "COUNT",
            limit,
            **_raw_options(),
        )
        for item in batch:
            values.append(_to_text(item))
            if len(values) >= limit:
                break
        if int(cursor) == 0:
            break
    return sorted(values)
