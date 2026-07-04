"""HTTP routes for CMS backend menu routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.apps.cms_menu import services
from src.apps.cms_menu.schemas import CmsMenuCreate, CmsMenuRead, CmsMenuUpdate, CmsRouteRead
from src.apps.operation_log import services as log_services
from src.apps.user import services as user_services
from src.apps.user.models import User
from src.apps.user.schemas import PermissionRead
from src.core.constants import Permissions
from src.core.deps import CurrentUser, DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()


def _raise_menu_write_error(exc: services.CmsMenuError) -> None:
    if isinstance(exc, services.CmsMenuConflictError | services.CmsMenuProtectedError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, services.CmsMenuNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, services.CmsMenuValidationError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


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


@router.post("", response_model=ApiResponse[CmsMenuRead], status_code=status.HTTP_201_CREATED)
async def create_cms_menu_endpoint(
    payload: CmsMenuCreate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.CMS_MENU_CREATE))],
) -> ApiResponse[CmsMenuRead]:
    try:
        item = await services.create_menu(db, payload)
    except services.CmsMenuError as exc:
        _raise_menu_write_error(exc)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="cms_menu",
        action="create",
        target_type="cms_menu",
        target_id=item.id,
        detail={"name": item.name, "path": item.path},
        ip=log_services.get_client_ip(request),
    )
    return success(item)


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
    try:
        updated = await services.update_menu(db, menu, payload)
    except services.CmsMenuError as exc:
        _raise_menu_write_error(exc)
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


@router.delete("/{menu_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cms_menu_endpoint(
    menu_id: int,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.CMS_MENU_DELETE))],
) -> None:
    menu = await services.get_menu_by_id(db, menu_id)
    if menu is None:
        raise HTTPException(status_code=404, detail="CMS menu not found")
    detail = {"name": menu.name, "path": menu.path}
    try:
        await services.delete_menu(db, menu)
    except services.CmsMenuError as exc:
        _raise_menu_write_error(exc)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="cms_menu",
        action="delete",
        target_type="cms_menu",
        target_id=menu_id,
        detail=detail,
        ip=log_services.get_client_ip(request),
    )
