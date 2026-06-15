"""API tests for the public profile endpoint.

Profile is a singleton constrained at the application layer to id=1.
The seed helpers below build that row plus its contacts and tag
associations directly through SQLAlchemy, mirroring the seed-then-
commit-then-call pattern used by the blog/comment test suites.
"""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.profile.models import Profile, ProfileContact, ProfileTag
from src.apps.tag.models import Tag
from src.apps.user import services as user_services
from src.apps.user.models import Permission, Role, User
from src.core.config import settings
from src.core.constants import Permissions
from src.core.security import create_access_token

API = settings.APP_PREFIX


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


async def _make_user(
    db: AsyncSession,
    *,
    username: str,
    is_super: bool = False,
    permission_codes: list[str] | None = None,
) -> User:
    user = User(username=username, password_hash="hashed", is_super=is_super)
    if permission_codes:
        permissions: list[Permission] = []
        for code in permission_codes:
            existing = await user_services.get_permission_by_code(db, code)
            permissions.append(
                existing or Permission(code=code, name=code, group=code.split(":", 1)[0])
            )
        role = Role(code=f"{username}_role", name=f"{username} role", permissions=permissions)
        user.roles = [role]
    db.add(user)
    await db.commit()
    loaded = await user_services.get_user_by_id(db, user.id)
    assert loaded is not None
    return loaded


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
    assert body["code"] == 200
    assert body["msg"] == "请求成功"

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
    assert response.json() == {"code": 404, "err": "个人资料未配置"}


