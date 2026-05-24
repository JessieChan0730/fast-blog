"""Async Redis client wired into the FastAPI lifespan.

One `redis.asyncio.Redis` instance per process — created in the
`lifespan` startup hook, closed on shutdown, and stashed on
`app.state.redis`. Routes receive it through the `get_redis` dependency.

The client decodes UTF-8 responses (`decode_responses=True`) so callers
get `str` back from `GET` instead of `bytes`.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from redis.asyncio import Redis, from_url

from src.core.config import settings

logger = logging.getLogger(__name__)


async def init_redis(app: FastAPI) -> None:
    client: Redis = from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )
    # Ping eagerly so a misconfigured REDIS_URL fails at startup rather
    # than on the first request.
    try:
        await client.ping()
    except Exception:
        logger.exception("Failed to connect to Redis at %s", settings.REDIS_URL)
        raise
    app.state.redis = client
    logger.info("Redis client connected: %s", settings.REDIS_URL)


async def close_redis(app: FastAPI) -> None:
    client: Redis | None = getattr(app.state, "redis", None)
    if client is None:
        return
    await client.close()
    app.state.redis = None


async def get_redis(request: Request) -> Redis:
    """FastAPI dependency. Returns the process-wide Redis client.

    Tests override this via `app.dependency_overrides[get_redis]` to
    inject a fakeredis instance — see `tests/conftest.py`.
    """
    client: Redis | None = getattr(request.app.state, "redis", None)
    if client is None:
        raise RuntimeError("Redis client is not initialized — check the lifespan handler")
    return client
