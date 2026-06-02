"""Tests for CMS Redis cache inspection routes."""

from __future__ import annotations

from urllib.parse import quote

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.user import services as user_services
from src.apps.user.models import Permission, Role, User
from src.core.config import settings
from src.core.constants import Permissions
from src.core.security import create_access_token

API = settings.APP_PREFIX


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _data(response) -> object:
    body = response.json()
    assert body["code"] == 200
    assert body["msg"] == "请求成功"
    return body["data"]


def _key_url(key: str) -> str:
    return f"{API}/redis-cache/keys/{quote(key, safe='')}"


async def _make_user(
    db: AsyncSession,
    *,
    username: str,
    permission_codes: list[str] | None = None,
) -> User:
    user = User(username=username, password_hash="hashed")
    if permission_codes:
        permissions: list[Permission] = []
        for code in permission_codes:
            existing = await user_services.get_permission_by_code(db, code)
            permissions.append(
                existing or Permission(code=code, name=code, group=code.split(":", 1)[0])
            )
        user.roles = [
            Role(code=f"{username}_role", name=f"{username} role", permissions=permissions)
        ]
    db.add(user)
    await db.commit()
    loaded = await user_services.get_user_by_id(db, user.id)
    assert loaded is not None
    return loaded


async def test_list_redis_cache_keys_requires_auth(client: AsyncClient) -> None:
    response = await client.get(f"{API}/redis-cache/keys")
    assert response.status_code == 401


async def test_list_redis_cache_keys_requires_read_permission(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    user = await _make_user(
        db_session,
        username="notification-reader",
        permission_codes=[Permissions.NOTIFICATION_READ],
    )

    response = await client.get(f"{API}/redis-cache/keys", headers=_auth(user))

    assert response.status_code == 403


async def test_redis_cache_list_and_detail_support_common_types(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis,
) -> None:
    user = await _make_user(
        db_session,
        username="redis-reader",
        permission_codes=[Permissions.REDIS_CACHE_READ],
    )
    await fake_redis.set("blog:post:1", "hello", ex=300)
    await fake_redis.hset("blog:post:meta", mapping={"status": "published", "title": "Hello"})
    await fake_redis.rpush("blog:list", "a", "b")
    await fake_redis.sadd("blog:set", "x", "y")
    await fake_redis.zadd("blog:zset", {"a": 1.25, "b": 2})
    await fake_redis.set("blog:binary", b"\xffhello")

    response = await client.get(
        f"{API}/redis-cache/keys",
        headers=_auth(user),
        params={"pattern": "blog:*", "count": 100},
    )

    assert response.status_code == 200
    body = _data(response)
    by_key = {item["key"]: item for item in body["items"]}
    assert by_key["blog:binary"]["type"] == "string"
    assert by_key["blog:binary"]["value"] == "\ufffdhello"
    assert by_key["blog:post:1"]["type"] == "string"
    assert by_key["blog:post:1"]["value"] == "hello"
    assert by_key["blog:post:1"]["ttl"] > 0
    assert by_key["blog:post:meta"]["type"] == "hash"
    assert by_key["blog:post:meta"]["value"] == {"status": "published", "title": "Hello"}
    assert by_key["blog:list"]["type"] == "list"
    assert by_key["blog:list"]["value"] == ["a", "b"]
    assert by_key["blog:set"]["type"] == "set"
    assert by_key["blog:set"]["value"] == ["x", "y"]
    assert by_key["blog:zset"]["type"] == "zset"
    assert by_key["blog:zset"]["value"] == [
        {"score": 1.25, "value": "a"},
        {"score": 2.0, "value": "b"},
    ]

    response = await client.get(_key_url("blog:post:1"), headers=_auth(user))
    assert _data(response)["value"] == "hello"

    response = await client.get(_key_url("blog:binary"), headers=_auth(user))
    assert _data(response)["value"] == "\ufffdhello"

    response = await client.get(_key_url("blog:post:meta"), headers=_auth(user))
    assert _data(response)["value"] == {"status": "published", "title": "Hello"}

    response = await client.get(_key_url("blog:list"), headers=_auth(user))
    assert _data(response)["value"] == ["a", "b"]

    response = await client.get(_key_url("blog:set"), headers=_auth(user))
    assert _data(response)["value"] == ["x", "y"]

    response = await client.get(_key_url("blog:zset"), headers=_auth(user))
    assert _data(response)["value"] == [
        {"score": 1.25, "value": "a"},
        {"score": 2.0, "value": "b"},
    ]


async def test_redis_cache_detail_returns_404_for_missing_key(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    user = await _make_user(
        db_session,
        username="redis-reader-missing",
        permission_codes=[Permissions.REDIS_CACHE_READ],
    )

    response = await client.get(_key_url("missing:key"), headers=_auth(user))

    assert response.status_code == 404


async def test_delete_redis_cache_key_requires_delete_permission(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis,
) -> None:
    user = await _make_user(
        db_session,
        username="redis-reader-only",
        permission_codes=[Permissions.REDIS_CACHE_READ],
    )
    await fake_redis.set("cache:delete", "1")

    response = await client.delete(_key_url("cache:delete"), headers=_auth(user))

    assert response.status_code == 403
    assert await fake_redis.exists("cache:delete") == 1


async def test_delete_redis_cache_key_deletes_key(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis,
) -> None:
    user = await _make_user(
        db_session,
        username="redis-deleter",
        permission_codes=[Permissions.REDIS_CACHE_DELETE],
    )
    await fake_redis.set("cache:delete", "1")

    response = await client.delete(_key_url("cache:delete"), headers=_auth(user))

    assert response.status_code == 204
    assert await fake_redis.exists("cache:delete") == 0

    response = await client.delete(_key_url("cache:delete"), headers=_auth(user))
    assert response.status_code == 404
