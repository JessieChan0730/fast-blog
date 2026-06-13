"""Business logic and serialization helpers for the public profile API.

`Profile` is a singleton — the application layer constrains it to id=1.
Eager loading is configured on the model (`lazy="selectin"` for contacts
and tag_associations, `lazy="joined"` for the underlying tag), so a plain
`select(Profile)` is enough.
"""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.profile.models import Profile, ProfileContact, ProfileTag
from src.apps.profile.schemas import (
    ProfileContactRead,
    ProfileRead,
    ProfileTagRead,
    ProfileUpdate,
)
from src.apps.tag.models import Tag

PROFILE_SINGLETON_ID = 1

PROFILE_SCALAR_FIELDS = (
    "nickname",
    "avatar",
    "signature",
    "bio",
    "location",
    "mbti",
    "job",
)


async def get_public_profile(db: AsyncSession) -> Profile | None:
    stmt = select(Profile).where(Profile.id == PROFILE_SINGLETON_ID)
    return (await db.execute(stmt)).scalar_one_or_none()


async def create_profile(db: AsyncSession, payload: ProfileUpdate) -> Profile:
    """Create the profile singleton from the CMS editor's save payload."""

    values = payload.model_dump(exclude_unset=True, by_alias=False)
    nickname = values.get("nickname")
    if not nickname:
        raise HTTPException(
            status_code=400,
            detail="Profile nickname is required",
        )

    profile = Profile(id=PROFILE_SINGLETON_ID, nickname=nickname)
    db.add(profile)
    return await update_profile(db, profile, payload)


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


async def update_profile(db: AsyncSession, profile: Profile, payload: ProfileUpdate) -> Profile:
    """Apply a partial update to the profile singleton.

    Scalar fields follow PATCH semantics (only fields the client
    explicitly set are touched). Relationships are replace-or-leave:
    pass a list to overwrite the whole collection, omit the key to
    leave it alone. `cascade="all, delete-orphan"` on the model wipes
    the old rows when we reassign the Python list.
    """

    values = payload.model_dump(exclude_unset=True, by_alias=False)

    for field in PROFILE_SCALAR_FIELDS:
        if field in values:
            setattr(profile, field, values[field])

    if "contacts" in values:
        contacts_input = values["contacts"] or []
        profile.contacts = [
            ProfileContact(
                platform_key=item["platform_key"],
                label=item.get("label"),
                icon=item.get("icon"),
                url=item["url"],
                sort=item.get("sort", 0),
            )
            for item in contacts_input
        ]

    if "tag_ids" in values:
        tag_ids = values["tag_ids"] or []
        if tag_ids:
            existing_ids = set(
                (await db.execute(select(Tag.id).where(Tag.id.in_(tag_ids)))).scalars().all()
            )
            missing = [tid for tid in tag_ids if tid not in existing_ids]
            if missing:
                raise HTTPException(
                    status_code=400,
                    detail=f"Tag not found: {missing}",
                )
        # Array order becomes the sort order — the UI rearranges tags
        # purely by reordering the list it sends back.
        profile.tag_associations = [
            ProfileTag(tag_id=tid, sort=idx) for idx, tid in enumerate(tag_ids)
        ]

    await db.commit()

    # Re-query so the cascaded deletions and freshly-inserted rows
    # (with their generated ids) are visible to the caller.
    refreshed = await get_public_profile(db)
    assert refreshed is not None
    return refreshed
