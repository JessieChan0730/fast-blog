"""Business logic and serialization helpers for public blog APIs."""

from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.apps.blog.models import Blog, BlogStat
from src.apps.blog.schemas import (
    BlogAuthorRead,
    BlogCategoryRead,
    BlogPostRead,
    BlogTagRead,
    RelatedBlogRead,
)
from src.apps.category.models import Category
from src.apps.category.schemas import CategoryRead
from src.apps.comment.models import Comment
from src.apps.tag.models import Tag
from src.core.constants import BlogStatus, CategoryType, CommentStatus


def _public_blog_base_query() -> Select[tuple[Blog]]:
    return (
        select(Blog)
        .where(
            Blog.status == BlogStatus.PUBLISHED,
            Blog.deleted_at.is_(None),
        )
    )


def _public_blog_query() -> Select[tuple[Blog]]:
    return _public_blog_base_query().options(
        selectinload(Blog.author),
        selectinload(Blog.category),
        selectinload(Blog.tags),
        selectinload(Blog.stat),
    )


async def list_blogs(
    db: AsyncSession,
    *,
    page: int = 1,
    page_size: int = 10,
    category_id: int | None = None,
    tag: str | None = None,
    keyword: str | None = None,
) -> tuple[list[Blog], int]:
    page = max(page, 1)
    page_size = max(min(page_size, 100), 1)

    stmt = _public_blog_query()
    if category_id is not None:
        stmt = stmt.where(Blog.category_id == category_id)
    if tag:
        stmt = stmt.join(Blog.tags).where(or_(Tag.slug == tag, Tag.name == tag))
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(or_(Blog.title.like(like), Blog.summary.like(like)))

    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = stmt.order_by(
        Blog.is_pinned.desc(),
        Blog.published_at.desc(),
        Blog.id.desc(),
    ).offset((page - 1) * page_size).limit(page_size)
    items = list((await db.execute(stmt)).scalars().all())
    return items, total


async def get_public_blog_by_id(db: AsyncSession, blog_id: int) -> Blog | None:
    stmt = _public_blog_query().where(Blog.id == blog_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_related_blogs(
    db: AsyncSession,
    *,
    blog: Blog,
    limit: int = 6,
) -> list[Blog]:
    stmt = (
        _public_blog_base_query()
        .where(Blog.id != blog.id)
        .order_by(
            (Blog.category_id == blog.category_id).desc(),
            Blog.is_pinned.desc(),
            Blog.published_at.desc(),
            Blog.id.desc(),
        )
        .limit(limit)
    )
    return list((await db.execute(stmt)).scalars().all())


async def get_approved_comment_counts(
    db: AsyncSession, blog_ids: Iterable[int]
) -> dict[int, int]:
    ids = list(dict.fromkeys(blog_ids))
    if not ids:
        return {}

    stmt = (
        select(Comment.blog_id, func.count(Comment.id))
        .where(
            Comment.blog_id.in_(ids),
            Comment.status == CommentStatus.APPROVED,
        )
        .group_by(Comment.blog_id)
    )
    rows = (await db.execute(stmt)).all()
    return {blog_id: count for blog_id, count in rows}


async def list_categories(
    db: AsyncSession, *, category_type: str | None = None
) -> list[CategoryRead]:
    blog_count_subquery = (
        select(Blog.category_id.label("category_id"), func.count(Blog.id).label("count"))
        .where(
            Blog.status == BlogStatus.PUBLISHED,
            Blog.deleted_at.is_(None),
        )
        .group_by(Blog.category_id)
        .subquery()
    )

    stmt = (
        select(Category, blog_count_subquery.c.count)
        .outerjoin(blog_count_subquery, blog_count_subquery.c.category_id == Category.id)
        .order_by(Category.sort.asc(), Category.id.asc())
    )
    if category_type:
        stmt = stmt.where(Category.type == category_type)

    rows = (await db.execute(stmt)).all()
    return [
        CategoryRead(
            id=category.id,
            type=category.type,
            name=category.name,
            slug=category.slug,
            description=None,
            count=count if category.type == CategoryType.BLOG else None,
        )
        for category, count in rows
    ]


def to_related_blog_read(blog: Blog) -> RelatedBlogRead:
    return RelatedBlogRead(blog_id=blog.id, title=blog.title)


def to_blog_post_read(blog: Blog, *, comment_count: int = 0) -> BlogPostRead:
    author = None
    if blog.author is not None:
        author = BlogAuthorRead(
            id=blog.author.id,
            name=blog.author.nickname or blog.author.username,
            avatar=blog.author.avatar,
            bio=None,
        )

    category = None
    if blog.category is not None:
        category = BlogCategoryRead(
            id=blog.category.id,
            name=blog.category.name,
            slug=blog.category.slug,
            description=None,
            count=None,
        )

    tags = [
        BlogTagRead(id=tag.id, name=tag.name, slug=tag.slug, count=None)
        for tag in blog.tags
    ]

    stat = blog.stat or BlogStat(view_count=0, like_count=0)
    return BlogPostRead(
        id=blog.id,
        title=blog.title,
        slug=blog.slug,
        excerpt=blog.summary,
        cover=None,
        content=blog.content,
        author=author,
        category=category,
        tags=tags,
        published_at=blog.published_at,
        updated_at=blog.updated_at,
        views=stat.view_count,
        likes=stat.like_count,
        comments=comment_count,
        reading_minutes=blog.reading_minutes,
    )
