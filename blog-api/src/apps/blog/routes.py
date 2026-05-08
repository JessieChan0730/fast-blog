"""HTTP routes for public blog APIs."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from src.apps.blog.schemas import (
    BlogPostRead,
    BlogSearchResultRead,
    PaginatedBlogs,
    RelatedBlogRead,
)
from src.apps.blog.services import (
    get_approved_comment_counts,
    get_public_blog_by_id,
    list_blogs,
    list_related_blogs,
    search_blogs,
    to_blog_post_read,
    to_blog_search_result_read,
    to_related_blog_read,
)
from src.core.deps import DBSession
from src.core.schemas import ApiResponse, success

router = APIRouter()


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
    comment_counts = await get_approved_comment_counts(
        db, (blog.id for blog in items)
    )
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
async def get_blog_detail_endpoint(
    db: DBSession, blog_id: int
) -> ApiResponse[BlogPostRead]:
    blog = await get_public_blog_by_id(db, blog_id)
    if blog is None:
        raise HTTPException(status_code=404, detail="Blog not found")

    comment_counts = await get_approved_comment_counts(db, [blog.id])
    return success(
        to_blog_post_read(blog, comment_count=comment_counts.get(blog.id, 0))
    )


@router.get("/{blog_id}/related", response_model=ApiResponse[list[RelatedBlogRead]])
async def list_related_blogs_endpoint(
    db: DBSession, blog_id: int
) -> ApiResponse[list[RelatedBlogRead]]:
    blog = await get_public_blog_by_id(db, blog_id)
    if blog is None:
        raise HTTPException(status_code=404, detail="Blog not found")

    items = await list_related_blogs(db, blog=blog)
    return success([to_related_blog_read(related) for related in items])
