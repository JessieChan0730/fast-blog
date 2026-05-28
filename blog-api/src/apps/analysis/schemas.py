"""Pydantic schemas for CMS analysis dashboard APIs."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class CategoryArticleCount(BaseModel):
    category_id: int = Field(alias="categoryId")
    category_name: str = Field(alias="categoryName")
    count: int

    model_config = ConfigDict(populate_by_name=True)


class DailyCountPoint(BaseModel):
    date: date
    count: int


class DailyVisitPoint(BaseModel):
    date: date
    visits: int


class AnalysisOverviewRead(BaseModel):
    article_count: int = Field(alias="articleCount")
    comment_count: int = Field(alias="commentCount")
    total_visits: int = Field(alias="totalVisits")
    today_visits: int = Field(alias="todayVisits")
    category_articles: list[CategoryArticleCount] = Field(alias="categoryArticles")
    heatmap_year: int = Field(alias="heatmapYear")
    heatmap_years: list[int] = Field(alias="heatmapYears")
    post_heatmap: list[DailyCountPoint] = Field(alias="postHeatmap")
    monthly_visits: list[DailyVisitPoint] = Field(alias="monthlyVisits")

    model_config = ConfigDict(populate_by_name=True)
