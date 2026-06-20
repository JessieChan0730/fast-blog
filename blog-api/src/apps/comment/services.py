"""Business logic and serialization helpers for public comment APIs.

The thread shape (top-level comment + flat list of children) is achieved
in two queries: one for top-level comments (paginated), one for all their
children. Children are grouped by `root_id` and attached to the matching
top-level node. This is cheaper than recursing through `parent_id` and
matches the storage convention captured in the comment model docstring.
"""

from __future__ import annotations

from collections import defaultdict

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.comment.models import Comment
from src.apps.comment.schemas import (
    AdminCommentReply,
    CommentAdminItem,
    CommentAuthorRead,
    CommentCreate,
    CommentRead,
)
from src.apps.user.models import User
from src.core.constants import CommentStatus
from src.core.email import send_comment_reply_notification_email
from src.core.i18n import get_email_locale
from src.core.sensitive_words import get_sensitive_word_filter

PUBLIC_COMMENT_STATUSES = (CommentStatus.APPROVED, CommentStatus.PENDING)

# Admin sees the full set, including rejected and spam, so moderators
# can revisit prior decisions or clean up.
ADMIN_VISIBLE_STATUSES = (
    CommentStatus.PENDING,
    CommentStatus.APPROVED,
    CommentStatus.REJECTED,
    CommentStatus.SPAM,
)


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

    total_stmt = select(func.count()).select_from(select(Comment.id).where(*top_filters).subquery())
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
    background: BackgroundTasks | None = None,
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
            raise HTTPException(status_code=400, detail="Parent comment is not available")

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

    _maybe_notify_parent_subscriber(background, parent=parent, reply=comment)

    return comment


def to_comment_read(comment: Comment, *, children: list[Comment] | None = None) -> CommentRead:
    return CommentRead(
        id=comment.id,
        post_id=comment.blog_id,
        parent_id=comment.parent_id,
        author=CommentAuthorRead(name=comment.nickname, avatar=comment.avatar),
        content=comment.content,
        created_at=comment.created_at,
        children=[to_comment_read(child) for child in (children or [])],
    )


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------


def to_comment_admin_item(
    comment: Comment, *, children: list[CommentAdminItem] | None = None
) -> CommentAdminItem:
    return CommentAdminItem(
        id=comment.id,
        blog_id=comment.blog_id,
        parent_id=comment.parent_id,
        root_id=comment.root_id,
        nickname=comment.nickname,
        email=comment.email,
        avatar=comment.avatar,
        content=comment.content,
        subscribe_reply=comment.subscribe_reply,
        is_admin=comment.is_admin,
        status=comment.status,
        ip=comment.ip,
        user_agent=comment.user_agent,
        created_at=comment.created_at,
        updated_at=comment.updated_at,
        children=children or [],
    )


def _build_admin_tree(
    parents: list[Comment],
    children_by_parent: dict[int, list[Comment]],
) -> list[CommentAdminItem]:
    """Recursively build CommentAdminItem trees from a parent_id index."""
    items: list[CommentAdminItem] = []
    for parent in parents:
        kids = children_by_parent.get(parent.id, [])
        items.append(
            to_comment_admin_item(parent, children=_build_admin_tree(kids, children_by_parent))
        )
    return items


async def list_admin_comments(
    db: AsyncSession,
    *,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
    blog_id: int | None = None,
    q: str | None = None,
) -> tuple[list[CommentAdminItem], int]:
    """Paginate top-level comments and attach their full reply trees.

    Pagination only applies to top-level rows; every descendant in those
    threads is loaded in a second query (filtered by `root_id`) so the
    tree can be rendered in one round trip. Orphaned children (whose
    parent_id points outside the fetched descendant set, e.g. after a
    SET-NULL deletion) are re-parented under their thread root so they
    don't disappear from the admin view.
    """
    page = max(page, 1)
    page_size = max(min(page_size, 100), 1)

    top_filters = [Comment.parent_id.is_(None)]
    if status:
        if status not in ADMIN_VISIBLE_STATUSES:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
        top_filters.append(Comment.status == status)
    if blog_id is not None:
        top_filters.append(Comment.blog_id == blog_id)
    if q:
        pattern = f"%{q.strip()}%"
        if pattern != "%%":
            top_filters.append(or_(Comment.nickname.ilike(pattern), Comment.content.ilike(pattern)))

    total_stmt = select(func.count()).select_from(select(Comment.id).where(*top_filters).subquery())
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
            Comment.parent_id.is_not(None),
            Comment.root_id.in_(top_ids),
        )
        .order_by(Comment.created_at.asc(), Comment.id.asc())
    )
    descendants = list((await db.execute(children_stmt)).scalars().all())

    # Index descendants by parent_id. Orphan children (parent missing
    # from the fetched set) get re-parented under their root so they
    # still surface in the admin tree.
    known_ids = {c.id for c in top_level} | {c.id for c in descendants}
    children_by_parent: dict[int, list[Comment]] = defaultdict(list)
    for child in descendants:
        parent_id = child.parent_id
        if parent_id is None or parent_id not in known_ids:
            parent_id = (
                child.root_id if child.root_id is not None else (top_ids[0] if top_ids else None)
            )
            if parent_id is None:
                continue
        children_by_parent[parent_id].append(child)

    items = _build_admin_tree(top_level, children_by_parent)
    return items, total


