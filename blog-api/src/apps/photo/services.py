"""Business logic and serialization helpers for photo APIs (public + admin)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.apps.category.models import Category
from src.apps.photo.models import Photo
from src.apps.photo.schemas import (
    PhotoAdminItem,
    PhotoCreate,
    PhotoRead,
    PhotoUpdate,
)
from src.apps.tag.models import Tag
from src.core.constants import CategoryType


def _public_photo_base_query() -> Select[tuple[Photo]]:
    return select(Photo).where(
        Photo.is_visible.is_(True),
        Photo.deleted_at.is_(None),
    )


def _public_photo_query() -> Select[tuple[Photo]]:
    return _public_photo_base_query().options(selectinload(Photo.tags))


async def list_photos(
    db: AsyncSession,
    *,
    page: int = 1,
    page_size: int = 10,
    category_id: int | None = None,
) -> tuple[list[Photo], int]:
    page = max(page, 1)
    page_size = max(min(page_size, 100), 1)

    stmt = _public_photo_query()
    if category_id is not None:
        stmt = stmt.where(Photo.category_id == category_id)

    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = (
        stmt.order_by(Photo.sort.asc(), Photo.taken_at.desc(), Photo.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list((await db.execute(stmt)).scalars().all())
    return items, total


def to_photo_read(photo: Photo) -> PhotoRead:
    return PhotoRead(
        id=photo.id,
        src=photo.image_url,
        thumb=photo.thumbnail_url,
        width=photo.width,
        height=photo.height,
        title=photo.title,
        description=photo.description,
        taken_at=photo.taken_at,
        location=photo.location,
        tags=[tag.slug for tag in photo.tags],
    )


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------


def _admin_photo_query() -> Select[tuple[Photo]]:
    return (
        select(Photo)
        .where(Photo.deleted_at.is_(None))
        .options(selectinload(Photo.tags), selectinload(Photo.category))
    )


async def list_admin_photos(
    db: AsyncSession,
    *,
    page: int = 1,
    page_size: int = 20,
    category_id: int | None = None,
    q: str | None = None,
    is_visible: bool | None = None,
) -> tuple[list[Photo], int]:
    page = max(page, 1)
    page_size = max(min(page_size, 100), 1)

    stmt = _admin_photo_query()
    if category_id is not None:
        stmt = stmt.where(Photo.category_id == category_id)
    if is_visible is not None:
        stmt = stmt.where(Photo.is_visible.is_(is_visible))
    if q:
        pattern = f"%{q.strip()}%"
        if pattern != "%%":
            stmt = stmt.where(Photo.title.ilike(pattern))

    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = (
        stmt.order_by(Photo.sort.asc(), Photo.created_at.desc(), Photo.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list((await db.execute(stmt)).scalars().all())
    return items, total


async def get_photo(db: AsyncSession, photo_id: int) -> Photo:
    stmt = _admin_photo_query().where(Photo.id == photo_id)
    photo = (await db.execute(stmt)).scalar_one_or_none()
    if photo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found",
        )
    return photo


def to_photo_admin_item(photo: Photo) -> PhotoAdminItem:
    return PhotoAdminItem.model_validate(photo)


async def _validate_photo_category(db: AsyncSession, category_id: int | None) -> None:
    if category_id is None:
        return
    category = await db.get(Category, category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category not found: {category_id}",
        )
    if category.type != CategoryType.PHOTO:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category {category_id} is not a photo category",
        )


async def _resolve_tags(db: AsyncSession, tag_ids: list[int]) -> list[Tag]:
    if not tag_ids:
        return []
    unique_ids = list(dict.fromkeys(tag_ids))
    rows = list((await db.execute(select(Tag).where(Tag.id.in_(unique_ids)))).scalars().all())
    if len(rows) != len(unique_ids):
        found = {tag.id for tag in rows}
        missing = [tid for tid in unique_ids if tid not in found]
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tag(s) not found: {missing}",
        )
    return rows


async def create_photo(db: AsyncSession, payload: PhotoCreate) -> PhotoAdminItem:
    title = payload.title.strip()
    if not title:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Photo title must not be empty",
        )
    image_url = payload.image_url.strip()
    if not image_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="image_url must not be empty",
        )

    await _validate_photo_category(db, payload.category_id)
    tags = await _resolve_tags(db, payload.tag_ids)

    photo = Photo(
        category_id=payload.category_id,
        title=title,
        description=payload.description,
        image_url=image_url,
        thumbnail_url=payload.thumbnail_url,
        width=payload.width,
        height=payload.height,
        size_bytes=payload.size_bytes,
        mime_type=payload.mime_type,
        location=payload.location,
        taken_at=payload.taken_at,
        is_visible=payload.is_visible,
        sort=payload.sort,
    )
    if tags:
        photo.tags = tags
    db.add(photo)
    await db.commit()
    # Re-fetch so `category` is eagerly loaded for the response serializer
    # (default lazy="select" on Photo.category would otherwise crash under
    # the async greenlet adapter).
    fresh = await get_photo(db, photo.id)
    return to_photo_admin_item(fresh)


async def update_photo(db: AsyncSession, photo: Photo, payload: PhotoUpdate) -> PhotoAdminItem:
    values = payload.model_dump(exclude_unset=True)

    if "title" in values:
        new_title = (values["title"] or "").strip()
        if not new_title:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Photo title must not be empty",
            )
        photo.title = new_title

    if "image_url" in values:
        new_url = (values["image_url"] or "").strip()
        if not new_url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="image_url must not be empty",
            )
        photo.image_url = new_url

    if "category_id" in values:
        await _validate_photo_category(db, values["category_id"])
        photo.category_id = values["category_id"]

    if "tag_ids" in values:
        photo.tags = await _resolve_tags(db, values["tag_ids"] or [])

    for field in (
        "thumbnail_url",
        "description",
        "width",
        "height",
        "size_bytes",
        "mime_type",
        "location",
        "taken_at",
        "is_visible",
        "sort",
    ):
        if field in values:
            setattr(photo, field, values[field])

    await db.commit()
    # Re-fetch so `category` reflects the new category_id (the in-memory
    # relationship is stale after a category_id change) and stays eagerly
    # loaded for the response.
    fresh = await get_photo(db, photo.id)
    return to_photo_admin_item(fresh)


async def soft_delete_photo(db: AsyncSession, photo: Photo) -> None:
    photo.deleted_at = datetime.now(UTC).replace(tzinfo=None)
    await db.commit()
