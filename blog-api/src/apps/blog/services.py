"""Business logic and serialization helpers for public blog APIs."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.apps.blog.models import Blog, BlogStat
from src.apps.blog.schemas import (
    BlogAdminAuthorRef,
    BlogAdminCategoryRef,
    BlogAdminCreate,
    BlogAdminItem,
    BlogAdminTagRef,
    BlogAdminUpdate,
    BlogAuthorRead,
    BlogCategoryRead,
    BlogPostRead,
    BlogSearchResultRead,
    BlogTagRead,
    RelatedBlogRead,
)
from src.apps.category.models import Category
from src.apps.comment.models import Comment
from src.apps.tag.models import Tag
from src.core.constants import BlogStatus, CategoryType, CommentStatus

PUBLIC_COMMENT_STATUSES = (CommentStatus.APPROVED, CommentStatus.PENDING)


def _public_blog_base_query() -> Select[tuple[Blog]]:
    return select(Blog).where(
        Blog.status == BlogStatus.PUBLISHED,
        Blog.deleted_at.is_(None),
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

    stmt = (
        stmt.order_by(
            Blog.is_pinned.desc(),
            Blog.published_at.desc(),
            Blog.id.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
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


async def get_visible_comment_counts(db: AsyncSession, blog_ids: Iterable[int]) -> dict[int, int]:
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

    tags = [BlogTagRead(id=tag.id, name=tag.name, slug=tag.slug, count=None) for tag in blog.tags]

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


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------


_ALLOWED_BLOG_STATUSES = {BlogStatus.DRAFT, BlogStatus.PUBLISHED, BlogStatus.ARCHIVED}
_MARKDOWN_SYNTAX_RE = re.compile(r"[#>*_`\[\]()!\-]+")
_WHITESPACE_RE = re.compile(r"\s+")


def _admin_blog_query() -> Select[tuple[Blog]]:
    return (
        select(Blog)
        .where(Blog.deleted_at.is_(None))
        .options(
            selectinload(Blog.author),
            selectinload(Blog.category),
            selectinload(Blog.tags),
            selectinload(Blog.stat),
        )
    )


async def list_admin_blogs(
    db: AsyncSession,
    *,
    page: int = 1,
    page_size: int = 20,
    q: str | None = None,
    status_filter: str | None = None,
    category_id: int | None = None,
) -> tuple[list[Blog], int]:
    page = max(page, 1)
    page_size = max(min(page_size, 100), 1)

    stmt = _admin_blog_query()
    if status_filter:
        stmt = stmt.where(Blog.status == status_filter)
    if category_id is not None:
        stmt = stmt.where(Blog.category_id == category_id)
    if q:
        pattern = f"%{q.strip()}%"
        if pattern != "%%":
            stmt = stmt.where(or_(Blog.title.ilike(pattern), Blog.summary.ilike(pattern)))

    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = (
        stmt.order_by(Blog.is_pinned.desc(), Blog.created_at.desc(), Blog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list((await db.execute(stmt)).scalars().all())
    return items, total


async def get_admin_blog(db: AsyncSession, blog_id: int) -> Blog:
    stmt = _admin_blog_query().where(Blog.id == blog_id)
    blog = (await db.execute(stmt)).scalar_one_or_none()
    if blog is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Blog not found")
    return blog


def _slug_base(name: str) -> str:
    slug = name.strip().casefold()
    slug = re.sub(r"\s+", "-", slug)
    slug = re.sub(r"[^a-z0-9_-]+", "", slug)
    slug = re.sub(r"-{2,}", "-", slug).strip("-_")
    return slug


async def _unique_blog_slug(
    db: AsyncSession,
    source: str,
    *,
    exclude_id: int | None = None,
) -> str:
    base = _slug_base(source)
    if not base:
        base = f"blog-{hashlib.sha1(source.encode('utf-8')).hexdigest()[:8]}"

    slug = base
    suffix = 1
    while True:
        stmt = select(Blog.id).where(Blog.slug == slug, Blog.deleted_at.is_(None))
        if exclude_id is not None:
            stmt = stmt.where(Blog.id != exclude_id)
        if (await db.execute(stmt)).scalar_one_or_none() is None:
            return slug
        suffix += 1
        slug = f"{base}-{suffix}"


async def _validate_blog_category(db: AsyncSession, category_id: int) -> None:
    category = await db.get(Category, category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category not found: {category_id}",
        )
    if category.type != CategoryType.BLOG:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category {category_id} is not a blog category",
        )


async def _resolve_blog_tags(db: AsyncSession, tag_ids: list[int]) -> list[Tag]:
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


def _strip_markdown(content: str) -> str:
    stripped = _MARKDOWN_SYNTAX_RE.sub("", content)
    return _WHITESPACE_RE.sub(" ", stripped).strip()


def _compute_word_and_reading(content: str) -> tuple[int, int]:
    char_count = len(_strip_markdown(content))
    reading_minutes = max(1, char_count // 400)
    return char_count, reading_minutes


def _resolve_published_at(
    new_status: str,
    payload_published_at: datetime | None,
    existing_published_at: datetime | None,
    *,
    has_payload_value: bool,
) -> datetime | None:
    if has_payload_value:
        return payload_published_at
    if new_status == BlogStatus.PUBLISHED and existing_published_at is None:
        return datetime.now(UTC).replace(tzinfo=None)
    return existing_published_at


def _ensure_status(value: str) -> str:
    if value not in _ALLOWED_BLOG_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status: {value}",
        )
    return value


def to_blog_admin_item(blog: Blog) -> BlogAdminItem:
    category = (
        BlogAdminCategoryRef.model_validate(blog.category) if blog.category is not None else None
    )
    author = BlogAdminAuthorRef.model_validate(blog.author) if blog.author is not None else None
    tags = [BlogAdminTagRef.model_validate(tag) for tag in (blog.tags or [])]
    stat = blog.stat or BlogStat(view_count=0, like_count=0)

    return BlogAdminItem(
        id=blog.id,
        title=blog.title,
        slug=blog.slug,
        summary=blog.summary,
        content=blog.content,
        category_id=blog.category_id,
        category=category,
        author=author,
        tags=tags,
        status=blog.status,
        is_pinned=blog.is_pinned,
        is_featured=blog.is_featured,
        allow_comment=blog.allow_comment,
        word_count=blog.word_count,
        reading_minutes=blog.reading_minutes,
        views=stat.view_count,
        likes=stat.like_count,
        published_at=blog.published_at,
        created_at=blog.created_at,
        updated_at=blog.updated_at,
    )


async def create_blog(
    db: AsyncSession,
    payload: BlogAdminCreate,
    *,
    author_id: int,
) -> BlogAdminItem:
    title = payload.title.strip()
    if not title:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Blog title must not be empty",
        )
    content = payload.content
    if not content.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Blog content must not be empty",
        )

    new_status = _ensure_status(payload.status)
    await _validate_blog_category(db, payload.category_id)
    tags = await _resolve_blog_tags(db, payload.tag_ids)

    slug_source = (payload.slug or "").strip() or title
    slug = await _unique_blog_slug(db, slug_source)

    word_count, reading_minutes = _compute_word_and_reading(content)
    published_at = _resolve_published_at(
        new_status,
        payload.published_at,
        None,
        has_payload_value="published_at" in payload.model_fields_set,
    )

    blog = Blog(
        title=title,
        slug=slug,
        summary=payload.summary,
        content=content,
        category_id=payload.category_id,
        author_id=author_id,
        status=new_status,
        is_pinned=payload.is_pinned,
        is_featured=payload.is_featured,
        allow_comment=payload.allow_comment,
        word_count=word_count,
        reading_minutes=reading_minutes,
        published_at=published_at,
    )
    if tags:
        blog.tags = tags
    blog.stat = BlogStat(view_count=0, like_count=0)

    db.add(blog)
    await db.commit()
    fresh = await get_admin_blog(db, blog.id)
    return to_blog_admin_item(fresh)


async def update_blog(
    db: AsyncSession,
    blog: Blog,
    payload: BlogAdminUpdate,
) -> BlogAdminItem:
    values = payload.model_dump(exclude_unset=True)

    if "title" in values:
        new_title = (values["title"] or "").strip()
        if not new_title:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Blog title must not be empty",
            )
        blog.title = new_title

    if "category_id" in values and values["category_id"] is not None:
        await _validate_blog_category(db, values["category_id"])
        blog.category_id = values["category_id"]

    if "tag_ids" in values:
        blog.tags = await _resolve_blog_tags(db, values["tag_ids"] or [])

    if "slug" in values:
        raw_slug = (values["slug"] or "").strip()
        if raw_slug:
            normalized = _slug_base(raw_slug)
            if not normalized:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid slug",
                )
            if normalized != blog.slug:
                blog.slug = await _unique_blog_slug(db, normalized, exclude_id=blog.id)
        else:
            blog.slug = await _unique_blog_slug(db, blog.title, exclude_id=blog.id)

    for field in ("summary", "is_pinned", "is_featured", "allow_comment"):
        if field in values:
            setattr(blog, field, values[field])

    if "content" in values and values["content"] is not None:
        blog.content = values["content"]
        blog.word_count, blog.reading_minutes = _compute_word_and_reading(blog.content)

    new_status = blog.status
    if "status" in values and values["status"] is not None:
        new_status = _ensure_status(values["status"])
        blog.status = new_status

    blog.published_at = _resolve_published_at(
        new_status,
        values.get("published_at"),
        blog.published_at,
        has_payload_value="published_at" in values,
    )

    await db.commit()
    fresh = await get_admin_blog(db, blog.id)
    return to_blog_admin_item(fresh)


async def soft_delete_blog(db: AsyncSession, blog: Blog) -> None:
    now = datetime.now(UTC).replace(tzinfo=None)
    blog.deleted_at = now
    # `slug` has a DB-level unique constraint; suffix the soft-deleted row so
    # the original slug becomes available for reuse.
    blog.slug = f"{blog.slug}-deleted-{blog.id}-{int(now.timestamp())}"
    await db.commit()
