"""HTTP routes for CMS backend menu routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from src.apps.cms_menu import services
from src.apps.cms_menu.schemas import CmsMenuRead, CmsMenuUpdate, CmsRouteRead
from src.apps.operation_log import services as log_services
from src.apps.user import services as user_services
from src.apps.user.models import User
from src.apps.user.schemas import PermissionRead
from src.core.constants import Permissions
from src.core.deps import CurrentUser, DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get(
    "/my",
    response_model=ApiResponse[list[CmsRouteRead]],
    response_model_exclude_none=True,
)
async def list_my_cms_menus_endpoint(
    db: DBSession,
    current_user: CurrentUser,
) -> ApiResponse[list[CmsRouteRead]]:
    return success(await services.list_my_routes(db, current_user))


@router.get("", response_model=ApiResponse[list[CmsMenuRead]])
async def list_cms_menus_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.CMS_MENU_READ))],
) -> ApiResponse[list[CmsMenuRead]]:
    return success(await services.list_menu_tree(db))


@router.get("/permission-options", response_model=ApiResponse[list[PermissionRead]])
async def list_cms_menu_permission_options_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.CMS_MENU_READ))],
) -> ApiResponse[list[PermissionRead]]:
    return success(await user_services.list_permissions(db))


@router.patch("/{menu_id}", response_model=ApiResponse[CmsMenuRead])
async def update_cms_menu_endpoint(
    menu_id: int,
    payload: CmsMenuUpdate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.CMS_MENU_UPDATE))],
) -> ApiResponse[CmsMenuRead]:
    menu = await services.get_menu_by_id(db, menu_id)
    if menu is None:
        raise HTTPException(status_code=404, detail="CMS menu not found")
    updated = await services.update_menu(db, menu, payload)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="cms_menu",
        action="update",
        target_type="cms_menu",
        target_id=menu_id,
        detail={"changes": payload.model_dump(exclude_unset=True), "name": updated.name},
        ip=log_services.get_client_ip(request),
    )
    return success(updated)
