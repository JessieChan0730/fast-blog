"""Business logic for category APIs (public + admin)."""

from __future__ import annotations

import hashlib
import re

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.blog.models import Blog
from src.apps.category.models import Category
from src.apps.category.schemas import (
    CategoryCreate,
    CategoryDetail,
    CategoryRead,
    CategoryUpdate,
    CategoryUsage,
)
from src.apps.photo.models import Photo
from src.core.constants import BlogStatus, CategoryType


async def list_categories(
    db: AsyncSession, *, category_type: str | None = None
) -> list[CategoryRead]:
    blog_count_subquery = (
        select(
            Blog.category_id.label("category_id"),
            func.count(Blog.id).label("count"),
        )
        .where(
            Blog.status == BlogStatus.PUBLISHED,
            Blog.deleted_at.is_(None),
        )
        .group_by(Blog.category_id)
        .subquery()
    )
    photo_count_subquery = (
        select(
            Photo.category_id.label("category_id"),
            func.count(Photo.id).label("count"),
        )
        .where(
            Photo.is_visible.is_(True),
            Photo.deleted_at.is_(None),
        )
        .group_by(Photo.category_id)
        .subquery()
    )

    stmt = (
        select(Category, blog_count_subquery.c.count, photo_count_subquery.c.count)
        .outerjoin(blog_count_subquery, blog_count_subquery.c.category_id == Category.id)
        .outerjoin(photo_count_subquery, photo_count_subquery.c.category_id == Category.id)
        .order_by(Category.sort.asc(), Category.id.asc())
    )
    if category_type:
        stmt = stmt.where(Category.type == category_type)

    rows = (await db.execute(stmt)).all()
    items: list[CategoryRead] = []
    for category, blog_count, photo_count in rows:
        count = None
        if category.type == CategoryType.BLOG:
            count = blog_count or 0
        elif category.type == CategoryType.PHOTO:
            count = photo_count or 0

        items.append(
            CategoryRead(
                id=category.id,
                type=category.type,
                name=category.name,
                slug=category.slug,
                description=None,
                count=count,
            )
        )
    return items


def _slug_base(name: str) -> str:
    slug = name.strip().casefold()
    slug = re.sub(r"\s+", "-", slug)
    slug = re.sub(r"[^a-z0-9_-]+", "", slug)
    slug = re.sub(r"-{2,}", "-", slug).strip("-_")
    return slug


async def _unique_category_slug(
    db: AsyncSession,
    name: str,
    category_type: str,
    *,
    exclude_id: int | None = None,
) -> str:
    base = _slug_base(name)
    if not base:
        base = f"category-{hashlib.sha1(name.encode('utf-8')).hexdigest()[:8]}"

    slug = base
    suffix = 1
    while True:
        stmt = select(Category.id).where(
            Category.type == category_type,
            Category.slug == slug,
        )
        if exclude_id is not None:
            stmt = stmt.where(Category.id != exclude_id)
        if (await db.execute(stmt)).scalar_one_or_none() is None:
            return slug
        suffix += 1
        slug = f"{base}-{suffix}"


async def get_category(db: AsyncSession, category_id: int) -> Category:
    category = await db.get(Category, category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
        )
    return category


async def _category_usage_counts(
    db: AsyncSession, category_ids: list[int]
) -> dict[int, CategoryUsage]:
    if not category_ids:
        return {}

    blog_counts = dict(
        (
            await db.execute(
                select(Blog.category_id, func.count())
                .where(Blog.category_id.in_(category_ids))
                .group_by(Blog.category_id)
            )
        ).all()
    )
    photo_counts = dict(
        (
            await db.execute(
                select(Photo.category_id, func.count())
                .where(Photo.category_id.in_(category_ids))
                .group_by(Photo.category_id)
            )
        ).all()
    )

    result: dict[int, CategoryUsage] = {}
    for cid in category_ids:
        b = int(blog_counts.get(cid, 0))
        p = int(photo_counts.get(cid, 0))
        result[cid] = CategoryUsage(blogs=b, photos=p, total=b + p)
    return result


async def get_category_usage(db: AsyncSession, category_id: int) -> CategoryUsage:
    return (await _category_usage_counts(db, [category_id])).get(
        category_id, CategoryUsage()
    )