async def test_get_profile_error_uses_english_accept_language(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    response = await client.get(
        "/api/v1/profile",
        headers={"Accept-Language": "en-US,en;q=0.9"},
    )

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
            ProfileContact(platform_key="steam", url="https://steam.example/u/1", sort=2),
            ProfileContact(platform_key="github", url="https://github.com/solo", sort=0),
            ProfileContact(platform_key="twitter", url="https://twitter.com/solo", sort=1),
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


# ---------------------------------------------------------------------------
# PATCH /profile — CMS update endpoint
# ---------------------------------------------------------------------------


async def test_patch_profile_updates_scalar_fields(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_full_profile(db_session)
    admin = await _make_user(db_session, username="admin1", is_super=True)

    response = await client.patch(
        f"{API}/profile",
        headers=_auth(admin),
        json={"nickname": "Updated Name", "signature": "new sig"},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["nickname"] == "Updated Name"
    assert data["signature"] == "new sig"
    # Untouched scalar stays put
    assert data["job"] == "Code Craftsman"
    # Contacts/tags untouched (we didn't send them)
    assert len(data["contacts"]) == 2
    assert len(data["tags"]) == 2


async def test_patch_profile_replaces_contacts(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_full_profile(db_session)
    admin = await _make_user(db_session, username="admin2", is_super=True)

    response = await client.patch(
        f"{API}/profile",
        headers=_auth(admin),
        json={
            "contacts": [
                {
                    "platformKey": "mastodon",
                    "label": "@neuro@mas",
                    "url": "https://mas.to/@neuro",
                    "sort": 0,
                },
                {
                    "platformKey": "bsky",
                    "url": "https://bsky.app/profile/neuro",
                    "sort": 1,
                },
            ]
        },
    )

    assert response.status_code == 200
    contacts = response.json()["data"]["contacts"]
    assert [c["platformKey"] for c in contacts] == ["mastodon", "bsky"]
    assert [c["sort"] for c in contacts] == [0, 1]
    # All new rows must have ids assigned (so frontend can react if needed)
    assert all(c["id"] for c in contacts)


async def test_patch_profile_replaces_tags_by_ids(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_full_profile(db_session)
    # Add one more tag to swap in
    docker = Tag(name="Docker", slug="docker", color="#2496ED")
    db_session.add(docker)
    await db_session.commit()
    admin = await _make_user(db_session, username="admin3", is_super=True)

    response = await client.patch(
        f"{API}/profile",
        headers=_auth(admin),
        json={"tagIds": [docker.id, ids["python_tag"]]},
    )

    assert response.status_code == 200
    tags = response.json()["data"]["tags"]
    assert [t["slug"] for t in tags] == ["docker", "python"]
    assert [t["sort"] for t in tags] == [0, 1]


async def test_patch_profile_rejects_unknown_tag_id(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_full_profile(db_session)
    admin = await _make_user(db_session, username="admin4", is_super=True)

    response = await client.patch(
        f"{API}/profile",
        headers=_auth(admin),
        json={"tagIds": [999_999]},
    )

    assert response.status_code == 400
    body = response.json()
    assert "999999" in body["err"] or "999999" in str(body)


async def test_patch_profile_clears_contacts_with_empty_array(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_full_profile(db_session)
    admin = await _make_user(db_session, username="admin5", is_super=True)

    response = await client.patch(
        f"{API}/profile",
        headers=_auth(admin),
        json={"contacts": []},
    )

    assert response.status_code == 200
    assert response.json()["data"]["contacts"] == []

    # And the rows are actually deleted from DB (cascade delete-orphan)
    remaining = (await db_session.execute(select(ProfileContact))).scalars().all()
    assert remaining == []


async def test_patch_profile_partial_does_not_touch_omitted_fields(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_full_profile(db_session)
    admin = await _make_user(db_session, username="admin6", is_super=True)

    response = await client.patch(
        f"{API}/profile",
        headers=_auth(admin),
        json={"nickname": "Just Nickname"},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    # Scalar field updated
    assert data["nickname"] == "Just Nickname"
    # Other scalars unchanged
    assert data["avatar"] == "https://cdn.example.com/avatar.png"
    assert data["bio"] == "Focused on backend, writing, and open source."
    # Relationships untouched
    assert len(data["contacts"]) == 2
    assert len(data["tags"]) == 2


async def test_patch_profile_creates_singleton_when_not_configured(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    admin = await _make_user(db_session, username="admin7", is_super=True)

    response = await client.patch(
        f"{API}/profile",
        headers=_auth(admin),
        json={
            "nickname": "Anything",
            "avatar": "https://cdn.example.com/avatar.png",
            "signature": "hello",
            "bio": "Writes notes.",
            "location": "Earth",
            "mbti": "INTJ",
            "job": "Builder",
            "contacts": [
                {
                    "platformKey": "github",
                    "label": "@anything",
                    "url": "https://github.com/anything",
                    "sort": 0,
                }
            ],
            "tagIds": [],
        },
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["id"] == 1
    assert data["nickname"] == "Anything"
    assert data["signature"] == "hello"
    assert data["contacts"][0]["platformKey"] == "github"

    created = await db_session.get(Profile, 1)
    assert created is not None
    assert created.nickname == "Anything"


async def test_patch_profile_requires_auth(client: AsyncClient, db_session: AsyncSession) -> None:
    await seed_full_profile(db_session)

    response = await client.patch(f"{API}/profile", json={"nickname": "x"})

    assert response.status_code == 401


async def test_patch_profile_requires_permission(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_full_profile(db_session)
    normal = await _make_user(
        db_session,
        username="reader",
        permission_codes=[Permissions.SITE_PROFILE_READ],
    )

    response = await client.patch(
        f"{API}/profile",
        headers=_auth(normal),
        json={"nickname": "x"},
    )

    assert response.status_code == 403


async def test_patch_profile_allows_user_with_update_permission(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_full_profile(db_session)
    editor = await _make_user(
        db_session,
        username="profile-editor",
        permission_codes=[Permissions.SITE_PROFILE_UPDATE],
    )

    response = await client.patch(
        f"{API}/profile",
        headers=_auth(editor),
        json={"nickname": "By Editor"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["nickname"] == "By Editor"


# ---------------------------------------------------------------------------
# GET /tags — required by the CMS site-profile editor
# ---------------------------------------------------------------------------


async def test_list_tags_requires_auth(client: AsyncClient) -> None:
    response = await client.get(f"{API}/tags")
    assert response.status_code == 401


async def test_list_tags_returns_sorted_by_name(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    db_session.add_all(
        [
            Tag(name="Zig", slug="zig"),
            Tag(name="Astro", slug="astro", color="#FF5D01"),
            Tag(name="MySQL", slug="mysql"),
        ]
    )
    await db_session.commit()
    user = await _make_user(db_session, username="anyuser")

    response = await client.get(f"{API}/tags", headers=_auth(user))

    assert response.status_code == 200
    data = response.json()["data"]
    assert [t["name"] for t in data] == ["Astro", "MySQL", "Zig"]
    astro = next(t for t in data if t["slug"] == "astro")
    assert astro["color"] == "#FF5D01"
