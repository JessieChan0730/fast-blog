"""API tests for the public profile endpoint.

Profile is a singleton constrained at the application layer to id=1.
The seed helpers below build that row plus its contacts and tag
associations directly through SQLAlchemy, mirroring the seed-then-
commit-then-call pattern used by the blog/comment test suites.
"""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.profile.models import Profile, ProfileContact, ProfileTag
from src.apps.tag.models import Tag


def _build_full_profile() -> Profile:
    return Profile(
        id=1,
        nickname="Neuromancer",
        avatar="https://cdn.example.com/avatar.png",
        signature="热爱技术，写作与创造的开发者",
        bio="Focused on backend, writing, and open source.",
        location="Earth · Somewhere on the Internet",
        mbti="ESTJ",
        job="Code Craftsman",
        contacts=[
            ProfileContact(
                platform_key="github",
                label="@neuromancer",
                icon=None,
                url="https://github.com/neuromancer",
                sort=0,
            ),
            ProfileContact(
                platform_key="twitter",
                label="@neuromancer",
                icon=None,
                url="https://twitter.com/neuromancer",
                sort=1,
            ),
        ],
    )


async def seed_full_profile(db_session: AsyncSession) -> dict[str, int]:
    fastapi_tag = Tag(name="FastAPI", slug="fastapi", color="#009688")
    python_tag = Tag(name="Python", slug="python", color="#3776AB")
    db_session.add_all([fastapi_tag, python_tag])
    await db_session.flush()

    profile = _build_full_profile()
    profile.tag_associations = [
        ProfileTag(tag_id=fastapi_tag.id, sort=0),
        ProfileTag(tag_id=python_tag.id, sort=1),
    ]
    db_session.add(profile)
    await db_session.commit()

    return {
        "profile": profile.id,
        "fastapi_tag": fastapi_tag.id,
        "python_tag": python_tag.id,
    }


async def test_get_profile_returns_full_payload(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_full_profile(db_session)

    response = await client.get("/api/v1/profile")

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["message"] == "success"

    data = body["data"]
    assert data["id"] == 1
    assert data["nickname"] == "Neuromancer"
    assert data["avatar"] == "https://cdn.example.com/avatar.png"
    assert data["signature"] == "热爱技术，写作与创造的开发者"
    assert data["bio"] == "Focused on backend, writing, and open source."
    assert data["location"] == "Earth · Somewhere on the Internet"
    assert data["mbti"] == "ESTJ"
    assert data["job"] == "Code Craftsman"

    assert [contact["platformKey"] for contact in data["contacts"]] == [
        "github",
        "twitter",
    ]
    github = data["contacts"][0]
    assert github["url"] == "https://github.com/neuromancer"
    assert github["label"] == "@neuromancer"
    assert github["sort"] == 0

    assert [tag["slug"] for tag in data["tags"]] == ["fastapi", "python"]
    assert data["tags"][0]["id"] == ids["fastapi_tag"]
    assert data["tags"][0]["color"] == "#009688"
    assert data["tags"][0]["sort"] == 0


async def test_get_profile_returns_404_when_missing(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    response = await client.get("/api/v1/profile")
    assert response.status_code == 404
    assert response.json() == {"code": 404, "err": "Profile not configured"}


async def test_get_profile_orders_contacts_and_tags_by_sort(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    docker_tag = Tag(name="Docker", slug="docker", color="#2496ED")
    mysql_tag = Tag(name="MySQL", slug="mysql", color="#00618A")
    db_session.add_all([docker_tag, mysql_tag])
    await db_session.flush()

    profile = Profile(
        id=1,
        nickname="Solo",
        contacts=[
            ProfileContact(
                platform_key="steam", url="https://steam.example/u/1", sort=2
            ),
            ProfileContact(
                platform_key="github", url="https://github.com/solo", sort=0
            ),
            ProfileContact(
                platform_key="twitter", url="https://twitter.com/solo", sort=1
            ),
        ],
    )
    profile.tag_associations = [
        ProfileTag(tag_id=docker_tag.id, sort=2),
        ProfileTag(tag_id=mysql_tag.id, sort=0),
    ]
    db_session.add(profile)
    await db_session.commit()

    response = await client.get("/api/v1/profile")
    assert response.status_code == 200

    data = response.json()["data"]
    assert [contact["platformKey"] for contact in data["contacts"]] == [
        "github",
        "twitter",
        "steam",
    ]
    assert [contact["sort"] for contact in data["contacts"]] == [0, 1, 2]
    assert [tag["slug"] for tag in data["tags"]] == ["mysql", "docker"]
    assert [tag["sort"] for tag in data["tags"]] == [0, 2]


async def test_get_profile_returns_minimal_payload(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    db_session.add(Profile(id=1, nickname="Solo"))
    await db_session.commit()

    response = await client.get("/api/v1/profile")
    assert response.status_code == 200

    data = response.json()["data"]
    assert data["id"] == 1
    assert data["nickname"] == "Solo"
    assert data["avatar"] is None
    assert data["signature"] is None
    assert data["bio"] is None
    assert data["location"] is None
    assert data["mbti"] is None
    assert data["job"] is None
    assert data["contacts"] == []
    assert data["tags"] == []
