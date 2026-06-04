"""HTTP routes for public comment APIs.

Comment endpoints sit under the blog they belong to (`/blogs/{blog_id}/comments`)
because that's how the blog-view client addresses them. The router is
mounted at the api root with no prefix; the full path is declared on
each handler.

The `admin_router` is mounted separately at `/comments` for CMS use:
listing, replying as admin, and cascade deletion across the whole site.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status

from src.apps.blog.services import get_public_blog_by_id
from src.apps.comment.models import Comment
from src.apps.comment.schemas import (
    AdminCommentReply,
    CommentAdminItem,
    CommentCreate,
    CommentRead,
    CommentStatusUpdate,
    PaginatedComments,
    PaginatedCommentsAdmin,
)
from src.apps.comment.services import (
    create_admin_reply,
    create_comment,
    delete_comment_cascade,
    get_admin_comment,
    list_admin_comments,
    list_blog_comments,
    to_comment_admin_item,
    to_comment_read,
    update_comment_status,
)
from src.apps.operation_log import services as log_services
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()
admin_router = APIRouter()


@router.get(
    "/blogs/{blog_id}/comments",
    response_model=ApiResponse[PaginatedComments],
)
async def list_blog_comments_endpoint(
    db: DBSession,
    blog_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, alias="pageSize", ge=1, le=100),
) -> ApiResponse[PaginatedComments]:
    blog = await get_public_blog_by_id(db, blog_id)
    if blog is None:
        raise HTTPException(status_code=404, detail="Blog not found")

    items, total = await list_blog_comments(db, blog_id=blog_id, page=page, page_size=page_size)
    return success(
        PaginatedComments(
            list=items,
            total=total,
            page=page,
            page_size=page_size,
        )
    )


@router.post(
    "/blogs/{blog_id}/comments",
    response_model=ApiResponse[CommentRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_blog_comment_endpoint(
    db: DBSession,
    request: Request,
    background: BackgroundTasks,
    blog_id: int,
    payload: CommentCreate,
) -> ApiResponse[CommentRead]:
    blog = await get_public_blog_by_id(db, blog_id)
    if blog is None:
        raise HTTPException(status_code=404, detail="Blog not found")
    if not blog.allow_comment:
        raise HTTPException(status_code=403, detail="Comments are disabled for this post")

    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    comment = await create_comment(
        db,
        blog_id=blog_id,
        payload=payload,
        background=background,
        ip=ip,
        user_agent=user_agent,
    )
    await log_services.audit_operation(
        db,
        user_id=None,
        module="comment",
        action="create",
        target_type="comment",
        target_id=comment.id,
        detail={
            "blog_id": blog_id,
            "parent_id": payload.parent_id,
            "author_name": payload.author_name,
            "source": "public_comment",
        },
        ip=ip,
    )
    return success(to_comment_read(comment))


# ---------------------------------------------------------------------------
# Admin endpoints (mounted at /comments via admin_router)
# ---------------------------------------------------------------------------


@admin_router.get("/admin", response_model=ApiResponse[PaginatedCommentsAdmin])
async def list_admin_comments_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.COMMENT_READ))],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, alias="pageSize", ge=1, le=100),
    status_filter: str | None = Query(None, alias="status"),
    blog_id: int | None = Query(None, alias="blogId"),
    q: str | None = Query(None),
) -> ApiResponse[PaginatedCommentsAdmin]:
    items, total = await list_admin_comments(
        db,
        page=page,
        page_size=page_size,
        status=status_filter,
        blog_id=blog_id,
        q=q,
    )
    return success(
        PaginatedCommentsAdmin(
            list=items,
            total=total,
            page=page,
            page_size=page_size,
            has_more=page * page_size < total,
        )
    )


@admin_router.get("/admin/{comment_id}", response_model=ApiResponse[CommentAdminItem])
async def get_admin_comment_endpoint(
    comment_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.COMMENT_READ))],
) -> ApiResponse[CommentAdminItem]:
    item = await get_admin_comment(db, comment_id)
    return success(item)


@admin_router.post(
    "/admin/{comment_id}/reply",
    response_model=ApiResponse[CommentAdminItem],
    status_code=status.HTTP_201_CREATED,
)
async def create_admin_reply_endpoint(
    comment_id: int,
    payload: AdminCommentReply,
    request: Request,
    db: DBSession,
    background: BackgroundTasks,
    current_user: Annotated[User, Depends(require_permission(Permissions.COMMENT_CREATE))],
) -> ApiResponse[CommentAdminItem]:
    parent = await db.get(Comment, comment_id)
    if parent is None:
        raise HTTPException(status_code=404, detail="Parent comment not found")
    reply = await create_admin_reply(
        db, parent=parent, user=current_user, payload=payload, background=background
    )
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="comment",
        action="create",
        target_type="comment",
        target_id=reply.id,
        detail={"parent_id": comment_id, "blog_id": reply.blog_id},
        ip=log_services.get_client_ip(request),
    )
    return success(to_comment_admin_item(reply))


@admin_router.patch(
    "/admin/{comment_id}/status",
    response_model=ApiResponse[CommentAdminItem],
)
async def update_admin_comment_status_endpoint(
    comment_id: int,
    payload: CommentStatusUpdate,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.COMMENT_UPDATE))],
) -> ApiResponse[CommentAdminItem]:
    comment = await db.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(status_code=404, detail="Comment not found")
    old_status = comment.status
    comment = await update_comment_status(db, comment, payload.status)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="comment",
        action="update",
        target_type="comment",
        target_id=comment_id,
        detail={
            "blog_id": comment.blog_id,
            "nickname": comment.nickname,
            "old_status": old_status,
            "status": comment.status,
        },
        ip=log_services.get_client_ip(request),
    )
    return success(to_comment_admin_item(comment))


@admin_router.delete("/admin/{comment_id}", response_model=ApiResponse[None])
async def delete_admin_comment_endpoint(
    comment_id: int,
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.COMMENT_DELETE))],
) -> ApiResponse[None]:
    comment = await db.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(status_code=404, detail="Comment not found")
    detail = {
        "blog_id": comment.blog_id,
        "nickname": comment.nickname,
        "status": comment.status,
    }
    await delete_comment_cascade(db, comment)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="comment",
        action="delete",
        target_type="comment",
        target_id=comment_id,
        detail=detail,
        ip=log_services.get_client_ip(request),
    )
    return success(None)
