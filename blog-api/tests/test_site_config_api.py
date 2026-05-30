"""API tests for public site-config endpoints."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.site_config.models import SiteConfig
from src.apps.site_config.services import (
    ENCRYPTED_PREFIX,
    SECRET_MASK,
    STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY,
    STORAGE_TYPE_KEY,
    clear_site_config_cache,
    get_config_values,
)
from src.apps.user import services as user_services
from src.apps.user.models import Permission, Role, User
from src.core.config import settings
from src.core.constants import Permissions
from src.core.security import create_access_token

API = settings.APP_PREFIX


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


async def _make_user(
    db: AsyncSession,
    *,
    username: str,
    is_super: bool = False,
    permission_codes: list[str] | None = None,
) -> User:
    user = User(username=username, password_hash="hashed", is_super=is_super)
    if permission_codes:
        permissions: list[Permission] = []
        for code in permission_codes:
            existing = await user_services.get_permission_by_code(db, code)
            permissions.append(
                existing or Permission(code=code, name=code, group=code.split(":", 1)[0])
            )
        role = Role(code=f"{username}_role", name=f"{username} role", permissions=permissions)
        user.roles = [role]
    db.add(user)
    await db.commit()
    loaded = await user_services.get_user_by_id(db, user.id)
    assert loaded is not None
    return loaded


async def test_get_public_site_config_returns_footer_settings(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    db_session.add_all(
        [
            SiteConfig(
                config_key="site.copyright_text",
                config_value="(c) 2026 neuromancer.club",
                label="Copyright",
                group="general",
            ),
            SiteConfig(
                config_key="site.icp_record",
                config_value="赣ICP备2026000000号-1",
                label="ICP record",
                group="general",
            ),
        ]
    )
    await db_session.commit()

    response = await client.get("/api/v1/site-config/public")

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200
    assert body["msg"] == "请求成功"
    assert body["data"] == {
        "copyrightText": "(c) 2026 neuromancer.club",
        "icpRecord": "赣ICP备2026000000号-1",
    }


async def test_get_public_site_config_does_not_expose_private_settings(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    db_session.add_all(
        [
            SiteConfig(
                config_key="site.copyright_text",
                config_value="(c) 2026 neuromancer.club",
                group="general",
            ),
            SiteConfig(
                config_key="image_host.access_key",
                config_value="secret-access-key",
                group="image_host",
                is_secret=True,
            ),
        ]
    )
    await db_session.commit()

    response = await client.get("/api/v1/site-config/public")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data == {
        "copyrightText": "(c) 2026 neuromancer.club",
        "icpRecord": None,
    }
    assert "image_host.access_key" not in data
    assert "secret-access-key" not in response.text


async def test_get_public_site_config_allows_empty_configuration(
    client: AsyncClient,
) -> None:
    clear_site_config_cache()
    response = await client.get("/api/v1/site-config/public")

    assert response.status_code == 200
    assert response.json()["data"] == {
        "copyrightText": None,
        "icpRecord": None,
    }


async def test_list_site_configs_requires_read_permission(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    reader = await _make_user(
        db_session,
        username="site-config-reader",
        permission_codes=[Permissions.SITE_CONFIG_READ],
    )

    response = await client.get(f"{API}/site-config", headers=_auth(reader))

    assert response.status_code == 200
    keys = [item["configKey"] for item in response.json()["data"]]
    assert "site.copyright_text" in keys
    assert STORAGE_TYPE_KEY in keys


async def test_patch_site_configs_requires_update_permission(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    reader = await _make_user(
        db_session,
        username="site-config-readonly",
        permission_codes=[Permissions.SITE_CONFIG_READ],
    )

    response = await client.patch(
        f"{API}/site-config",
        headers=_auth(reader),
        json={"items": [{"configKey": STORAGE_TYPE_KEY, "configValue": "local"}]},
    )

    assert response.status_code == 403


async def test_patch_site_configs_encrypts_and_masks_secret_values(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    editor = await _make_user(
        db_session,
        username="site-config-editor",
        permission_codes=[Permissions.SITE_CONFIG_UPDATE],
    )

    response = await client.patch(
        f"{API}/site-config",
        headers=_auth(editor),
        json={
            "items": [
                {"configKey": STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY, "configValue": "oss-secret"}
            ]
        },
    )

    assert response.status_code == 200
    item = next(
        row
        for row in response.json()["data"]
        if row["configKey"] == STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY
    )
    assert item["configValue"] == SECRET_MASK
    assert item["hasValue"] is True

    stored = (
        await db_session.execute(
            select(SiteConfig).where(SiteConfig.config_key == STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY)
        )
    ).scalar_one()
    assert stored.config_value is not None
    assert stored.config_value.startswith(ENCRYPTED_PREFIX)
    assert "oss-secret" not in stored.config_value

    values = await get_config_values(db_session, [STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY])
    assert values[STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY] == "oss-secret"


async def test_patch_secret_blank_preserves_existing_value(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    editor = await _make_user(
        db_session,
        username="site-config-editor-blank",
        permission_codes=[Permissions.SITE_CONFIG_UPDATE],
    )
    await client.patch(
        f"{API}/site-config",
        headers=_auth(editor),
        json={
            "items": [
                {"configKey": STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY, "configValue": "first-secret"}
            ]
        },
    )

    response = await client.patch(
        f"{API}/site-config",
        headers=_auth(editor),
        json={"items": [{"configKey": STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY, "configValue": ""}]},
    )

    assert response.status_code == 200
    values = await get_config_values(db_session, [STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY])
    assert values[STORAGE_ALIYUN_ACCESS_KEY_SECRET_KEY] == "first-secret"


async def test_patch_site_configs_rejects_unknown_keys(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    editor = await _make_user(
        db_session,
        username="site-config-editor-unknown",
        permission_codes=[Permissions.SITE_CONFIG_UPDATE],
    )

    response = await client.patch(
        f"{API}/site-config",
        headers=_auth(editor),
        json={"items": [{"configKey": "unknown.key", "configValue": "x"}]},
    )

    assert response.status_code == 400
    assert "unknown.key" in response.json()["err"]


async def test_site_config_update_clears_public_cache(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    clear_site_config_cache()
    editor = await _make_user(
        db_session,
        username="site-config-editor-cache",
        permission_codes=[Permissions.SITE_CONFIG_UPDATE],
    )
    db_session.add(
        SiteConfig(
            config_key="site.copyright_text",
            config_value="old",
            label="Copyright",
            group="general",
        )
    )
    await db_session.commit()

    first = await client.get(f"{API}/site-config/public")
    assert first.json()["data"]["copyrightText"] == "old"

    response = await client.patch(
        f"{API}/site-config",
        headers=_auth(editor),
        json={"items": [{"configKey": "site.copyright_text", "configValue": "new"}]},
    )
    assert response.status_code == 200

    second = await client.get(f"{API}/site-config/public")
    assert second.json()["data"]["copyrightText"] == "new"
