"""HTTP routes for public site-config APIs."""

from __future__ import annotations

from fastapi import APIRouter

from src.apps.site_config.schemas import PublicSiteConfigRead
from src.apps.site_config.services import get_public_site_config
from src.core.deps import DBSession
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("/public", response_model=ApiResponse[PublicSiteConfigRead])
async def get_public_site_config_endpoint(
    db: DBSession,
) -> ApiResponse[PublicSiteConfigRead]:
    return success(await get_public_site_config(db))
