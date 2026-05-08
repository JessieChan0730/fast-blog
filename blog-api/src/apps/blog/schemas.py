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
