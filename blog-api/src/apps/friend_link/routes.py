"""HTTP routes for friend-link APIs (public + admin)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status

from src.apps.friend_link.schemas import (
    FriendLinkAdminItem,
    FriendLinkApply,
    FriendLinkApplyResult,
    FriendLinkRead,
    FriendLinkReview,
)
from src.apps.friend_link.services import (
    create_friend_link_application,
    delete_friend_link,
    get_friend_link,
    list_admin_friend_links,
    list_public_friend_links,
    review_friend_link,
    to_friend_link_admin_item,
    to_friend_link_read,
)
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("", response_model=ApiResponse[list[FriendLinkRead]])
async def list_friend_links_endpoint(
    db: DBSession,
) -> ApiResponse[list[FriendLinkRead]]:
    items = await list_public_friend_links(db)
    return success([to_friend_link_read(item) for item in items])


@router.post(
    "/apply",
    response_model=ApiResponse[FriendLinkApplyResult],
    status_code=status.HTTP_201_CREATED,
)
async def apply_friend_link_endpoint(
    db: DBSession,
    payload: FriendLinkApply,
) -> ApiResponse[FriendLinkApplyResult]:
    friend_link = await create_friend_link_application(db, payload)
    return success(FriendLinkApplyResult(id=friend_link.id))


@router.get("/admin", response_model=ApiResponse[list[FriendLinkAdminItem]])
async def list_admin_friend_links_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.FRIEND_LINK_READ))],
    status: str | None = Query(default=None),
    q: str | None = Query(default=None),
) -> ApiResponse[list[FriendLinkAdminItem]]:
    items = await list_admin_friend_links(db, status=status, q=q)
    return success([to_friend_link_admin_item(item) for item in items])


@router.get("/{friend_link_id}", response_model=ApiResponse[FriendLinkAdminItem])
async def get_admin_friend_link_endpoint(
    friend_link_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.FRIEND_LINK_READ))],
) -> ApiResponse[FriendLinkAdminItem]:
    friend_link = await get_friend_link(db, friend_link_id)
    return success(to_friend_link_admin_item(friend_link))


@router.patch(
    "/{friend_link_id}/review",
    response_model=ApiResponse[FriendLinkAdminItem],
)
async def review_friend_link_endpoint(
    friend_link_id: int,
    payload: FriendLinkReview,
    db: DBSession,
    background: BackgroundTasks,
    _: Annotated[User, Depends(require_permission(Permissions.FRIEND_LINK_UPDATE))],
) -> ApiResponse[FriendLinkAdminItem]:
    friend_link = await get_friend_link(db, friend_link_id)
    friend_link = await review_friend_link(db, friend_link, payload, background)
    return success(to_friend_link_admin_item(friend_link))


@router.delete("/{friend_link_id}", response_model=ApiResponse[None])
async def delete_friend_link_endpoint(
    friend_link_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.FRIEND_LINK_DELETE))],
) -> ApiResponse[None]:
    friend_link = await get_friend_link(db, friend_link_id)
    await delete_friend_link(db, friend_link)
    return success(None)
