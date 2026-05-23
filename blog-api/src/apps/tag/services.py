"""Business logic for the shared tag table."""

from __future__ import annotations

import hashlib
import re

from fastapi import HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.blog.models import blog_tag
from src.apps.photo.models import photo_tag
from src.apps.profile.models import ProfileTag
from src.apps.tag.models import Tag
from src.apps.tag.schemas import TagCreate, TagDetail, TagUpdate, TagUsage


def _slug_base(name: str) -> str:
    slug = name.strip().casefold()
    slug = re.sub(r"\s+", "-", slug)
    slug = re.sub(r"[^a-z0-9_-]+", "", slug)
    slug = re.sub(r"-{2,}", "-", slug).strip("-_")
    return slug


async def _unique_tag_slug(db: AsyncSession, name: str, *, exclude_id: int | None = None) -> str:
    base = _slug_base(name)
    if not base:
        base = f"tag-{hashlib.sha1(name.encode('utf-8')).hexdigest()[:8]}"

    slug = base
    suffix = 1
    while True:
        stmt = select(Tag.id).where(Tag.slug == slug)
        if exclude_id is not None:
            stmt = stmt.where(Tag.id != exclude_id)
        if (await db.execute(stmt)).scalar_one_or_none() is None:
            return slug
        suffix += 1
        slug = f"{base}-{suffix}"


async def list_tags(db: AsyncSession) -> list[Tag]:
    stmt = select(Tag).order_by(Tag.name.asc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_tag(db: AsyncSession, tag_id: int) -> Tag:
    tag = await db.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag not found")
    return tag


async def _usage_counts(db: AsyncSession, tag_ids: list[int]) -> dict[int, TagUsage]:
    if not tag_ids:
        return {}

    blog_counts = dict(
        (
            await db.execute(
                select(blog_tag.c.tag_id, func.count())
                .where(blog_tag.c.tag_id.in_(tag_ids))
                .group_by(blog_tag.c.tag_id)
            )
        ).all()
    )
    photo_counts = dict(
        (
            await db.execute(
                select(photo_tag.c.tag_id, func.count())
                .where(photo_tag.c.tag_id.in_(tag_ids))
                .group_by(photo_tag.c.tag_id)
            )
        ).all()
    )
    profile_counts = dict(
        (
            await db.execute(
                select(ProfileTag.tag_id, func.count())
                .where(ProfileTag.tag_id.in_(tag_ids))
                .group_by(ProfileTag.tag_id)
            )
        ).all()
    )

    result: dict[int, TagUsage] = {}
    for tag_id in tag_ids:
        b = int(blog_counts.get(tag_id, 0))
        p = int(photo_counts.get(tag_id, 0))
        pr = int(profile_counts.get(tag_id, 0))
        result[tag_id] = TagUsage(blogs=b, photos=p, profiles=pr, total=b + p + pr)
    return result


async def get_tag_usage(db: AsyncSession, tag_id: int) -> TagUsage:
    return (await _usage_counts(db, [tag_id])).get(tag_id, TagUsage())


def _to_detail(tag: Tag, usage: TagUsage) -> TagDetail:
    return TagDetail(
        id=tag.id,
        name=tag.name,
        slug=tag.slug,
        color=tag.color,
        created_at=tag.created_at,
        usage=usage,
    )


async def list_tags_with_usage(db: AsyncSession) -> list[TagDetail]:
    tags = await list_tags(db)
    usage_map = await _usage_counts(db, [t.id for t in tags])
    return [_to_detail(t, usage_map.get(t.id, TagUsage())) for t in tags]


async def get_tag_detail(db: AsyncSession, tag_id: int) -> TagDetail:
    tag = await get_tag(db, tag_id)
    usage = await get_tag_usage(db, tag_id)
    return _to_detail(tag, usage)


async def _ensure_name_unique(
    db: AsyncSession, name: str, *, exclude_id: int | None = None
) -> None:
    stmt = select(Tag.id).where(Tag.name == name)
    if exclude_id is not None:
        stmt = stmt.where(Tag.id != exclude_id)
    if (await db.execute(stmt)).scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=f"Tag name already exists: {name}"
        )


async def _ensure_slug_unique(
    db: AsyncSession, slug: str, *, exclude_id: int | None = None
) -> None:
    stmt = select(Tag.id).where(Tag.slug == slug)
    if exclude_id is not None:
        stmt = stmt.where(Tag.id != exclude_id)
    if (await db.execute(stmt)).scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=f"Tag slug already exists: {slug}"
        )


async def create_tag(db: AsyncSession, payload: TagCreate) -> TagDetail:
    name = payload.name.strip()
    if not name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Tag name must not be empty"
        )
    await _ensure_name_unique(db, name)

    raw_slug = (payload.slug or "").strip()
    if raw_slug:
        normalized = _slug_base(raw_slug)
        if not normalized:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid slug"
            )
        await _ensure_slug_unique(db, normalized)
        slug = normalized
    else:
        slug = await _unique_tag_slug(db, name)

    color = (payload.color or "").strip() or None

    tag = Tag(name=name, slug=slug, color=color)
    db.add(tag)
    await db.commit()
    await db.refresh(tag)
    return _to_detail(tag, TagUsage())


async def update_tag(db: AsyncSession, tag: Tag, payload: TagUpdate) -> TagDetail:
    values = payload.model_dump(exclude_unset=True)

    if "name" in values:
        new_name = (values["name"] or "").strip()
        if not new_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Tag name must not be empty"
            )
        if new_name != tag.name:
            await _ensure_name_unique(db, new_name, exclude_id=tag.id)
            tag.name = new_name

    if "slug" in values:
        raw_slug = (values["slug"] or "").strip()
        if raw_slug:
            normalized = _slug_base(raw_slug)
            if not normalized:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid slug"
                )
            if normalized != tag.slug:
                await _ensure_slug_unique(db, normalized, exclude_id=tag.id)
                tag.slug = normalized
        else:
            tag.slug = await _unique_tag_slug(db, tag.name, exclude_id=tag.id)

    if "color" in values:
        color = (values["color"] or "").strip()
        tag.color = color or None

    await db.commit()
    await db.refresh(tag)
    usage = await get_tag_usage(db, tag.id)
    return _to_detail(tag, usage)


async def delete_tag(db: AsyncSession, tag: Tag, *, force: bool = False) -> TagUsage:
    usage = await get_tag_usage(db, tag.id)
    if usage.total > 0 and not force:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "msg": "Tag is referenced by existing content",
                "usage": usage.model_dump(),
            },
        )

    if usage.total > 0:
        await db.execute(delete(blog_tag).where(blog_tag.c.tag_id == tag.id))
        await db.execute(delete(photo_tag).where(photo_tag.c.tag_id == tag.id))
        await db.execute(delete(ProfileTag).where(ProfileTag.tag_id == tag.id))

    await db.delete(tag)
    await db.commit()
    return usage
