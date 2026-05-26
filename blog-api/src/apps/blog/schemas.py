"""Pydantic schemas for public blog APIs."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BlogCategoryRead(BaseModel):
    id: int
    name: str
    slug: str
    description: str | None = None
    count: int | None = None

    model_config = ConfigDict(from_attributes=True)


class BlogTagRead(BaseModel):
    id: int
    name: str
    slug: str
    count: int | None = None

    model_config = ConfigDict(from_attributes=True)


class BlogAuthorRead(BaseModel):
    id: int
    name: str
    avatar: str | None = None
    bio: str | None = None


class BlogPostRead(BaseModel):
    id: int
    title: str
    slug: str
    excerpt: str | None = None
    cover: str | None = None
    content: str | None = None
    author: BlogAuthorRead | None = None
    category: BlogCategoryRead | None = None
    tags: list[BlogTagRead] = Field(default_factory=list)
    published_at: datetime | None = Field(default=None, alias="publishedAt")
    updated_at: datetime | None = Field(default=None, alias="updatedAt")
    views: int = 0
    likes: int = 0
    comments: int = 0
    reading_minutes: int = Field(default=0, alias="readingMinutes")

    model_config = ConfigDict(populate_by_name=True)


class BlogSearchResultRead(BaseModel):
    id: int
    title: str
    excerpt: str | None = None


class RelatedBlogRead(BaseModel):
    blog_id: int
    title: str


class PaginatedBlogs(BaseModel):
    list: list[BlogPostRead]
    total: int
    page: int
    page_size: int = Field(alias="pageSize")

    model_config = ConfigDict(populate_by_name=True)


# ---------------------------------------------------------------------------
# Admin schemas
# ---------------------------------------------------------------------------


class BlogAdminCategoryRef(BaseModel):
    id: int
    name: str
    slug: str

    model_config = ConfigDict(from_attributes=True)


class BlogAdminTagRef(BaseModel):
    id: int
    name: str
    slug: str
    color: str | None = None

    model_config = ConfigDict(from_attributes=True)


class BlogAdminAuthorRef(BaseModel):
    id: int
    username: str
    nickname: str | None = None
    avatar: str | None = None

    model_config = ConfigDict(from_attributes=True)


class BlogAdminItem(BaseModel):
    id: int
    title: str
    slug: str
    summary: str | None = None
    content: str
    category_id: int
    category: BlogAdminCategoryRef | None = None
    author: BlogAdminAuthorRef | None = None
    tags: list[BlogAdminTagRef] = Field(default_factory=list)
    status: str
    is_pinned: bool = False
    is_featured: bool = False
    allow_comment: bool = True
    word_count: int = 0
    reading_minutes: int = 0
    views: int = 0
    likes: int = 0
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class PaginatedBlogsAdmin(BaseModel):
    list: list[BlogAdminItem]
    total: int
    page: int
    page_size: int = Field(alias="pageSize")
    has_more: bool = Field(alias="hasMore")

    model_config = ConfigDict(populate_by_name=True)


class BlogAdminCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    category_id: int
    slug: str | None = Field(default=None, max_length=255)
    summary: str | None = Field(default=None, max_length=512)
    status: str = Field(default="draft")
    is_pinned: bool = False
    is_featured: bool = False
    allow_comment: bool = True
    tag_ids: list[int] = Field(default_factory=list)
    published_at: datetime | None = None


class BlogAdminUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = Field(default=None, min_length=1)
    category_id: int | None = None
    slug: str | None = Field(default=None, max_length=255)
    summary: str | None = Field(default=None, max_length=512)
    status: str | None = None
    is_pinned: bool | None = None
    is_featured: bool | None = None
    allow_comment: bool | None = None
    # `None` means "leave tags as-is"; an explicit `[]` clears them.
    tag_ids: list[int] | None = None
    published_at: datetime | None = None
