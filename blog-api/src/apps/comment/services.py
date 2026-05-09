"""Business logic and serialization helpers for public comment APIs.

The thread shape (top-level comment + flat list of children) is achieved
in two queries: one for top-level comments (paginated), one for all their
children. Children are grouped by `root_id` and attached to the matching
top-level node. This is cheaper than recursing through `parent_id` and
matches the storage convention captured in the comment model docstring.
"""

from __future__ import annotations

from collections import defaultdict

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.comment.models import Comment
from src.apps.comment.schemas import CommentAuthorRead, CommentCreate, CommentRead
from src.core.constants import CommentStatus
from src.core.sensitive_words import get_sensitive_word_filter

PUBLIC_COMMENT_STATUSES = (CommentStatus.APPROVED, CommentStatus.PENDING)


async def list_blog_comments(
    db: AsyncSession,
    *,
    blog_id: int,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[CommentRead], int]:
    """Return a paginated thread of publicly visible comments for a blog.

    `total` is the count of top-level comments only — replies expand
    inline under their root and shouldn't inflate the page count.
    """
    page = max(page, 1)
    page_size = max(min(page_size, 100), 1)

    top_filters = (
        Comment.blog_id == blog_id,
        Comment.status.in_(PUBLIC_COMMENT_STATUSES),
        Comment.parent_id.is_(None),
    )

    total_stmt = select(func.count()).select_from(
        select(Comment.id).where(*top_filters).subquery()
    )
    total = (await db.execute(total_stmt)).scalar_one()

    top_stmt = (
        select(Comment)
        .where(*top_filters)
        .order_by(Comment.created_at.desc(), Comment.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    top_level = list((await db.execute(top_stmt)).scalars().all())
    if not top_level:
        return [], total

    top_ids = [comment.id for comment in top_level]
    children_stmt = (
        select(Comment)
        .where(
            Comment.blog_id == blog_id,
            Comment.status.in_(PUBLIC_COMMENT_STATUSES),
            Comment.parent_id.is_not(None),
            Comment.root_id.in_(top_ids),
        )
        .order_by(Comment.created_at.asc(), Comment.id.asc())
    )
    children = list((await db.execute(children_stmt)).scalars().all())

    children_by_root: dict[int, list[Comment]] = defaultdict(list)
    for child in children:
        if child.root_id is not None:
            children_by_root[child.root_id].append(child)

    items = [
        to_comment_read(comment, children=children_by_root.get(comment.id, []))
        for comment in top_level
    ]
    return items, total


async def create_comment(
    db: AsyncSession,
    *,
    blog_id: int,
    payload: CommentCreate,
    ip: str | None = None,
    user_agent: str | None = None,
) -> Comment:
    """Insert a comment for `blog_id`. Resolves `root_id` correctly.

    For replies, the parent must (a) exist, (b) belong to the same blog,
    and (c) be publicly visible. Rejected/spam parents stay hidden.
    """
    parent: Comment | None = None
    if payload.parent_id is not None:
        parent = (
            await db.execute(select(Comment).where(Comment.id == payload.parent_id))
        ).scalar_one_or_none()
        if parent is None:
            raise HTTPException(status_code=404, detail="Parent comment not found")
        if parent.blog_id != blog_id:
            raise HTTPException(
                status_code=400,
                detail="Parent comment does not belong to this post",
            )
        if parent.status not in PUBLIC_COMMENT_STATUSES:
            raise HTTPException(
                status_code=400, detail="Parent comment is not available"
            )

    comment = Comment(
        blog_id=blog_id,
        parent_id=parent.id if parent is not None else None,
        nickname=payload.author_name,
        email=payload.author_email,
        avatar=payload.avatar,
        content=get_sensitive_word_filter().filter(payload.content)["filtered_content"],
        subscribe_reply=payload.subscribe_reply,
        is_admin=False,
        status=CommentStatus.PENDING,
        ip=ip,
        user_agent=user_agent,
    )
    db.add(comment)
    await db.flush()

    # See the model's module docstring: top-level rows get root_id = self.id
    # so the children query can filter by root_id without a recursive CTE.
    comment.root_id = parent.root_id if parent is not None else comment.id
    await db.commit()
    await db.refresh(comment)
    return comment


def to_comment_read(
    comment: Comment, *, children: list[Comment] | None = None
) -> CommentRead:
    return CommentRead(
        id=comment.id,
        post_id=comment.blog_id,
        parent_id=comment.parent_id,
        author=CommentAuthorRead(name=comment.nickname, avatar=comment.avatar),
        content=comment.content,
        created_at=comment.created_at,
        children=[to_comment_read(child) for child in (children or [])],
    )
