"""Aggregation helpers for the CMS analysis dashboard."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.analysis.schemas import (
    AnalysisOverviewRead,
    CategoryArticleCount,
    DailyCountPoint,
    DailyVisitPoint,
)
from src.apps.blog.models import Blog, BlogStat
from src.apps.category.models import Category
from src.apps.comment.models import Comment
from src.core.constants import CategoryType


def _as_date(value: Any):
    if hasattr(value, "date"):
        return value.date()
    if isinstance(value, str):
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    return value


def _date_range(end_date, days: int):
    start_date = end_date - timedelta(days=days - 1)
    return [start_date + timedelta(days=index) for index in range(days)]


def _date_span(start_date: date, end_date: date) -> list[date]:
    days = (end_date - start_date).days + 1
    return [start_date + timedelta(days=index) for index in range(days)]


async def get_analysis_overview(
    db: AsyncSession,
    *,
    heatmap_year: int | None = None,
) -> AnalysisOverviewRead:
    today = datetime.now(UTC).date()
    selected_year = heatmap_year or today.year
    heatmap_days = _date_span(date(selected_year, 1, 1), date(selected_year, 12, 31))
    monthly_days = _date_range(today, 30)
    heatmap_start = datetime.combine(heatmap_days[0], time.min)
    heatmap_end = datetime.combine(date(selected_year + 1, 1, 1), time.min)

    article_count = int(
        (
            await db.execute(
                select(func.count(Blog.id)).where(Blog.deleted_at.is_(None)),
            )
        ).scalar_one()
        or 0
    )
    comment_count = int((await db.execute(select(func.count(Comment.id)))).scalar_one() or 0)
    total_visits = int(
        (
            await db.execute(
                select(func.coalesce(func.sum(BlogStat.view_count), 0))
                .join(Blog, Blog.id == BlogStat.blog_id)
                .where(Blog.deleted_at.is_(None))
            )
        ).scalar_one()
        or 0
    )

    category_rows = (
        await db.execute(
            select(
                Category.id,
                Category.name,
                func.count(Blog.id).label("article_count"),
            )
            .outerjoin(
                Blog,
                and_(
                    Blog.category_id == Category.id,
                    Blog.deleted_at.is_(None),
                ),
            )
            .where(Category.type == CategoryType.BLOG)
            .group_by(Category.id, Category.name, Category.sort)
            .order_by(Category.sort.asc(), Category.id.asc())
        )
    ).all()

    year_expr = func.extract("year", Blog.created_at)
    year_rows = (
        await db.execute(
            select(year_expr).where(Blog.deleted_at.is_(None)).distinct().order_by(year_expr.desc())
        )
    ).scalars()
    heatmap_years = sorted({selected_year, *(int(year) for year in year_rows)}, reverse=True)

    heatmap_rows = (
        await db.execute(
            select(func.date(Blog.created_at), func.count(Blog.id))
            .where(
                Blog.deleted_at.is_(None),
                Blog.created_at >= heatmap_start,
                Blog.created_at < heatmap_end,
            )
            .group_by(func.date(Blog.created_at))
        )
    ).all()
    heatmap_counts = {_as_date(day): int(count or 0) for day, count in heatmap_rows}

    return AnalysisOverviewRead(
        article_count=article_count,
        comment_count=comment_count,
        total_visits=total_visits,
        today_visits=0,
        category_articles=[
            CategoryArticleCount(
                category_id=category_id,
                category_name=category_name,
                count=int(count or 0),
            )
            for category_id, category_name, count in category_rows
        ],
        heatmap_year=selected_year,
        heatmap_years=heatmap_years,
        post_heatmap=[
            DailyCountPoint(date=day, count=heatmap_counts.get(day, 0)) for day in heatmap_days
        ],
        monthly_visits=[DailyVisitPoint(date=day, visits=0) for day in monthly_days],
    )