def _to_detail(category: Category, usage: CategoryUsage) -> CategoryDetail:
    return CategoryDetail(
        id=category.id,
        type=category.type,
        name=category.name,
        slug=category.slug,
        sort=category.sort,
        created_at=category.created_at,
        updated_at=category.updated_at,
        usage=usage,
    )


async def list_categories_with_usage(
    db: AsyncSession, *, category_type: str | None = None
) -> list[CategoryDetail]:
    stmt = select(Category).order_by(Category.sort.asc(), Category.id.asc())
    if category_type:
        stmt = stmt.where(Category.type == category_type)
    rows = list((await db.execute(stmt)).scalars().all())
    usage_map = await _category_usage_counts(db, [c.id for c in rows])
    return [_to_detail(c, usage_map.get(c.id, CategoryUsage())) for c in rows]


async def get_category_detail(db: AsyncSession, category_id: int) -> CategoryDetail:
    category = await get_category(db, category_id)
    usage = await get_category_usage(db, category_id)
    return _to_detail(category, usage)


async def _ensure_name_unique(
    db: AsyncSession,
    category_type: str,
    name: str,
    *,
    exclude_id: int | None = None,
) -> None:
    stmt = select(Category.id).where(
        Category.type == category_type,
        Category.name == name,
    )
    if exclude_id is not None:
        stmt = stmt.where(Category.id != exclude_id)
    if (await db.execute(stmt)).scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Category name already exists: {name}",
        )


async def _ensure_slug_unique(
    db: AsyncSession,
    category_type: str,
    slug: str,
    *,
    exclude_id: int | None = None,
) -> None:
    stmt = select(Category.id).where(
        Category.type == category_type,
        Category.slug == slug,
    )
    if exclude_id is not None:
        stmt = stmt.where(Category.id != exclude_id)
    if (await db.execute(stmt)).scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Category slug already exists: {slug}",
        )


_ALLOWED_TYPES = {CategoryType.BLOG, CategoryType.PHOTO}


async def create_category(db: AsyncSession, payload: CategoryCreate) -> CategoryDetail:
    category_type = payload.type.strip()
    if category_type not in _ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid category type: {payload.type}",
        )

    name = payload.name.strip()
    if not name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category name must not be empty",
        )
    await _ensure_name_unique(db, category_type, name)

    raw_slug = (payload.slug or "").strip()
    if raw_slug:
        normalized = _slug_base(raw_slug)
        if not normalized:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid slug"
            )
        await _ensure_slug_unique(db, category_type, normalized)
        slug = normalized
    else:
        slug = await _unique_category_slug(db, name, category_type)

    category = Category(type=category_type, name=name, slug=slug, sort=payload.sort)
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return _to_detail(category, CategoryUsage())


async def update_category(
    db: AsyncSession, category: Category, payload: CategoryUpdate
) -> CategoryDetail:
    values = payload.model_dump(exclude_unset=True)

    if "name" in values:
        new_name = (values["name"] or "").strip()
        if not new_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category name must not be empty",
            )
        if new_name != category.name:
            await _ensure_name_unique(db, category.type, new_name, exclude_id=category.id)
            category.name = new_name

    if "slug" in values:
        raw_slug = (values["slug"] or "").strip()
        if raw_slug:
            normalized = _slug_base(raw_slug)
            if not normalized:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid slug"
                )
            if normalized != category.slug:
                await _ensure_slug_unique(
                    db, category.type, normalized, exclude_id=category.id
                )
                category.slug = normalized
        else:
            category.slug = await _unique_category_slug(
                db, category.name, category.type, exclude_id=category.id
            )

    if "sort" in values and values["sort"] is not None:
        category.sort = int(values["sort"])

    await db.commit()
    await db.refresh(category)
    usage = await get_category_usage(db, category.id)
    return _to_detail(category, usage)


async def delete_category(db: AsyncSession, category: Category) -> CategoryUsage:
    usage = await get_category_usage(db, category.id)
    if usage.total > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "msg": "Category is referenced by existing content",
                "usage": usage.model_dump(),
            },
        )

    await db.delete(category)
    await db.commit()
    return usage
