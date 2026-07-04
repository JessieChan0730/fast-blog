"""Pydantic schemas for CMS backend routes."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CmsRouteMeta(BaseModel):
    title: str
    enTitle: str | None = None
    accessCodes: list[str] | None = None
    affixTab: bool | None = None
    hideInMenu: bool | None = None
    icon: str | None = None
    keepAlive: bool | None = None
    order: int | None = None


class CmsRouteRead(BaseModel):
    name: str
    path: str
    component: str | None = None
    meta: CmsRouteMeta
    children: list[CmsRouteRead] = Field(default_factory=list)


class CmsMenuRead(BaseModel):
    id: int
    parent_id: int | None = None
    name: str
    path: str
    component: str | None = None
    title: str
    en_title: str | None = None
    icon: str | None = None
    order: int
    enabled: bool
    affix_tab: bool
    keep_alive: bool
    hide_in_menu: bool
    access_codes: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    children: list[CmsMenuRead] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class CmsMenuWriteBase(BaseModel):
    parent_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=64)
    path: str | None = Field(default=None, min_length=1, max_length=255)
    component: str | None = Field(default=None, max_length=255)
    title: str | None = Field(default=None, min_length=1, max_length=64)
    en_title: str | None = Field(default=None, max_length=64)
    icon: str | None = Field(default=None, max_length=128)
    order: int | None = None
    enabled: bool | None = None
    affix_tab: bool | None = None
    keep_alive: bool | None = None
    hide_in_menu: bool | None = None
    access_codes: list[str] | None = None


class CmsMenuCreate(CmsMenuWriteBase):
    name: str = Field(..., min_length=1, max_length=64)
    path: str = Field(..., min_length=1, max_length=255)
    title: str = Field(..., min_length=1, max_length=64)
    enabled: bool = True
    affix_tab: bool = False
    keep_alive: bool = False
    hide_in_menu: bool = False
    access_codes: list[str] = Field(default_factory=list)


class CmsMenuUpdate(CmsMenuWriteBase):
    pass
