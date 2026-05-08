"""Business logic and serialization helpers for public friend-link APIs."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.friend_link.models import FriendLink
from src.apps.friend_link.schemas import FriendLinkApply, FriendLinkRead
from src.core.constants import FriendLinkStatus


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


async def create_friend_link_application(
    db: AsyncSession, payload: FriendLinkApply
) -> FriendLink:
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
