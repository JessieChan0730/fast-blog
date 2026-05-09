"""API tests for public blog/category endpoints."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.blog.models import Blog, BlogStat
from src.apps.category.models import Category
from src.apps.comment.models import Comment
from src.apps.tag.models import Tag
from src.apps.user.models import User
from src.core.constants import BlogStatus, CategoryType, CommentStatus


async def seed_blog_data(db_session: AsyncSession) -> dict[str, int]:
    author = User(username="author", nickname="Author Name", password_hash="hashed")
    blog_cat = Category(type=CategoryType.BLOG, name="Tech", slug="tech", sort=1)
    note_cat = Category(type=CategoryType.BLOG, name="Notes", slug="notes", sort=2)
    photo_cat = Category(type=CategoryType.PHOTO, name="Travel", slug="travel", sort=1)
    fastapi = Tag(name="FastAPI", slug="fastapi")
    python = Tag(name="Python", slug="python")
    docker = Tag(name="Docker", slug="docker")
    db_session.add_all([author, blog_cat, note_cat, photo_cat, fastapi, python, docker])
    await db_session.flush()

    now = datetime.now(UTC).replace(tzinfo=None)
    published_primary = Blog(
        category_id=blog_cat.id,
        author_id=author.id,
        title="FastAPI Dependency Injection",
        slug="fastapi-di",
        summary="Dependency injection deep dive",
        content="Primary blog content",
        status=BlogStatus.PUBLISHED,
        is_pinned=True,
        reading_minutes=12,
        published_at=now - timedelta(days=1),
        tags=[fastapi, python],
        stat=BlogStat(view_count=123, like_count=7),
    )
    published_related = Blog(
        category_id=blog_cat.id,
        author_id=author.id,
        title="FastAPI Testing",
        slug="fastapi-testing",
        summary="Testing FastAPI apps",
        content="Related content",
        status=BlogStatus.PUBLISHED,
        published_at=now - timedelta(days=2),
        tags=[fastapi],
        stat=BlogStat(view_count=45, like_count=2),
    )
    published_other = Blog(
        category_id=note_cat.id,
        author_id=author.id,
        title="Docker Notes",
        slug="docker-notes",
        summary="Keyword for containers",
        content="Other content",
        status=BlogStatus.PUBLISHED,
        published_at=now - timedelta(days=3),
        tags=[docker],
        stat=BlogStat(view_count=9, like_count=0),
    )
    draft_blog = Blog(
        category_id=blog_cat.id,
        author_id=author.id,
        title="Draft Blog",
        slug="draft-blog",
        summary="Should not be visible",
        content="Draft content",
        status=BlogStatus.DRAFT,
        published_at=now - timedelta(days=4),
    )
    deleted_blog = Blog(
        category_id=blog_cat.id,
        author_id=author.id,
        title="Deleted Blog",
        slug="deleted-blog",
        summary="Should not be visible",
        content="Deleted content",
        status=BlogStatus.PUBLISHED,
        published_at=now - timedelta(days=5),
        deleted_at=now - timedelta(hours=1),
    )
    db_session.add_all(
        [
            published_primary,
            published_related,
            published_other,
            draft_blog,
            deleted_blog,
        ]
    )
    await db_session.flush()

    approved = Comment(
        blog_id=published_primary.id,
        nickname="Alice",
        email="alice@example.com",
        content="Approved",
        status=CommentStatus.APPROVED,
    )
    pending = Comment(
        blog_id=published_primary.id,
        nickname="Bob",
        email="bob@example.com",
        content="Pending",
        status=CommentStatus.PENDING,
    )
    rejected = Comment(
        blog_id=published_primary.id,
        nickname="Mallory",
        email="mallory@example.com",
        content="Rejected",
        status=CommentStatus.REJECTED,
    )
    spam = Comment(
        blog_id=published_primary.id,
        nickname="Spambot",
        email="spam@example.com",
        content="Spam",
        status=CommentStatus.SPAM,
    )
    db_session.add_all([approved, pending, rejected, spam])
    await db_session.commit()

    return {
        "primary": published_primary.id,
        "related": published_related.id,
        "other": published_other.id,
        "blog_category": blog_cat.id,
        "note_category": note_cat.id,
        "photo_category": photo_cat.id,
        "draft": draft_blog.id,
        "deleted": deleted_blog.id,
    }


async def test_list_blogs_paginates_and_filters(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_blog_data(db_session)

    response = await client.get(
        "/api/v1/blogs",
        params={"page": 1, "pageSize": 2, "categoryId": ids["blog_category"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["message"] == "success"
    assert body["data"]["total"] == 2
    assert body["data"]["page"] == 1
    assert body["data"]["pageSize"] == 2
    assert [item["id"] for item in body["data"]["list"]] == [
        ids["primary"],
        ids["related"],
    ]
    assert body["data"]["list"][0]["views"] == 123
    assert body["data"]["list"][0]["likes"] == 7
    assert body["data"]["list"][0]["comments"] == 2


async def test_list_blogs_filters_by_tag(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_blog_data(db_session)

    tag_response = await client.get("/api/v1/blogs", params={"tag": "docker"})
    assert tag_response.status_code == 200
    tag_items = tag_response.json()["data"]["list"]
    assert [item["slug"] for item in tag_items] == ["docker-notes"]


async def test_search_blogs_returns_lightweight_results(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_blog_data(db_session)

    response = await client.get("/api/v1/blogs/search", params={"q": "deep dive"})

    assert response.status_code == 200
    items = response.json()["data"]
    assert items == [
        {
            "id": ids["primary"],
            "title": "FastAPI Dependency Injection",
            "excerpt": "Dependency injection deep dive",
        }
    ]


async def test_search_blogs_hides_unpublished_posts_and_respects_limit(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_blog_data(db_session)

    limited_response = await client.get(
        "/api/v1/blogs/search", params={"q": "FastAPI", "limit": 1}
    )
    assert limited_response.status_code == 200
    limited_items = limited_response.json()["data"]
    assert len(limited_items) == 1
    assert limited_items[0]["title"] == "FastAPI Dependency Injection"

    hidden_response = await client.get(
        "/api/v1/blogs/search", params={"q": "Should not be visible"}
    )
    assert hidden_response.status_code == 200
    assert hidden_response.json()["data"] == []

    empty_response = await client.get("/api/v1/blogs/search", params={"q": "   "})
    assert empty_response.status_code == 200
    assert empty_response.json()["data"] == []


async def test_blog_detail_returns_mapped_fields(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_blog_data(db_session)

    response = await client.get(f"/api/v1/blogs/{ids['primary']}")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["id"] == ids["primary"]
    assert data["title"] == "FastAPI Dependency Injection"
    assert data["excerpt"] == "Dependency injection deep dive"
    assert data["content"] == "Primary blog content"
    assert data["author"]["name"] == "Author Name"
    assert data["category"]["slug"] == "tech"
    assert sorted(tag["slug"] for tag in data["tags"]) == ["fastapi", "python"]
    assert data["readingMinutes"] == 12
    assert data["comments"] == 2

# 测试异常结构是否正常
async def test_blog_detail_hides_draft_and_deleted_posts(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_blog_data(db_session)

    missing_response = await client.get("/api/v1/blogs/999999")
    assert missing_response.status_code == 404
    assert missing_response.json() == {"code": 404, "err": "Blog not found"}

    draft_response = await client.get(f"/api/v1/blogs/{ids['draft']}")
    assert draft_response.status_code == 404
    assert draft_response.json() == {"code": 404, "err": "Blog not found"}

    deleted_response = await client.get(f"/api/v1/blogs/{ids['deleted']}")
    assert deleted_response.status_code == 404
    assert deleted_response.json() == {"code": 404, "err": "Blog not found"}


async def test_related_blogs_prioritize_same_category(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_blog_data(db_session)

    response = await client.get(f"/api/v1/blogs/{ids['primary']}/related")
    assert response.status_code == 200
    items = response.json()["data"]
    assert items
    assert items[0]["blog_id"] == ids["related"]
    assert items[0]["title"] == "FastAPI Testing"
    assert set(items[0]) == {"blog_id", "title"}
    assert all(item["blog_id"] != ids["primary"] for item in items)


async def test_list_categories_supports_type_filter_and_counts(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_blog_data(db_session)

    response = await client.get("/api/v1/categories", params={"type": "blog"})
    assert response.status_code == 200
    items = response.json()["data"]
    assert [item["slug"] for item in items] == ["tech", "notes"]
    assert items[0]["count"] == 2
    assert items[1]["count"] == 1
    assert all(item["type"] == "blog" for item in items)

    all_response = await client.get("/api/v1/categories")
    assert all_response.status_code == 200
    all_items = all_response.json()["data"]
    photo_item = next(item for item in all_items if item["id"] == ids["photo_category"])
    assert photo_item["type"] == "photo"
    assert photo_item["count"] == 0
