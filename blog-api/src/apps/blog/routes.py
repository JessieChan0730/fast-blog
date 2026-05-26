"""HTTP routes for public blog APIs and admin CRUD."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from src.apps.blog.schemas import (
    BlogAdminCreate,
    BlogAdminItem,
    BlogAdminUpdate,
    BlogPostRead,
    BlogSearchResultRead,
    PaginatedBlogs,
    PaginatedBlogsAdmin,
    RelatedBlogRead,
)
from src.apps.blog.services import (
    create_blog,
    get_admin_blog,
    get_public_blog_by_id,
    get_visible_comment_counts,
    list_admin_blogs,
    list_blogs,
    list_related_blogs,
    search_blogs,
    soft_delete_blog,
    to_blog_admin_item,
    to_blog_post_read,
    to_blog_search_result_read,
    to_related_blog_read,
    update_blog,
)
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()


# ---------------------------------------------------------------------------
# Admin endpoints — declared before public `/{blog_id}` so that the explicit
# `/admin` literal stays unambiguous regardless of route ordering.
# ---------------------------------------------------------------------------


@router.post("", response_model=ApiResponse[BlogAdminItem])
async def create_blog_endpoint(
    payload: BlogAdminCreate,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.ARTICLE_CREATE))],
) -> ApiResponse[BlogAdminItem]:
    item = await create_blog(db, payload, author_id=current_user.id)
    return success(item)


@router.get("/admin", response_model=ApiResponse[PaginatedBlogsAdmin])
async def list_admin_blogs_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.ARTICLE_READ))],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, alias="pageSize", ge=1, le=100),
    q: str | None = Query(None),
    status: str | None = Query(None),
    category_id: int | None = Query(None, alias="categoryId"),
) -> ApiResponse[PaginatedBlogsAdmin]:
    items, total = await list_admin_blogs(
        db,
        page=page,
        page_size=page_size,
        q=q,
        status_filter=status,
        category_id=category_id,
    )
    return success(
        PaginatedBlogsAdmin(
            list=[to_blog_admin_item(blog) for blog in items],
            total=total,
            page=page,
            page_size=page_size,
            has_more=page * page_size < total,
        )
    )


@router.get("/admin/{blog_id}", response_model=ApiResponse[BlogAdminItem])
async def get_admin_blog_endpoint(
    blog_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.ARTICLE_READ))],
) -> ApiResponse[BlogAdminItem]:
    blog = await get_admin_blog(db, blog_id)
    return success(to_blog_admin_item(blog))


@router.patch("/{blog_id}", response_model=ApiResponse[BlogAdminItem])
async def update_blog_endpoint(
    blog_id: int,
    payload: BlogAdminUpdate,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.ARTICLE_UPDATE))],
) -> ApiResponse[BlogAdminItem]:
    blog = await get_admin_blog(db, blog_id)
    item = await update_blog(blog=blog, db=db, payload=payload)
    return success(item)


@router.delete("/{blog_id}", response_model=ApiResponse[None])
async def delete_blog_endpoint(
    blog_id: int,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.ARTICLE_DELETE))],
) -> ApiResponse[None]:
    blog = await get_admin_blog(db, blog_id)
    await soft_delete_blog(db, blog)
    return success(None)


# ---------------------------------------------------------------------------
# Public endpoints
# ---------------------------------------------------------------------------


@router.get("", response_model=ApiResponse[PaginatedBlogs])
async def list_blogs_endpoint(
    db: DBSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, alias="pageSize", ge=1, le=100),
    category_id: int | None = Query(None, alias="categoryId"),
    tag: str | None = Query(None),
) -> ApiResponse[PaginatedBlogs]:
    items, total = await list_blogs(
        db,
        page=page,
        page_size=page_size,
        category_id=category_id,
        tag=tag,
    )
    comment_counts = await get_visible_comment_counts(db, (blog.id for blog in items))
    return success(
        PaginatedBlogs(
            list=[
                to_blog_post_read(
                    blog,
                    comment_count=comment_counts.get(blog.id, 0),
                )
                for blog in items
            ],
            total=total,
            page=page,
            page_size=page_size,
        )
    )


@router.get("/search", response_model=ApiResponse[list[BlogSearchResultRead]])
async def search_blogs_endpoint(
    db: DBSession,
    q: str = Query(""),
    limit: int = Query(10, ge=1, le=50),
) -> ApiResponse[list[BlogSearchResultRead]]:
    items = await search_blogs(db, q=q, limit=limit)
    return success([to_blog_search_result_read(blog) for blog in items])


@router.get("/{blog_id}", response_model=ApiResponse[BlogPostRead])
async def get_blog_detail_endpoint(db: DBSession, blog_id: int) -> ApiResponse[BlogPostRead]:
    blog = await get_public_blog_by_id(db, blog_id)
    if blog is None:
        raise HTTPException(status_code=404, detail="Blog not found")

    comment_counts = await get_visible_comment_counts(db, [blog.id])
    return success(to_blog_post_read(blog, comment_count=comment_counts.get(blog.id, 0)))


@router.get("/{blog_id}/related", response_model=ApiResponse[list[RelatedBlogRead]])
async def list_related_blogs_endpoint(
    db: DBSession, blog_id: int
) -> ApiResponse[list[RelatedBlogRead]]:
    blog = await get_public_blog_by_id(db, blog_id)
    if blog is None:
        raise HTTPException(status_code=404, detail="Blog not found")

    items = await list_related_blogs(db, blog=blog)
    return success([to_related_blog_read(related) for related in items])
