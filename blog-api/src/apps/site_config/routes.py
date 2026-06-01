"""HTTP routes for site-config APIs."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from src.apps.operation_log import services as log_services
from src.apps.site_config.schemas import (
    PublicSiteConfigRead,
    SiteConfigBatchUpdate,
    SiteConfigItemRead,
)
from src.apps.site_config.services import (
    get_public_site_config,
    list_site_configs,
    update_site_configs,
)
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("/public", response_model=ApiResponse[PublicSiteConfigRead])
async def get_public_site_config_endpoint(
    db: DBSession,
) -> ApiResponse[PublicSiteConfigRead]:
    return success(await get_public_site_config(db))


@router.get("", response_model=ApiResponse[list[SiteConfigItemRead]])
async def list_site_configs_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.SITE_CONFIG_READ))],
) -> ApiResponse[list[SiteConfigItemRead]]:
    return success(await list_site_configs(db))


@router.patch("", response_model=ApiResponse[list[SiteConfigItemRead]])
async def update_site_configs_endpoint(
    payload: SiteConfigBatchUpdate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.SITE_CONFIG_UPDATE))],
) -> ApiResponse[list[SiteConfigItemRead]]:
    items = await update_site_configs(db, payload)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="site_config",
        action="update",
        target_type="site_config",
        detail={"keys": [item.config_key for item in payload.items]},
        ip=log_services.get_client_ip(request),
    )
    return success(items)
