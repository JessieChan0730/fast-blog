"""HTTP routes for the shared tag table."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.apps.tag.schemas import TagCreate, TagDetail, TagRead, TagUpdate
from src.apps.tag.services import (
    create_tag,
    delete_tag,
    get_tag,
    get_tag_detail,
    list_tags,
    list_tags_with_usage,
    update_tag,
)
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import CurrentUser, DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("", response_model=ApiResponse[list[TagRead]])
async def list_tags_endpoint(
    db: DBSession,
    _: CurrentUser,
) -> ApiResponse[list[TagRead]]:
    tags = await list_tags(db)
    return success([TagRead.model_validate(t) for t in tags])


@router.get("/admin", response_model=ApiResponse[list[TagDetail]])
async def list_tags_admin_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.TAG_READ))],
) -> ApiResponse[list[TagDetail]]:
    details = await list_tags_with_usage(db)
    return success(details)


@router.post("", response_model=ApiResponse[TagDetail])
async def create_tag_endpoint(
    payload: TagCreate,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.TAG_CREATE))],
) -> ApiResponse[TagDetail]:
    detail = await create_tag(db, payload)
    return success(detail)


@router.get("/{tag_id}", response_model=ApiResponse[TagDetail])
async def get_tag_endpoint(
    tag_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.TAG_READ))],
) -> ApiResponse[TagDetail]:
    detail = await get_tag_detail(db, tag_id)
    return success(detail)


@router.patch("/{tag_id}", response_model=ApiResponse[TagDetail])
async def update_tag_endpoint(
    tag_id: int,
    payload: TagUpdate,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.TAG_UPDATE))],
) -> ApiResponse[TagDetail]:
    tag = await get_tag(db, tag_id)
    detail = await update_tag(db, tag, payload)
    return success(detail)


@router.delete("/{tag_id}", response_model=ApiResponse[None])
async def delete_tag_endpoint(
    tag_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.TAG_DELETE))],
    force: bool = Query(default=False),
) -> ApiResponse[None]:
    tag = await get_tag(db, tag_id)
    await delete_tag(db, tag, force=force)
    return success(None)
