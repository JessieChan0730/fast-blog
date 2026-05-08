"""API tests for public photo endpoints."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.category.models import Category
from src.apps.photo.models import Photo
from src.apps.tag.models import Tag
from src.core.constants import CategoryType


async def seed_photo_data(db_session: AsyncSession) -> dict[str, int]:
    travel = Category(type=CategoryType.PHOTO, name="Travel", slug="travel", sort=1)
    city = Category(type=CategoryType.PHOTO, name="City", slug="city", sort=2)
    blog_cat = Category(type=CategoryType.BLOG, name="Tech", slug="tech", sort=1)
    nature = Tag(name="Nature", slug="nature")
    photography = Tag(name="Photography", slug="photography")
    urban = Tag(name="Urban", slug="urban")
    db_session.add_all([travel, city, blog_cat, nature, photography, urban])
    await db_session.flush()

    now = datetime.now(UTC).replace(tzinfo=None)
    first = Photo(
        category_id=travel.id,
        title="Alpine Lake",
        description="Blue water under snowy peaks",
        image_url="https://cdn.example.com/photos/alpine.jpg",
        thumbnail_url="https://cdn.example.com/photos/alpine-thumb.jpg",
        width=1600,
        height=1200,
        location="Banff",
        taken_at=now - timedelta(days=1),
        sort=1,
        tags=[nature, photography],
    )
    second = Photo(
        category_id=city.id,
        title="City Sunset",
        description="Warm evening light",
        image_url="https://cdn.example.com/photos/city.jpg",
        thumbnail_url=None,
        width=1200,
        height=1600,
        location="Shanghai",
        taken_at=now - timedelta(days=2),
        sort=2,
        tags=[urban, photography],
    )
    third = Photo(
        category_id=travel.id,
        title="Mountain Path",
        image_url="https://cdn.example.com/photos/path.jpg",
        taken_at=now - timedelta(days=3),
        sort=3,
        tags=[nature],
    )
    hidden = Photo(
        category_id=travel.id,
        title="Hidden",
        image_url="https://cdn.example.com/photos/hidden.jpg",
        is_visible=False,
        taken_at=now,
        sort=0,
    )
    deleted = Photo(
        category_id=city.id,
        title="Deleted",
        image_url="https://cdn.example.com/photos/deleted.jpg",
        deleted_at=now,
        taken_at=now,
        sort=0,
    )
    db_session.add_all([first, second, third, hidden, deleted])
    await db_session.commit()

    return {
        "travel": travel.id,
        "city": city.id,
        "blog_category": blog_cat.id,
        "first": first.id,
        "second": second.id,
        "third": third.id,
        "hidden": hidden.id,
        "deleted": deleted.id,
    }


async def test_list_photos_paginates_and_maps_frontend_fields(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_photo_data(db_session)

    response = await client.get("/api/v1/photos", params={"page": 1, "pageSize": 2})

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["message"] == "success"
    data = body["data"]
    assert data["total"] == 3
    assert data["page"] == 1
    assert data["pageSize"] == 2
    assert data["hasMore"] is True
    assert [item["id"] for item in data["list"]] == [ids["first"], ids["second"]]

    first = data["list"][0]
    assert first["src"] == "https://cdn.example.com/photos/alpine.jpg"
    assert first["thumb"] == "https://cdn.example.com/photos/alpine-thumb.jpg"
    assert first["width"] == 1600
    assert first["height"] == 1200
    assert first["title"] == "Alpine Lake"
    assert first["description"] == "Blue water under snowy peaks"
    assert first["takenAt"] is not None
    assert first["location"] == "Banff"
    assert sorted(first["tags"]) == ["nature", "photography"]


async def test_list_photos_filters_by_category_and_public_visibility(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_photo_data(db_session)

    response = await client.get(
        "/api/v1/photos",
        params={"categoryId": ids["travel"], "page": 1, "pageSize": 10},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["total"] == 2
    assert data["hasMore"] is False
    assert [item["id"] for item in data["list"]] == [ids["first"], ids["third"]]
    assert ids["hidden"] not in [item["id"] for item in data["list"]]
    assert ids["deleted"] not in [item["id"] for item in data["list"]]


async def test_list_photos_second_page_has_no_more(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_photo_data(db_session)

    response = await client.get("/api/v1/photos", params={"page": 2, "pageSize": 2})

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["total"] == 3
    assert data["page"] == 2
    assert data["pageSize"] == 2
    assert data["hasMore"] is False
    assert [item["id"] for item in data["list"]] == [ids["third"]]


async def test_photo_categories_return_visible_photo_counts(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_photo_data(db_session)

    response = await client.get("/api/v1/categories", params={"type": "photo"})

    assert response.status_code == 200
    items = response.json()["data"]
    assert [item["slug"] for item in items] == ["travel", "city"]
    assert all(item["type"] == "photo" for item in items)

    by_id = {item["id"]: item for item in items}
    assert by_id[ids["travel"]]["count"] == 2
    assert by_id[ids["city"]]["count"] == 1

    all_response = await client.get("/api/v1/categories")
    assert all_response.status_code == 200
    all_items = all_response.json()["data"]
    blog_item = next(item for item in all_items if item["id"] == ids["blog_category"])
    assert blog_item["type"] == "blog"
    assert blog_item["count"] == 0
