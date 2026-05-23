"""HTTP routes for category APIs (public list + admin CRUD)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.apps.category.schemas import (
    CategoryCreate,
    CategoryDetail,
    CategoryRead,
    CategoryUpdate,
)
from src.apps.category.services import (
    create_category,
    delete_category,
    get_category,
    get_category_detail,
    list_categories,
    list_categories_with_usage,
    update_category,
)
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("", response_model=ApiResponse[list[CategoryRead]])
async def list_categories_endpoint(
    db: DBSession,
    category_type: str | None = Query(None, alias="type"),
) -> ApiResponse[list[CategoryRead]]:
    items = await list_categories(db, category_type=category_type)
    return success(items)


@router.get("/admin", response_model=ApiResponse[list[CategoryDetail]])
async def list_categories_admin_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.CATEGORY_READ))],
    category_type: str | None = Query(None, alias="type"),
) -> ApiResponse[list[CategoryDetail]]:
    details = await list_categories_with_usage(db, category_type=category_type)
    return success(details)


@router.post("", response_model=ApiResponse[CategoryDetail])
async def create_category_endpoint(
    payload: CategoryCreate,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.CATEGORY_CREATE))],
) -> ApiResponse[CategoryDetail]:
    detail = await create_category(db, payload)
    return success(detail)


@router.get("/{category_id}", response_model=ApiResponse[CategoryDetail])
async def get_category_endpoint(
    category_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.CATEGORY_READ))],
) -> ApiResponse[CategoryDetail]:
    detail = await get_category_detail(db, category_id)
    return success(detail)


@router.patch("/{category_id}", response_model=ApiResponse[CategoryDetail])
async def update_category_endpoint(
    category_id: int,
    payload: CategoryUpdate,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.CATEGORY_UPDATE))],
) -> ApiResponse[CategoryDetail]:
    category = await get_category(db, category_id)
    detail = await update_category(db, category, payload)
    return success(detail)


@router.delete("/{category_id}", response_model=ApiResponse[None])
async def delete_category_endpoint(
    category_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.CATEGORY_DELETE))],
) -> ApiResponse[None]:
    category = await get_category(db, category_id)
    await delete_category(db, category)
    return success(None)
