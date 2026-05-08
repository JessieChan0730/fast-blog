"""Pydantic schemas for public site-config APIs."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class PublicSiteConfigRead(BaseModel):
    copyright_text: str | None = Field(default=None, alias="copyrightText")
    icp_record: str | None = Field(default=None, alias="icpRecord")

    model_config = ConfigDict(populate_by_name=True)
