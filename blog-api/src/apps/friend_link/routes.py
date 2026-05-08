"""HTTP routes for public friend-link APIs."""

from __future__ import annotations

from fastapi import APIRouter, status

from src.apps.friend_link.schemas import (
    FriendLinkApply,
    FriendLinkApplyResult,
    FriendLinkRead,
)
from src.apps.friend_link.services import (
    create_friend_link_application,
    list_public_friend_links,
    to_friend_link_read,
)
from src.core.deps import DBSession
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
