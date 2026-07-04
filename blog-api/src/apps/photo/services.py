"""Business logic and serialization helpers for photo APIs (public + admin)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.apps.category.models import Category
from src.apps.photo.models import Photo, PhotoImage
from src.apps.photo.schemas import (
    PhotoAdminItem,
    PhotoCreate,
    PhotoImagePayload,
    PhotoRead,
    PhotoReadImage,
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
    return _public_photo_base_query().options(selectinload(Photo.tags), selectinload(Photo.images))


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
    images = _photo_read_images(photo)
    cover = images[0]
    return PhotoRead(
        id=photo.id,
        src=cover.src,
        thumb=cover.thumb,
        width=cover.width,
        height=cover.height,
        title=photo.title,
        description=photo.description,
        taken_at=photo.taken_at,
        location=photo.location,
        tags=[tag.slug for tag in photo.tags],
        images=images,
    )


def _photo_read_images(photo: Photo) -> list[PhotoReadImage]:
    rows = list(photo.images or [])
    if not rows:
        return [
            PhotoReadImage(
                src=photo.image_url,
                thumb=photo.thumbnail_url,
                width=photo.width,
                height=photo.height,
            )
        ]
    return [
        PhotoReadImage(
            src=image.image_url,
            thumb=image.thumbnail_url,
            width=image.width,
            height=image.height,
        )
        for image in rows
    ]


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------


def _admin_photo_query() -> Select[tuple[Photo]]:
    return (
        select(Photo)
        .where(Photo.deleted_at.is_(None))
        .options(selectinload(Photo.tags), selectinload(Photo.category), selectinload(Photo.images))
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


def _clean_image_payloads(images: list[PhotoImagePayload] | None) -> list[dict]:
    if not images:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one photo image is required",
        )

    cleaned: list[dict] = []
    for index, image in enumerate(images):
        image_url = image.image_url.strip()
        if not image_url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="image_url must not be empty",
            )
        cleaned.append(
            {
                "image_url": image_url,
                "thumbnail_url": (image.thumbnail_url or "").strip() or None,
                "width": image.width,
                "height": image.height,
                "size_bytes": image.size_bytes,
                "mime_type": image.mime_type,
                "sort": image.sort if image.sort is not None else index,
            }
        )
    return cleaned


def _create_images_from_legacy(payload: PhotoCreate) -> list[PhotoImagePayload]:
    image_url = (payload.image_url or "").strip()
    if not image_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one photo image is required",
        )
    return [
        PhotoImagePayload(
            image_url=image_url,
            thumbnail_url=payload.thumbnail_url,
            width=payload.width,
            height=payload.height,
            size_bytes=payload.size_bytes,
            mime_type=payload.mime_type,
            sort=0,
        )
    ]


def _photo_images_from_cleaned(images: list[dict]) -> list[PhotoImage]:
    return [PhotoImage(**image) for image in images]


def _sync_photo_cover(photo: Photo, first: dict) -> None:
    photo.image_url = first["image_url"]
    photo.thumbnail_url = first["thumbnail_url"]
    photo.width = first["width"]
    photo.height = first["height"]
    photo.size_bytes = first["size_bytes"]
    photo.mime_type = first["mime_type"]


def _sync_first_image_from_legacy(photo: Photo, *, replace: bool = False) -> None:
    data = {
        "image_url": photo.image_url,
        "thumbnail_url": photo.thumbnail_url,
        "width": photo.width,
        "height": photo.height,
        "size_bytes": photo.size_bytes,
        "mime_type": photo.mime_type,
        "sort": 0,
    }
    if replace or not photo.images:
        photo.images = [PhotoImage(**data)]
        return

    first = photo.images[0]
    first.image_url = data["image_url"]
    first.thumbnail_url = data["thumbnail_url"]
    first.width = data["width"]
    first.height = data["height"]
    first.size_bytes = data["size_bytes"]
    first.mime_type = data["mime_type"]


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
    image_payloads = (
        payload.images if payload.images is not None else _create_images_from_legacy(payload)
    )
    image_values = _clean_image_payloads(image_payloads)
    first_image = image_values[0]

    await _validate_photo_category(db, payload.category_id)
    tags = await _resolve_tags(db, payload.tag_ids)

    photo = Photo(
        category_id=payload.category_id,
        title=title,
        description=payload.description,
        image_url=first_image["image_url"],
        thumbnail_url=first_image["thumbnail_url"],
        width=first_image["width"],
        height=first_image["height"],
        size_bytes=first_image["size_bytes"],
        mime_type=first_image["mime_type"],
        location=payload.location,
        taken_at=payload.taken_at,
        is_visible=payload.is_visible,
        sort=payload.sort,
        images=_photo_images_from_cleaned(image_values),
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

    if "images" in values:
        image_values = _clean_image_payloads(payload.images)
        photo.images = _photo_images_from_cleaned(image_values)
        _sync_photo_cover(photo, image_values[0])

    if "image_url" in values and "images" not in values:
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

    legacy_image_fields = {
        "image_url",
        "thumbnail_url",
        "width",
        "height",
        "size_bytes",
        "mime_type",
    }
    if "images" not in values and legacy_image_fields.intersection(values):
        _sync_first_image_from_legacy(photo, replace="image_url" in values)

    await db.commit()
    # Re-fetch so `category` reflects the new category_id (the in-memory
    # relationship is stale after a category_id change) and stays eagerly
    # loaded for the response.
    fresh = await get_photo(db, photo.id)
    return to_photo_admin_item(fresh)


async def soft_delete_photo(db: AsyncSession, photo: Photo) -> None:
    photo.deleted_at = datetime.now(UTC).replace(tzinfo=None)
    await db.commit()
