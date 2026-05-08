"""Business logic and serialization helpers for public photo APIs."""

from __future__ import annotations

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.apps.photo.models import Photo
from src.apps.photo.schemas import PhotoRead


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
