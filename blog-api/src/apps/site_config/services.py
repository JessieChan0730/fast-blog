"""Business logic for public site-config APIs."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.site_config.models import SiteConfig
from src.apps.site_config.schemas import PublicSiteConfigRead

COPYRIGHT_TEXT_KEY = "site.copyright_text"
ICP_RECORD_KEY = "site.icp_record"
PUBLIC_SITE_CONFIG_KEYS = (COPYRIGHT_TEXT_KEY, ICP_RECORD_KEY)


async def get_public_site_config(db: AsyncSession) -> PublicSiteConfigRead:
    stmt = select(SiteConfig).where(SiteConfig.config_key.in_(PUBLIC_SITE_CONFIG_KEYS))
    rows = (await db.execute(stmt)).scalars().all()
    values = {row.config_key: row.config_value for row in rows}
    return PublicSiteConfigRead(
        copyright_text=values.get(COPYRIGHT_TEXT_KEY),
        icp_record=values.get(ICP_RECORD_KEY),
    )
