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
    BlogSearchResultRead,
    BlogTagRead,
    RelatedBlogRead,
)
from src.apps.comment.models import Comment
from src.apps.tag.models import Tag
from src.core.constants import BlogStatus, CommentStatus

PUBLIC_COMMENT_STATUSES = (CommentStatus.APPROVED, CommentStatus.PENDING)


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
) -> tuple[list[Blog], int]:
    page = max(page, 1)
    page_size = max(min(page_size, 100), 1)

    stmt = _public_blog_query()
    if category_id is not None:
        stmt = stmt.where(Blog.category_id == category_id)
    if tag:
        stmt = stmt.join(Blog.tags).where(or_(Tag.slug == tag, Tag.name == tag))

    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = stmt.order_by(
        Blog.is_pinned.desc(),
        Blog.published_at.desc(),
        Blog.id.desc(),
    ).offset((page - 1) * page_size).limit(page_size)
    items = list((await db.execute(stmt)).scalars().all())
    return items, total


async def search_blogs(
    db: AsyncSession,
    *,
    q: str,
    limit: int = 10,
) -> list[Blog]:
    q = q.strip()
    if not q:
        return []

    limit = max(min(limit, 50), 1)
    like = f"%{q}%"
    stmt = (
        _public_blog_base_query()
        .where(or_(Blog.title.like(like), Blog.summary.like(like)))
        .order_by(
            Blog.is_pinned.desc(),
            Blog.published_at.desc(),
            Blog.id.desc(),
        )
        .limit(limit)
    )
    return list((await db.execute(stmt)).scalars().all())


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


async def get_visible_comment_counts(
    db: AsyncSession, blog_ids: Iterable[int]
) -> dict[int, int]:
    ids = list(dict.fromkeys(blog_ids))
    if not ids:
        return {}

    stmt = (
        select(Comment.blog_id, func.count(Comment.id))
        .where(
            Comment.blog_id.in_(ids),
            Comment.status.in_(PUBLIC_COMMENT_STATUSES),
        )
        .group_by(Comment.blog_id)
    )
    rows = (await db.execute(stmt)).all()
    return {blog_id: count for blog_id, count in rows}


def to_related_blog_read(blog: Blog) -> RelatedBlogRead:
    return RelatedBlogRead(blog_id=blog.id, title=blog.title)


def to_blog_search_result_read(blog: Blog) -> BlogSearchResultRead:
    return BlogSearchResultRead(id=blog.id, title=blog.title, excerpt=blog.summary)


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
