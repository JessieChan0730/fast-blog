"""HTTP routes for friend-link APIs (public + admin)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, status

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
from src.apps.operation_log import services as log_services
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
    request: Request,
    db: DBSession,
    payload: FriendLinkApply,
) -> ApiResponse[FriendLinkApplyResult]:
    friend_link = await create_friend_link_application(db, payload)
    await log_services.audit_operation(
        db,
        user_id=None,
        module="friend_link",
        action="create",
        target_type="friend_link",
        target_id=friend_link.id,
        detail={"name": friend_link.name, "url": friend_link.url, "source": "public_apply"},
        ip=log_services.get_client_ip(request),
    )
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
    request: Request,
    db: DBSession,
    background: BackgroundTasks,
    current_user: Annotated[User, Depends(require_permission(Permissions.FRIEND_LINK_UPDATE))],
) -> ApiResponse[FriendLinkAdminItem]:
    friend_link = await get_friend_link(db, friend_link_id)
    friend_link = await review_friend_link(db, friend_link, payload, background)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="friend_link",
        action="update",
        target_type="friend_link",
        target_id=friend_link_id,
        detail={"status": payload.status, "name": friend_link.name},
        ip=log_services.get_client_ip(request),
    )
    return success(to_friend_link_admin_item(friend_link))


@router.delete("/{friend_link_id}", response_model=ApiResponse[None])
async def delete_friend_link_endpoint(
    friend_link_id: int,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.FRIEND_LINK_DELETE))],
) -> ApiResponse[None]:
    friend_link = await get_friend_link(db, friend_link_id)
    detail = {"name": friend_link.name, "url": friend_link.url}
    await delete_friend_link(db, friend_link)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="friend_link",
        action="delete",
        target_type="friend_link",
        target_id=friend_link_id,
        detail=detail,
        ip=log_services.get_client_ip(request),
    )
    return success(None)
