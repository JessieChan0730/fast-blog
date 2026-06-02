"""HTTP routes for CMS Redis cache inspection."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from redis.asyncio import Redis

from src.apps.operation_log import services as log_services
from src.apps.redis_cache import services
from src.apps.redis_cache.schemas import RedisCacheKeyDetail, RedisCacheKeyPage
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import DBSession, require_permission
from src.core.redis import get_redis
from src.core.schemas import ApiResponse, success

router = APIRouter()

RedisClient = Annotated[Redis, Depends(get_redis)]
RedisCacheReader = Annotated[User, Depends(require_permission(Permissions.REDIS_CACHE_READ))]
RedisCacheDeleter = Annotated[User, Depends(require_permission(Permissions.REDIS_CACHE_DELETE))]


@router.get("/keys", response_model=ApiResponse[RedisCacheKeyPage])
async def list_redis_cache_keys_endpoint(
    redis: RedisClient,
    _: RedisCacheReader,
    cursor: int = Query(0, ge=0),
    pattern: str = Query("*", min_length=1, max_length=512),
    count: int = Query(100, ge=1, le=500),
) -> ApiResponse[RedisCacheKeyPage]:
    return success(
        await services.list_keys(
            redis,
            cursor=cursor,
            pattern=pattern,
            count=count,
        )
    )


@router.get("/keys/{key:path}", response_model=ApiResponse[RedisCacheKeyDetail])
async def get_redis_cache_key_endpoint(
    key: str,
    redis: RedisClient,
    _: RedisCacheReader,
) -> ApiResponse[RedisCacheKeyDetail]:
    detail = await services.get_key_detail(redis, key)
    if detail is None:
        raise HTTPException(status_code=404, detail="Redis key not found")
    return success(detail)


@router.delete("/keys/{key:path}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_redis_cache_key_endpoint(
    key: str,
    request: Request,
    db: DBSession,
    redis: RedisClient,
    current_user: RedisCacheDeleter,
) -> None:
    if not await services.delete_key(redis, key):
        raise HTTPException(status_code=404, detail="Redis key not found")

    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="redis_cache",
        action="delete",
        target_type="redis_key",
        target_id=key[:64],
        detail={"key": key},
        ip=log_services.get_client_ip(request),
    )
