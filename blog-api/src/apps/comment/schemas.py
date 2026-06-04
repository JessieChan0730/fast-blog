"""Pydantic schemas for public comment APIs.

Field aliases use camelCase so the JSON contract matches the front-end's
existing `Comment` / `CommentCreatePayload` types in `blog-view`.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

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
    server validates that the parent belongs to the same blog and is publicly
    visible.
    """

    parent_id: int | None = Field(default=None, alias="parentId")
    author_name: str = Field(alias="authorName", min_length=1, max_length=64)
    author_email: EmailStr = Field(alias="authorEmail", max_length=128)
    avatar: str | None = Field(default=None, max_length=512)
    content: str = Field(min_length=1, max_length=2000)
    subscribe_reply: bool = Field(default=False, alias="subscribeReply")

    model_config = ConfigDict(populate_by_name=True)


# ---------------------------------------------------------------------------
# Admin schemas
# ---------------------------------------------------------------------------


class CommentAdminItem(BaseModel):
    """A single comment in the admin tree response.

    `children` is recursive so the front-end can render an arbitrarily
    deep reply tree directly through TDesign's tree-mode table.
    """

    id: int
    blog_id: int
    parent_id: int | None = None
    root_id: int | None = None
    nickname: str
    email: str
    avatar: str | None = None
    content: str
    subscribe_reply: bool = False
    is_admin: bool
    status: str
    ip: str | None = None
    user_agent: str | None = None
    created_at: datetime
    updated_at: datetime
    children: list[CommentAdminItem] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


CommentAdminItem.model_rebuild()


class PaginatedCommentsAdmin(BaseModel):
    list: list[CommentAdminItem]
    total: int
    page: int
    page_size: int = Field(alias="pageSize")
    has_more: bool = Field(alias="hasMore")

    model_config = ConfigDict(populate_by_name=True)


class AdminCommentReply(BaseModel):
    """Payload for an admin replying to an existing comment."""

    content: str = Field(min_length=1, max_length=2000)
    subscribe_reply: bool = Field(default=False, alias="subscribeReply")

    model_config = ConfigDict(populate_by_name=True)


class CommentStatusUpdate(BaseModel):
    """Payload for moderating a single comment in the CMS."""

    status: Literal["pending", "approved", "rejected", "spam"]
