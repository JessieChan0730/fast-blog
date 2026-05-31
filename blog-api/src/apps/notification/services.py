"""Service layer for the notification app.

Routes stay thin: they own permission/auth checks, then delegate the
query and mutation work here.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.notification.models import Notification
from src.apps.operation_log.services import audit_operation


async def create_notification(
    db: AsyncSession,
    *,
    recipient_id: int,
    type: str,
    title: str,
    content: str | None = None,
    commit: bool = True,
) -> Notification:
    """Insert a notification. `commit=False` lets the caller batch
    several inserts in a single transaction (used by the password-reset
    flow when fanning out to multiple super_users)."""
    notification = Notification(
        recipient_id=recipient_id,
        type=type,
        title=title,
        content=content,
        read=False,
    )
    db.add(notification)
    if commit:
        await db.commit()
        await db.refresh(notification)
    return notification


async def list_for_user(
    db: AsyncSession,
    *,
    user_id: int,
    page: int = 1,
    size: int = 20,
    unread_only: bool = False,
) -> tuple[list[Notification], int]:
    page = max(page, 1)
    size = max(min(size, 100), 1)

    base = select(Notification).where(Notification.recipient_id == user_id)
    if unread_only:
        base = base.where(Notification.read.is_(False))

    count_stmt = select(func.count()).select_from(base.order_by(None).subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = base.order_by(Notification.id.desc()).offset((page - 1) * size).limit(size)
    items = list((await db.execute(stmt)).scalars().all())
    return items, total


async def get_for_user(
    db: AsyncSession, *, notification_id: int, user_id: int
) -> Notification | None:
    stmt = select(Notification).where(
        Notification.id == notification_id,
        Notification.recipient_id == user_id,
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def mark_read(db: AsyncSession, notification: Notification) -> Notification:
    if not notification.read:
        notification.read = True
        await db.commit()
        await db.refresh(notification)
    return notification


async def mark_all_read(db: AsyncSession, *, user_id: int) -> int:
    """Flip every unread notification for `user_id` to read.
    Returns the number of rows touched."""
    stmt = select(Notification).where(
        Notification.recipient_id == user_id,
        Notification.read.is_(False),
    )
    rows = list((await db.execute(stmt)).scalars().all())
    for row in rows:
        row.read = True
    if rows:
        await db.commit()
    return len(rows)


async def delete_notification(
    db: AsyncSession,
    notification: Notification,
    *,
    actor_id: int,
    ip: str | None = None,
) -> None:
    await db.delete(notification)
    await audit_operation(
        db,
        user_id=actor_id,
        module="notification",
        action="delete",
        target_type="notification",
        target_id=str(notification.id),
        detail={
            "recipient_id": notification.recipient_id,
            "type": notification.type,
            "title": notification.title,
            "read": notification.read,
        },
        ip=ip,
        commit=False,
    )
    await db.commit()


async def unread_count(db: AsyncSession, *, user_id: int) -> int:
    stmt = select(func.count(Notification.id)).where(
        Notification.recipient_id == user_id,
        Notification.read.is_(False),
    )
    return int((await db.execute(stmt)).scalar_one())
