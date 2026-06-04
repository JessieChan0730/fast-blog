"""Tests for scheduled task APIs and runner behavior."""

from __future__ import annotations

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
    return body["data"]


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


def _task_payload(**overrides):
    payload = {
        "name": "Cache warmer",
        "description": "Manual cache warmup",
        "cron_expr": "*/5 * * * *",
        "timezone": "Asia/Shanghai",
        "code": """
async def run(ctx):
    ctx.logger.info("warming %s", ctx.params["key"])
    await ctx.redis.set(ctx.params["key"], "ok")
    return {"warmed": ctx.params["key"]}
""".strip(),
        "params": {"key": "scheduled:test"},
        "status": "disabled",
        "timeout_seconds": 5,
    }
    payload.update(overrides)
    return payload


async def test_scheduled_task_requires_auth(client: AsyncClient) -> None:
    response = await client.get(f"{API}/scheduled-tasks")
    assert response.status_code == 401


async def test_scheduled_task_requires_read_permission(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    user = await _make_user(
        db_session,
        username="notification-reader-task",
        permission_codes=[Permissions.NOTIFICATION_READ],
    )

    response = await client.get(f"{API}/scheduled-tasks", headers=_auth(user))

    assert response.status_code == 403


async def test_scheduled_task_crud_and_manual_run(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis,
) -> None:
    user = await _make_user(
        db_session,
        username="scheduled-task-admin",
        permission_codes=[
            Permissions.SCHEDULED_TASK_READ,
            Permissions.SCHEDULED_TASK_CREATE,
            Permissions.SCHEDULED_TASK_UPDATE,
            Permissions.SCHEDULED_TASK_DELETE,
            Permissions.SCHEDULED_TASK_EXECUTE,
        ],
    )

    create_response = await client.post(
        f"{API}/scheduled-tasks",
        headers=_auth(user),
        json=_task_payload(),
    )
    assert create_response.status_code == 200
    task = _data(create_response)
    assert task["status"] == "disabled"
    assert task["next_run_at"] is None

    enable_response = await client.post(
        f"{API}/scheduled-tasks/{task['id']}/enable",
        headers=_auth(user),
    )
    assert enable_response.status_code == 200
    enabled = _data(enable_response)
    assert enabled["status"] == "enabled"
    assert enabled["next_run_at"] is not None

    run_response = await client.post(
        f"{API}/scheduled-tasks/{task['id']}/run",
        headers=_auth(user),
    )
    assert run_response.status_code == 200
    run = _data(run_response)
    assert run["status"] == "success"
    assert run["result"] == {"warmed": "scheduled:test"}
    assert "warming scheduled:test" in run["stdout"]
    assert await fake_redis.get("scheduled:test") == "ok"

    list_response = await client.get(f"{API}/scheduled-tasks", headers=_auth(user))
    listed = _data(list_response)
    assert listed["total"] == 1
    assert listed["items"][0]["name"] == "Cache warmer"

    runs_response = await client.get(
        f"{API}/scheduled-tasks/{task['id']}/runs",
        headers=_auth(user),
    )
    runs = _data(runs_response)
    assert runs["total"] == 1
    assert runs["items"][0]["status"] == "success"

    delete_response = await client.delete(
        f"{API}/scheduled-tasks/{task['id']}",
        headers=_auth(user),
    )
    assert delete_response.status_code == 204


async def test_scheduled_task_rejects_invalid_cron(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    user = await _make_user(
        db_session,
        username="scheduled-task-creator",
        permission_codes=[Permissions.SCHEDULED_TASK_CREATE],
    )

    response = await client.post(
        f"{API}/scheduled-tasks",
        headers=_auth(user),
        json=_task_payload(cron_expr="bad cron"),
    )

    assert response.status_code == 400
    assert "5 fields" in response.json()["err"]


async def test_scheduled_task_runner_rejects_imports(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    user = await _make_user(
        db_session,
        username="scheduled-task-runner",
        permission_codes=[
            Permissions.SCHEDULED_TASK_CREATE,
            Permissions.SCHEDULED_TASK_EXECUTE,
        ],
    )
    create_response = await client.post(
        f"{API}/scheduled-tasks",
        headers=_auth(user),
        json=_task_payload(
            code="""
import os

async def run(ctx):
    return os.environ
""".strip()
        ),
    )
    task = _data(create_response)

    run_response = await client.post(
        f"{API}/scheduled-tasks/{task['id']}/run",
        headers=_auth(user),
    )

    run = _data(run_response)
    assert run["status"] == "failed"
    assert "import statements are not allowed" in run["error"]


async def test_scheduled_task_skips_when_lock_exists(
    client: AsyncClient,
    db_session: AsyncSession,
    fake_redis,
) -> None:
    user = await _make_user(
        db_session,
        username="scheduled-task-lock",
        permission_codes=[
            Permissions.SCHEDULED_TASK_CREATE,
            Permissions.SCHEDULED_TASK_EXECUTE,
        ],
    )
    create_response = await client.post(
        f"{API}/scheduled-tasks",
        headers=_auth(user),
        json=_task_payload(),
    )
    task = _data(create_response)
    await fake_redis.set(f"scheduled_task:lock:{task['id']}", "other", ex=60)

    run_response = await client.post(
        f"{API}/scheduled-tasks/{task['id']}/run",
        headers=_auth(user),
    )

    run = _data(run_response)
    assert run["status"] == "skipped"
    assert run["error"] == "previous run is still active"
