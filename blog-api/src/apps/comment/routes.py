"""HTTP routes for public comment APIs.

Comment endpoints sit under the blog they belong to (`/blogs/{blog_id}/comments`)
because that's how the blog-view client addresses them. The router is
mounted at the api root with no prefix; the full path is declared on
each handler.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request, status

from src.apps.blog.services import get_public_blog_by_id
from src.apps.comment.schemas import (
    CommentCreate,
    CommentRead,
    PaginatedComments,
)
from src.apps.comment.services import (
    create_comment,
    list_blog_comments,
    to_comment_read,
)
from src.core.deps import DBSession
from src.core.schemas import ApiResponse, success

router = APIRouter()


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

    items, total = await list_blog_comments(
        db, blog_id=blog_id, page=page, page_size=page_size
    )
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
    blog_id: int,
    payload: CommentCreate,
) -> ApiResponse[CommentRead]:
    blog = await get_public_blog_by_id(db, blog_id)
    if blog is None:
        raise HTTPException(status_code=404, detail="Blog not found")
    if not blog.allow_comment:
        raise HTTPException(
            status_code=403, detail="Comments are disabled for this post"
        )

    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    comment = await create_comment(
        db,
        blog_id=blog_id,
        payload=payload,
        ip=ip,
        user_agent=user_agent,
    )
    return success(to_comment_read(comment))