async def get_admin_comment(db: AsyncSession, comment_id: int) -> CommentAdminItem:
    """Fetch a single comment plus its full subtree (descendants by parent walk)."""
    comment = await db.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(status_code=404, detail="Comment not found")

    root_id = comment.root_id if comment.root_id is not None else comment.id
    thread_stmt = select(Comment).where(Comment.root_id == root_id)
    thread = list((await db.execute(thread_stmt)).scalars().all())

    children_by_parent: dict[int, list[Comment]] = defaultdict(list)
    for c in thread:
        if c.parent_id is not None:
            children_by_parent[c.parent_id].append(c)
    for kids in children_by_parent.values():
        kids.sort(key=lambda c: (c.created_at, c.id))

    subtree = _build_admin_tree([comment], children_by_parent)
    return subtree[0]


async def _resolve_thread_root_id(db: AsyncSession, comment: Comment) -> int:
    """Return the top-level thread id for `comment`.

    Fresh comments already carry the denormalized root_id, but older or
    manually edited rows may not. Walking parent_id keeps new admin replies
    visible in the top-level-paginated admin tree even for that legacy shape.
    """
    if comment.root_id is not None:
        return comment.root_id
    if comment.parent_id is None:
        return comment.id

    seen = {comment.id}
    parent_id = comment.parent_id
    while parent_id is not None and parent_id not in seen:
        parent = await db.get(Comment, parent_id)
        if parent is None:
            break
        if parent.parent_id is None:
            return parent.id
        if parent.root_id is not None:
            return parent.root_id
        seen.add(parent.id)
        parent_id = parent.parent_id

    return comment.id


async def create_admin_reply(
    db: AsyncSession,
    *,
    parent: Comment,
    user: User,
    payload: AdminCommentReply,
    background: BackgroundTasks | None = None,
) -> Comment:
    """Insert an admin reply under `parent`. Auto-approved, is_admin=True."""
    if parent.status in (CommentStatus.REJECTED, CommentStatus.SPAM):
        raise HTTPException(
            status_code=400,
            detail="Cannot reply to a rejected or spam comment",
        )

    nickname = user.nickname or user.username
    email = user.email or "admin@local"
    avatar = user.avatar
    root_id = await _resolve_thread_root_id(db, parent)

    reply = Comment(
        blog_id=parent.blog_id,
        parent_id=parent.id,
        root_id=root_id,
        nickname=nickname,
        email=email,
        avatar=avatar,
        content=get_sensitive_word_filter().filter(payload.content)["filtered_content"],
        subscribe_reply=payload.subscribe_reply,
        is_admin=True,
        status=CommentStatus.APPROVED,
    )
    db.add(reply)
    await db.commit()
    await db.refresh(reply)

    _maybe_notify_parent_subscriber(background, parent=parent, reply=reply)

    return reply


async def update_comment_status(
    db: AsyncSession,
    comment: Comment,
    status: str,
) -> Comment:
    """Update one comment's moderation status without touching descendants."""
    comment.status = status
    await db.commit()
    await db.refresh(comment)
    return comment


_REPLY_EXCERPT_MAX = 280


def _maybe_notify_parent_subscriber(
    background: BackgroundTasks | None,
    *,
    parent: Comment | None,
    reply: Comment,
) -> None:
    """Schedule a reply-notification email when the parent subscribed.

    Skips when there is no parent, the parent didn't subscribe, the parent
    has no email on file, or the parent's email matches the reply's email
    (someone replying to their own comment shouldn't notify themselves).
    """
    if background is None or parent is None:
        return
    if not parent.subscribe_reply or not parent.email:
        return
    if parent.email.lower() == (reply.email or "").lower():
        return

    email_locale = get_email_locale()
    excerpt = reply.content
    if len(excerpt) > _REPLY_EXCERPT_MAX:
        excerpt = excerpt[:_REPLY_EXCERPT_MAX].rstrip() + "…"

    background.add_task(
        send_comment_reply_notification_email,
        to=parent.email,
        recipient_name=parent.nickname,
        blog_id=parent.blog_id,
        reply_author=reply.nickname,
        reply_excerpt=excerpt,
        locale=email_locale,
    )


async def delete_comment_cascade(db: AsyncSession, comment: Comment) -> None:
    """Delete a comment and every descendant in the same thread.

    The model's parent_id/root_id FKs are ON DELETE SET NULL, so the DB
    won't cascade for us. We walk the parent_id graph in Python (cheap,
    one extra query) and issue a single DELETE for the collected IDs.
    """
    root_id = comment.root_id if comment.root_id is not None else comment.id
    thread_stmt = select(Comment).where(Comment.root_id == root_id)
    thread = list((await db.execute(thread_stmt)).scalars().all())

    children_by_parent: dict[int, list[Comment]] = defaultdict(list)
    for c in thread:
        if c.parent_id is not None:
            children_by_parent[c.parent_id].append(c)

    to_delete: set[int] = {comment.id}
    queue: list[int] = [comment.id]
    while queue:
        node_id = queue.pop()
        for child in children_by_parent.get(node_id, []):
            if child.id not in to_delete:
                to_delete.add(child.id)
                queue.append(child.id)

    await db.execute(delete(Comment).where(Comment.id.in_(to_delete)))
    await db.commit()
