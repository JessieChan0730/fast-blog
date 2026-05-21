"""HTTP routes for CMS backend menu routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from src.apps.cms_menu import services
from src.apps.cms_menu.schemas import CmsMenuRead, CmsMenuUpdate, CmsRouteRead
from src.apps.user import services as user_services
from src.apps.user.models import User
from src.apps.user.schemas import PermissionRead
from src.core.constants import Permissions
from src.core.deps import CurrentUser, DBSession, require_permission

router = APIRouter()


@router.get("/my", response_model=list[CmsRouteRead], response_model_exclude_none=True)
async def list_my_cms_menus_endpoint(
    db: DBSession,
    current_user: CurrentUser,
) -> list[CmsRouteRead]:
    return await services.list_my_routes(db, current_user)


@router.get("", response_model=list[CmsMenuRead])
async def list_cms_menus_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.CMS_MENU_READ))],
) -> list[CmsMenuRead]:
    return await services.list_menu_tree(db)


@router.get("/permission-options", response_model=list[PermissionRead])
async def list_cms_menu_permission_options_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.CMS_MENU_READ))],
) -> list[PermissionRead]:
    return await user_services.list_permissions(db)


@router.patch("/{menu_id}", response_model=CmsMenuRead)
async def update_cms_menu_endpoint(
    menu_id: int,
    payload: CmsMenuUpdate,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.CMS_MENU_UPDATE))],
) -> CmsMenuRead:
    menu = await services.get_menu_by_id(db, menu_id)
    if menu is None:
        raise HTTPException(status_code=404, detail="CMS menu not found")
    return await services.update_menu(db, menu, payload)
