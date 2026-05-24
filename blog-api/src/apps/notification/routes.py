"""HTTP routes for the notification app.

Every endpoint scopes to `current_user.id` server-side so a user can
only ever see their own notifications regardless of what id they pass
in path params. RBAC decides whether the user may read or delete
notifications at all.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from src.apps.notification import services
from src.apps.notification.schemas import (
    NotificationRead,
    PaginatedNotifications,
    UnreadCountResponse,
)
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import DBSession, require_permission
from src.core.schemas import ApiResponse, success

notification_router = APIRouter()
NotificationReader = Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_READ))]
NotificationDeleter = Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_DELETE))]


@notification_router.get("", response_model=ApiResponse[PaginatedNotifications])
async def list_notifications_endpoint(
    db: DBSession,
    current_user: NotificationReader,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    unread_only: bool = Query(False),
) -> ApiResponse[PaginatedNotifications]:
    items, total = await services.list_for_user(
        db, user_id=current_user.id, page=page, size=size, unread_only=unread_only
    )
    return success(
        PaginatedNotifications(
            total=total,
            page=page,
            size=size,
            items=[NotificationRead.model_validate(n) for n in items],
        )
    )


@notification_router.get("/unread-count", response_model=ApiResponse[UnreadCountResponse])
async def unread_count_endpoint(
    db: DBSession,
    current_user: NotificationReader,
) -> ApiResponse[UnreadCountResponse]:
    count = await services.unread_count(db, user_id=current_user.id)
    return success(UnreadCountResponse(unread=count))


@notification_router.patch("/{notification_id}/read", response_model=ApiResponse[NotificationRead])
async def mark_read_endpoint(
    notification_id: int,
    db: DBSession,
    current_user: NotificationReader,
) -> ApiResponse[NotificationRead]:
    notification = await services.get_for_user(
        db, notification_id=notification_id, user_id=current_user.id
    )
    if notification is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    notification = await services.mark_read(db, notification)
    return success(NotificationRead.model_validate(notification))


@notification_router.post("/read-all", response_model=ApiResponse[UnreadCountResponse])
async def mark_all_read_endpoint(
    db: DBSession,
    current_user: NotificationReader,
) -> ApiResponse[UnreadCountResponse]:
    await services.mark_all_read(db, user_id=current_user.id)
    return success(UnreadCountResponse(unread=0))


@notification_router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification_endpoint(
    notification_id: int,
    request: Request,
    db: DBSession,
    current_user: NotificationDeleter,
) -> None:
    notification = await services.get_for_user(
        db, notification_id=notification_id, user_id=current_user.id
    )
    if notification is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    await services.delete_notification(
        db,
        notification,
        actor_id=current_user.id,
        ip=request.client.host if request.client else None,
    )
