"""Pydantic schemas for photo APIs (public + admin)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PhotoReadImage(BaseModel):
    src: str
    thumb: str | None = None
    width: int | None = None
    height: int | None = None


class PhotoRead(BaseModel):
    id: int
    src: str
    thumb: str | None = None
    width: int | None = None
    height: int | None = None
    title: str | None = None
    description: str | None = None
    taken_at: datetime | None = Field(default=None, alias="takenAt")
    location: str | None = None
    tags: list[str] = Field(default_factory=list)
    images: list[PhotoReadImage] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)


class PaginatedPhotos(BaseModel):
    list: list[PhotoRead]
    total: int
    page: int
    page_size: int = Field(alias="pageSize")
    has_more: bool = Field(alias="hasMore")

    model_config = ConfigDict(populate_by_name=True)


# ---------------------------------------------------------------------------
# Admin schemas
# ---------------------------------------------------------------------------


class PhotoCategoryRef(BaseModel):
    id: int
    name: str
    slug: str

    model_config = ConfigDict(from_attributes=True)


class PhotoTagRef(BaseModel):
    id: int
    name: str
    slug: str
    color: str | None = None

    model_config = ConfigDict(from_attributes=True)


class PhotoImageItem(BaseModel):
    id: int
    image_url: str
    thumbnail_url: str | None = None
    width: int | None = None
    height: int | None = None
    size_bytes: int | None = None
    mime_type: str | None = None
    sort: int = 0

    model_config = ConfigDict(from_attributes=True)


class PhotoImagePayload(BaseModel):
    image_url: str = Field(..., min_length=1, max_length=512)
    thumbnail_url: str | None = Field(default=None, max_length=512)
    width: int | None = Field(default=None, ge=0)
    height: int | None = Field(default=None, ge=0)
    size_bytes: int | None = Field(default=None, ge=0)
    mime_type: str | None = Field(default=None, max_length=64)
    sort: int = Field(default=0, ge=0)


class PhotoAdminItem(BaseModel):
    id: int
    category_id: int | None = None
    category: PhotoCategoryRef | None = None
    title: str
    description: str | None = None
    image_url: str
    thumbnail_url: str | None = None
    width: int | None = None
    height: int | None = None
    size_bytes: int | None = None
    mime_type: str | None = None
    location: str | None = None
    taken_at: datetime | None = None
    is_visible: bool = True
    sort: int = 0
    tags: list[PhotoTagRef] = Field(default_factory=list)
    images: list[PhotoImageItem] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaginatedPhotosAdmin(BaseModel):
    list: list[PhotoAdminItem]
    total: int
    page: int
    page_size: int = Field(alias="pageSize")
    has_more: bool = Field(alias="hasMore")

    model_config = ConfigDict(populate_by_name=True)


class PhotoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=128)
    image_url: str | None = Field(default=None, min_length=1, max_length=512)
    thumbnail_url: str | None = Field(default=None, max_length=512)
    images: list[PhotoImagePayload] | None = None
    description: str | None = Field(default=None, max_length=512)
    category_id: int | None = None
    tag_ids: list[int] = Field(default_factory=list)
    width: int | None = Field(default=None, ge=0)
    height: int | None = Field(default=None, ge=0)
    size_bytes: int | None = Field(default=None, ge=0)
    mime_type: str | None = Field(default=None, max_length=64)
    location: str | None = Field(default=None, max_length=128)
    taken_at: datetime | None = None
    is_visible: bool = True
    sort: int = Field(default=0, ge=0)


class PhotoUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=128)
    image_url: str | None = Field(default=None, min_length=1, max_length=512)
    thumbnail_url: str | None = Field(default=None, max_length=512)
    images: list[PhotoImagePayload] | None = None
    description: str | None = Field(default=None, max_length=512)
    category_id: int | None = None
    # `None` means "leave tags as-is"; an explicit `[]` clears them.
    tag_ids: list[int] | None = None
    width: int | None = Field(default=None, ge=0)
    height: int | None = Field(default=None, ge=0)
    size_bytes: int | None = Field(default=None, ge=0)
    mime_type: str | None = Field(default=None, max_length=64)
    location: str | None = Field(default=None, max_length=128)
    taken_at: datetime | None = None
    is_visible: bool | None = None
    sort: int | None = Field(default=None, ge=0)
