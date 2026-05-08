"""API tests for public category endpoints."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.blog.models import Blog
from src.apps.category.models import Category
from src.apps.photo.models import Photo
from src.apps.user.models import User
from src.core.constants import BlogStatus, CategoryType


async def seed_category_data(db_session: AsyncSession) -> dict[str, int]:
    author = User(username="author", nickname="Author Name", password_hash="hashed")
    empty_blog = Category(type=CategoryType.BLOG, name="Empty", slug="empty", sort=0)
    tech = Category(type=CategoryType.BLOG, name="Tech", slug="tech", sort=1)
    travel = Category(type=CategoryType.PHOTO, name="Travel", slug="travel", sort=2)
    city = Category(type=CategoryType.PHOTO, name="City", slug="city", sort=3)
    db_session.add_all([author, empty_blog, tech, travel, city])
    await db_session.flush()

    now = datetime.now(UTC).replace(tzinfo=None)
    db_session.add_all(
        [
            Blog(
                category_id=tech.id,
                author_id=author.id,
                title="Published One",
                slug="published-one",
                summary="Visible blog",
                content="Visible blog content",
                status=BlogStatus.PUBLISHED,
                published_at=now - timedelta(days=1),
            ),
            Blog(
                category_id=tech.id,
                author_id=author.id,
                title="Published Two",
                slug="published-two",
                summary="Another visible blog",
                content="Another visible blog content",
                status=BlogStatus.PUBLISHED,
                published_at=now - timedelta(days=2),
            ),
            Blog(
                category_id=tech.id,
                author_id=author.id,
                title="Draft Blog",
                slug="draft-blog-category-test",
                summary="Hidden draft",
                content="Hidden draft content",
                status=BlogStatus.DRAFT,
                published_at=now - timedelta(days=3),
            ),
            Blog(
                category_id=tech.id,
                author_id=author.id,
                title="Deleted Blog",
                slug="deleted-blog-category-test",
                summary="Deleted blog",
                content="Deleted blog content",
                status=BlogStatus.PUBLISHED,
                published_at=now - timedelta(days=4),
                deleted_at=now,
            ),
            Photo(
                category_id=travel.id,
                title="Visible Travel",
                image_url="https://cdn.example.com/photos/travel.jpg",
                is_visible=True,
                taken_at=now - timedelta(days=1),
            ),
            Photo(
                category_id=travel.id,
                title="Hidden Travel",
                image_url="https://cdn.example.com/photos/hidden-travel.jpg",
                is_visible=False,
                taken_at=now - timedelta(days=2),
            ),
            Photo(
                category_id=city.id,
                title="Visible City",
                image_url="https://cdn.example.com/photos/city.jpg",
                is_visible=True,
                taken_at=now - timedelta(days=3),
            ),
            Photo(
                category_id=city.id,
                title="Deleted City",
                image_url="https://cdn.example.com/photos/deleted-city.jpg",
                deleted_at=now,
                taken_at=now - timedelta(days=4),
            ),
        ]
    )
    await db_session.commit()

    return {
        "empty_blog": empty_blog.id,
        "tech": tech.id,
        "travel": travel.id,
        "city": city.id,
    }


async def test_list_categories_counts_only_public_content(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_category_data(db_session)

    response = await client.get("/api/v1/categories")

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["message"] == "success"
    items = body["data"]
    assert [item["slug"] for item in items] == ["empty", "tech", "travel", "city"]

    by_slug = {item["slug"]: item for item in items}
    assert by_slug["empty"]["type"] == "blog"
    assert by_slug["empty"]["count"] == 0
    assert by_slug["tech"]["count"] == 2
    assert by_slug["travel"]["count"] == 1
    assert by_slug["city"]["count"] == 1
    assert all(item["description"] is None for item in items)


async def test_list_categories_filters_by_type(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_category_data(db_session)

    blog_response = await client.get("/api/v1/categories", params={"type": "blog"})
    photo_response = await client.get("/api/v1/categories", params={"type": "photo"})

    assert blog_response.status_code == 200
    blog_items = blog_response.json()["data"]
    assert [item["slug"] for item in blog_items] == ["empty", "tech"]
    assert [item["count"] for item in blog_items] == [0, 2]
    assert all(item["type"] == "blog" for item in blog_items)

    assert photo_response.status_code == 200
    photo_items = photo_response.json()["data"]
    assert [item["slug"] for item in photo_items] == ["travel", "city"]
    assert [item["count"] for item in photo_items] == [1, 1]
    assert all(item["type"] == "photo" for item in photo_items)


async def test_list_categories_unknown_type_returns_empty_list(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_category_data(db_session)

    response = await client.get("/api/v1/categories", params={"type": "unknown"})

    assert response.status_code == 200
    assert response.json()["data"] == []
