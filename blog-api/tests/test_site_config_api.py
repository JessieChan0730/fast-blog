"""API tests for public site-config endpoints."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.site_config.models import SiteConfig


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
    assert body["code"] == 0
    assert body["message"] == "success"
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
    response = await client.get("/api/v1/site-config/public")

    assert response.status_code == 200
    assert response.json()["data"] == {
        "copyrightText": None,
        "icpRecord": None,
    }
