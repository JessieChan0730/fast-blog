"""API tests for CMS analysis dashboard endpoints."""

from __future__ import annotations

from calendar import isleap
from datetime import UTC, datetime, time, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.blog.models import Blog, BlogStat
from src.apps.category.models import Category
from src.apps.comment.models import Comment
from src.apps.user.models import User
from src.core.config import settings
from src.core.constants import BlogStatus, CategoryType, CommentStatus
from src.core.security import create_access_token

API = settings.APP_PREFIX


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _data(response) -> dict:
    body = response.json()
    assert body["code"] == 200
    return body["data"]


def _at(day, hour: int = 12) -> datetime:
    return datetime.combine(day, time(hour=hour))


async def _seed_analysis_data(db: AsyncSession) -> dict[str, object]:
    today = datetime.now(UTC).date()
    author = User(username="analysis-author", password_hash="hashed")
    admin = User(username="analysis-admin", password_hash="hashed", is_super=True)
    tech = Category(type=CategoryType.BLOG, name="Tech", slug="tech", sort=1)
    life = Category(type=CategoryType.BLOG, name="Life", slug="life", sort=2)
    photo = Category(type=CategoryType.PHOTO, name="Travel", slug="travel", sort=1)
    db.add_all([author, admin, tech, life, photo])
    await db.flush()

    today_post = Blog(
        category_id=tech.id,
        author_id=author.id,
        title="Today Post",
        slug="today-post",
        summary="Today",
        content="Today content",
        status=BlogStatus.DRAFT,
        created_at=_at(today),
        updated_at=_at(today),
        stat=BlogStat(view_count=10, like_count=0),
    )
    yesterday_post = Blog(
        category_id=tech.id,
        author_id=author.id,
        title="Yesterday Post",
        slug="yesterday-post",
        summary="Yesterday",
        content="Yesterday content",
        status=BlogStatus.PUBLISHED,
        created_at=_at(today - timedelta(days=1)),
        updated_at=_at(today - timedelta(days=1)),
        published_at=_at(today - timedelta(days=1)),
        stat=BlogStat(view_count=30, like_count=0),
    )
    life_post = Blog(
        category_id=life.id,
        author_id=author.id,
        title="Life Post",
        slug="life-post",
        summary="Life",
        content="Life content",
        status=BlogStatus.PUBLISHED,
        created_at=_at(today - timedelta(days=10)),
        updated_at=_at(today - timedelta(days=10)),
        published_at=_at(today - timedelta(days=10)),
        stat=BlogStat(view_count=5, like_count=0),
    )
    old_post = Blog(
        category_id=life.id,
        author_id=author.id,
        title="Old Post",
        slug="old-post",
        summary="Old",
        content="Old content",
        status=BlogStatus.PUBLISHED,
        created_at=_at(today - timedelta(days=400)),
        updated_at=_at(today - timedelta(days=400)),
        published_at=_at(today - timedelta(days=400)),
        stat=BlogStat(view_count=7, like_count=0),
    )
    deleted_post = Blog(
        category_id=tech.id,
        author_id=author.id,
        title="Deleted Post",
        slug="deleted-post",
        summary="Deleted",
        content="Deleted content",
        status=BlogStatus.PUBLISHED,
        created_at=_at(today),
        updated_at=_at(today),
        published_at=_at(today),
        deleted_at=_at(today),
        stat=BlogStat(view_count=99, like_count=0),
    )
    db.add_all([today_post, yesterday_post, life_post, old_post, deleted_post])
    await db.flush()

    db.add_all(
        [
            Comment(
                blog_id=today_post.id,
                nickname="Alice",
                email="alice@example.com",
                content="First",
                status=CommentStatus.APPROVED,
            ),
            Comment(
                blog_id=yesterday_post.id,
                nickname="Bob",
                email="bob@example.com",
                content="Second",
                status=CommentStatus.PENDING,
            ),
            Comment(
                blog_id=deleted_post.id,
                nickname="Carol",
                email="carol@example.com",
                content="Third",
                status=CommentStatus.REJECTED,
            ),
        ]
    )
    await db.commit()

    return {"admin": admin, "today": today}


async def test_analysis_overview_requires_auth(client: AsyncClient) -> None:
    response = await client.get(f"{API}/analysis/overview")

    assert response.status_code == 401


async def test_analysis_overview_returns_existing_data_aggregates(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    seed = await _seed_analysis_data(db_session)

    response = await client.get(
        f"{API}/analysis/overview",
        headers=_auth(seed["admin"]),
    )

    assert response.status_code == 200
    data = _data(response)
    today = seed["today"]
    old_day = today - timedelta(days=400)
    assert data["articleCount"] == 4
    assert data["commentCount"] == 3
    assert data["totalVisits"] == 52
    assert data["todayVisits"] == 0
    assert data["heatmapYear"] == today.year
    assert data["heatmapYears"] == sorted({today.year, old_day.year}, reverse=True)
    assert data["categoryArticles"] == [
        {"categoryId": 1, "categoryName": "Tech", "count": 2},
        {"categoryId": 2, "categoryName": "Life", "count": 2},
    ]

    assert len(data["monthlyVisits"]) == 30
    assert all(point["visits"] == 0 for point in data["monthlyVisits"])

    heatmap = {point["date"]: point["count"] for point in data["postHeatmap"]}
    expected_days = 366 if isleap(today.year) else 365
    assert len(data["postHeatmap"]) == expected_days
    assert heatmap[today.isoformat()] == 1
    assert heatmap[(today - timedelta(days=1)).isoformat()] == 1
    assert heatmap[(today - timedelta(days=10)).isoformat()] == 1
    assert old_day.isoformat() not in heatmap


async def test_analysis_overview_supports_heatmap_year_filter(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    seed = await _seed_analysis_data(db_session)
    old_day = seed["today"] - timedelta(days=400)

    response = await client.get(
        f"{API}/analysis/overview",
        headers=_auth(seed["admin"]),
        params={"year": old_day.year},
    )

    assert response.status_code == 200
    data = _data(response)
    assert data["heatmapYear"] == old_day.year
    expected_days = 366 if isleap(old_day.year) else 365
    assert len(data["postHeatmap"]) == expected_days

    heatmap = {point["date"]: point["count"] for point in data["postHeatmap"]}
    assert heatmap[old_day.isoformat()] == 1
    assert seed["today"].isoformat() not in heatmap
