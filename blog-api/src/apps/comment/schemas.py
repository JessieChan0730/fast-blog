"""Pydantic schemas for public comment APIs.

Field aliases use camelCase so the JSON contract matches the front-end's
existing `Comment` / `CommentCreatePayload` types in `blog-view`.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CommentAuthorRead(BaseModel):
    name: str
    avatar: str | None = None


class CommentRead(BaseModel):
    id: int
    post_id: int = Field(alias="postId")
    parent_id: int | None = Field(default=None, alias="parentId")
    author: CommentAuthorRead
    content: str
    created_at: datetime = Field(alias="createdAt")
    children: list[CommentRead] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)


CommentRead.model_rebuild()


class PaginatedComments(BaseModel):
    list: list[CommentRead]
    total: int
    page: int
    page_size: int = Field(alias="pageSize")

    model_config = ConfigDict(populate_by_name=True)


class CommentCreate(BaseModel):
    """Payload for creating a top-level comment or a reply.

    `parent_id` is omitted (or null) for top-level comments. When set, the
    server validates that the parent belongs to the same blog and is
    currently approved.
    """

    parent_id: int | None = Field(default=None, alias="parentId")
    author_name: str = Field(alias="authorName", min_length=1, max_length=64)
    author_email: EmailStr = Field(alias="authorEmail", max_length=128)
    avatar: str | None = Field(default=None, max_length=512)
    content: str = Field(min_length=1, max_length=2000)
    subscribe_reply: bool = Field(default=False, alias="subscribeReply")

    model_config = ConfigDict(populate_by_name=True)
