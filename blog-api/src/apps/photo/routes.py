"""HTTP routes for photo APIs (public + admin)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from src.apps.operation_log import services as log_services
from src.apps.photo.schemas import (
    PaginatedPhotos,
    PaginatedPhotosAdmin,
    PhotoAdminItem,
    PhotoCreate,
    PhotoUpdate,
)
from src.apps.photo.services import (
    create_photo,
    get_photo,
    list_admin_photos,
    list_photos,
    soft_delete_photo,
    to_photo_admin_item,
    to_photo_read,
    update_photo,
)
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("", response_model=ApiResponse[PaginatedPhotos])
async def list_photos_endpoint(
    db: DBSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, alias="pageSize", ge=1, le=100),
    category_id: int | None = Query(None, alias="categoryId"),
) -> ApiResponse[PaginatedPhotos]:
    items, total = await list_photos(
        db,
        page=page,
        page_size=page_size,
        category_id=category_id,
    )
    return success(
        PaginatedPhotos(
            list=[to_photo_read(photo) for photo in items],
            total=total,
            page=page,
            page_size=page_size,
            has_more=page * page_size < total,
        )
    )


@router.get("/admin", response_model=ApiResponse[PaginatedPhotosAdmin])
async def list_admin_photos_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.PHOTO_READ))],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, alias="pageSize", ge=1, le=100),
    category_id: int | None = Query(None, alias="categoryId"),
    q: str | None = Query(None),
    is_visible: bool | None = Query(None, alias="isVisible"),
) -> ApiResponse[PaginatedPhotosAdmin]:
    items, total = await list_admin_photos(
        db,
        page=page,
        page_size=page_size,
        category_id=category_id,
        q=q,
        is_visible=is_visible,
    )
    return success(
        PaginatedPhotosAdmin(
            list=[to_photo_admin_item(photo) for photo in items],
            total=total,
            page=page,
            page_size=page_size,
            has_more=page * page_size < total,
        )
    )


@router.post("", response_model=ApiResponse[PhotoAdminItem])
async def create_photo_endpoint(
    payload: PhotoCreate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.PHOTO_CREATE))],
) -> ApiResponse[PhotoAdminItem]:
    item = await create_photo(db, payload)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="photo",
        action="create",
        target_type="photo",
        target_id=item.id,
        detail={"title": item.title, "is_visible": item.is_visible},
        ip=log_services.get_client_ip(request),
    )
    return success(item)


@router.get("/{photo_id}", response_model=ApiResponse[PhotoAdminItem])
async def get_photo_endpoint(
    photo_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.PHOTO_READ))],
) -> ApiResponse[PhotoAdminItem]:
    photo = await get_photo(db, photo_id)
    return success(to_photo_admin_item(photo))


@router.patch("/{photo_id}", response_model=ApiResponse[PhotoAdminItem])
async def update_photo_endpoint(
    photo_id: int,
    payload: PhotoUpdate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.PHOTO_UPDATE))],
) -> ApiResponse[PhotoAdminItem]:
    photo = await get_photo(db, photo_id)
    item = await update_photo(db, photo, payload)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="photo",
        action="update",
        target_type="photo",
        target_id=photo_id,
        detail={"changes": payload.model_dump(exclude_unset=True), "title": item.title},
        ip=log_services.get_client_ip(request),
    )
    return success(item)


@router.delete("/{photo_id}", response_model=ApiResponse[None])
async def delete_photo_endpoint(
    photo_id: int,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.PHOTO_DELETE))],
) -> ApiResponse[None]:
    photo = await get_photo(db, photo_id)
    title = photo.title
    await soft_delete_photo(db, photo)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="photo",
        action="delete",
        target_type="photo",
        target_id=photo_id,
        detail={"title": title},
        ip=log_services.get_client_ip(request),
    )
    return success(None)
