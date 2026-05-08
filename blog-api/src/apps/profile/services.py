"""Business logic and serialization helpers for the public profile API.

`Profile` is a singleton — the application layer constrains it to id=1.
Eager loading is configured on the model (`lazy="selectin"` for contacts
and tag_associations, `lazy="joined"` for the underlying tag), so a plain
`select(Profile)` is enough.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.profile.models import Profile
from src.apps.profile.schemas import (
    ProfileContactRead,
    ProfileRead,
    ProfileTagRead,
)

PROFILE_SINGLETON_ID = 1


async def get_public_profile(db: AsyncSession) -> Profile | None:
    stmt = select(Profile).where(Profile.id == PROFILE_SINGLETON_ID)
    return (await db.execute(stmt)).scalar_one_or_none()


def to_profile_read(profile: Profile) -> ProfileRead:
    # Sort defensively: the relationship's `order_by` only kicks in on a
    # fresh SELECT. After an in-session insert the cached collection is
    # ordered by insertion, not by `sort`.
    contacts = [
        ProfileContactRead(
            id=contact.id,
            platform_key=contact.platform_key,
            label=contact.label,
            icon=contact.icon,
            url=contact.url,
            sort=contact.sort,
        )
        for contact in sorted(profile.contacts, key=lambda c: c.sort)
    ]
    tags = [
        ProfileTagRead(
            id=assoc.tag.id,
            name=assoc.tag.name,
            slug=assoc.tag.slug,
            color=assoc.tag.color,
            sort=assoc.sort,
        )
        for assoc in sorted(profile.tag_associations, key=lambda a: a.sort)
    ]
    return ProfileRead(
        id=profile.id,
        nickname=profile.nickname,
        avatar=profile.avatar,
        signature=profile.signature,
        bio=profile.bio,
        location=profile.location,
        mbti=profile.mbti,
        job=profile.job,
        contacts=contacts,
        tags=tags,
    )
