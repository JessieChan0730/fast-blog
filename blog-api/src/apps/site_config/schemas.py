"""Pydantic schemas for site-config APIs."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PublicSiteConfigRead(BaseModel):
    copyright_text: str | None = Field(default=None, alias="copyrightText")
    icp_record: str | None = Field(default=None, alias="icpRecord")

    model_config = ConfigDict(populate_by_name=True)


class SiteConfigItemRead(BaseModel):
    config_key: str = Field(alias="configKey")
    config_value: str | None = Field(default=None, alias="configValue")
    value_type: str = Field(alias="valueType")
    group: str
    label: str | None = None
    description: str | None = None
    is_secret: bool = Field(alias="isSecret")
    has_value: bool = Field(alias="hasValue")
    sort: int
    updated_at: datetime | None = Field(default=None, alias="updatedAt")

    model_config = ConfigDict(populate_by_name=True)


class SiteConfigUpdateItem(BaseModel):
    config_key: str = Field(alias="configKey")
    config_value: str | None = Field(default=None, alias="configValue")
    clear_secret: bool = Field(default=False, alias="clearSecret")

    model_config = ConfigDict(populate_by_name=True)


class SiteConfigBatchUpdate(BaseModel):
    items: list[SiteConfigUpdateItem]
