"""Business logic and serialization helpers for public friend-link APIs."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.friend_link.models import FriendLink
from src.apps.friend_link.schemas import (
    FriendLinkAdminItem,
    FriendLinkApply,
    FriendLinkRead,
    FriendLinkReview,
)
from src.core.constants import FriendLinkStatus
from src.core.email import send_friend_link_rejection_email
from src.core.i18n import get_email_locale


async def list_public_friend_links(db: AsyncSession) -> list[FriendLink]:
    stmt = (
        select(FriendLink)
        .where(FriendLink.status == FriendLinkStatus.APPROVED)
        .order_by(
            FriendLink.sort.asc(),
            FriendLink.created_at.desc(),
            FriendLink.id.desc(),
        )
    )
    return list((await db.execute(stmt)).scalars().all())


async def create_friend_link_application(db: AsyncSession, payload: FriendLinkApply) -> FriendLink:
    friend_link = FriendLink(
        name=payload.name,
        url=payload.url,
        avatar=payload.avatar,
        description=payload.description,
        email=str(payload.email) if payload.email is not None else None,
        status=FriendLinkStatus.PENDING,
    )
    db.add(friend_link)
    await db.commit()
    await db.refresh(friend_link)
    return friend_link


def to_friend_link_read(friend_link: FriendLink) -> FriendLinkRead:
    return FriendLinkRead(
        id=friend_link.id,
        name=friend_link.name,
        url=friend_link.url,
        avatar=friend_link.avatar,
        description=friend_link.description,
        approved=friend_link.status == FriendLinkStatus.APPROVED,
        created_at=friend_link.created_at,
    )


_ALLOWED_FILTER_STATUSES = {
    FriendLinkStatus.PENDING,
    FriendLinkStatus.APPROVED,
    FriendLinkStatus.REJECTED,
}


async def list_admin_friend_links(
    db: AsyncSession,
    *,
    status: str | None = None,
    q: str | None = None,
) -> list[FriendLink]:
    stmt = select(FriendLink)
    if status:
        if status not in _ALLOWED_FILTER_STATUSES:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
        stmt = stmt.where(FriendLink.status == status)
    if q:
        pattern = f"%{q.strip()}%"
        if pattern != "%%":
            stmt = stmt.where(or_(FriendLink.name.ilike(pattern), FriendLink.url.ilike(pattern)))
    stmt = stmt.order_by(FriendLink.created_at.desc(), FriendLink.id.desc())
    return list((await db.execute(stmt)).scalars().all())


async def get_friend_link(db: AsyncSession, friend_link_id: int) -> FriendLink:
    friend_link = await db.get(FriendLink, friend_link_id)
    if friend_link is None:
        raise HTTPException(status_code=404, detail="Friend link not found")
    return friend_link


async def review_friend_link(
    db: AsyncSession,
    friend_link: FriendLink,
    payload: FriendLinkReview,
    background: BackgroundTasks,
) -> FriendLink:
    if payload.status == FriendLinkStatus.REJECTED and not payload.reject_reason:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="reject_reason is required when rejecting a friend link",
        )

    friend_link.status = payload.status
    friend_link.reject_reason = (
        payload.reject_reason if payload.status == FriendLinkStatus.REJECTED else None
    )
    friend_link.reviewed_at = datetime.now(UTC).replace(tzinfo=None)
    await db.commit()
    await db.refresh(friend_link)

    if payload.status == FriendLinkStatus.REJECTED and friend_link.email and payload.reject_reason:
        email_locale = get_email_locale()
        background.add_task(
            send_friend_link_rejection_email,
            to=friend_link.email,
            applicant_name=friend_link.name,
            site_url=friend_link.url,
            reason=payload.reject_reason,
            locale=email_locale,
        )

    return friend_link


async def delete_friend_link(db: AsyncSession, friend_link: FriendLink) -> None:
    await db.delete(friend_link)
    await db.commit()


def to_friend_link_admin_item(friend_link: FriendLink) -> FriendLinkAdminItem:
    return FriendLinkAdminItem.model_validate(friend_link)
