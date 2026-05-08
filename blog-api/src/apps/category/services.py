"""Business logic for public category APIs."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.blog.models import Blog
from src.apps.category.models import Category
from src.apps.category.schemas import CategoryRead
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
