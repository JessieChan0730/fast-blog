"""API tests for public friend-link endpoints."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.friend_link.models import FriendLink
from src.core.constants import FriendLinkStatus


async def seed_friend_link_data(db_session: AsyncSession) -> dict[str, int]:
    now = datetime.now(UTC).replace(tzinfo=None)
    first = FriendLink(
        name="First Friend",
        url="https://first.example.com",
        avatar="https://cdn.example.com/first.png",
        description="First approved link",
        status=FriendLinkStatus.APPROVED,
        sort=1,
        created_at=now - timedelta(days=2),
    )
    second = FriendLink(
        name="Second Friend",
        url="https://second.example.com",
        description="Second approved link",
        status=FriendLinkStatus.APPROVED,
        sort=2,
        created_at=now - timedelta(days=1),
    )
    same_sort_newer = FriendLink(
        name="Newer Friend",
        url="https://newer.example.com",
        status=FriendLinkStatus.APPROVED,
        sort=1,
        created_at=now,
    )
    pending = FriendLink(
        name="Pending Friend",
        url="https://pending.example.com",
        status=FriendLinkStatus.PENDING,
        sort=0,
    )
    rejected = FriendLink(
        name="Rejected Friend",
        url="https://rejected.example.com",
        status=FriendLinkStatus.REJECTED,
        sort=0,
        reject_reason="Not available",
    )
    db_session.add_all([first, second, same_sort_newer, pending, rejected])
    await db_session.commit()

    return {
        "first": first.id,
        "second": second.id,
        "same_sort_newer": same_sort_newer.id,
        "pending": pending.id,
        "rejected": rejected.id,
    }


async def test_list_friend_links_returns_approved_links_in_public_shape(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_friend_link_data(db_session)

    response = await client.get("/api/v1/friend-links")

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200
    assert body["msg"] == "请求成功"
    items = body["data"]
    assert [item["id"] for item in items] == [
        ids["same_sort_newer"],
        ids["first"],
        ids["second"],
    ]
    assert ids["pending"] not in [item["id"] for item in items]
    assert ids["rejected"] not in [item["id"] for item in items]

    first = items[1]
    assert first["name"] == "First Friend"
    assert first["url"] == "https://first.example.com"
    assert first["avatar"] == "https://cdn.example.com/first.png"
    assert first["description"] == "First approved link"
    assert first["approved"] is True
    assert first["createdAt"] is not None


async def test_list_friend_links_uses_english_accept_language(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_friend_link_data(db_session)

    response = await client.get(
        "/api/v1/friend-links",
        headers={"Accept-Language": "en-US,en;q=0.9"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200
    assert body["msg"] == "Request successful"
    assert len(body["data"]) == 3


async def test_apply_friend_link_creates_pending_application(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    response = await client.post(
        "/api/v1/friend-links/apply",
        json={
            "name": " Applicant ",
            "url": "https://applicant.example.com",
            "avatar": "",
            "description": "  ",
            "email": "friend@example.com",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["code"] == 200
    assert body["msg"] == "请求成功"
    created_id = body["data"]["id"]

    row = (
        await db_session.execute(select(FriendLink).where(FriendLink.id == created_id))
    ).scalar_one()
    assert row.name == "Applicant"
    assert row.url == "https://applicant.example.com"
    assert row.avatar is None
    assert row.description is None
    assert row.email == "friend@example.com"
    assert row.status == FriendLinkStatus.PENDING
    assert row.reviewed_at is None


async def test_apply_friend_link_accepts_empty_optional_email(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    response = await client.post(
        "/api/v1/friend-links/apply",
        json={
            "name": "No Email",
            "url": "https://no-email.example.com",
            "email": "",
        },
    )

    assert response.status_code == 201
    created_id = response.json()["data"]["id"]
    row = (
        await db_session.execute(select(FriendLink).where(FriendLink.id == created_id))
    ).scalar_one()
    assert row.email is None


async def test_apply_friend_link_rejects_invalid_payload(
    client: AsyncClient,
) -> None:
    missing_name = await client.post(
        "/api/v1/friend-links/apply",
        json={"url": "https://friend.example.com"},
    )
    invalid_url = await client.post(
        "/api/v1/friend-links/apply",
        json={"name": "Friend", "url": "javascript:alert(1)"},
    )
    invalid_avatar = await client.post(
        "/api/v1/friend-links/apply",
        json={
            "name": "Friend",
            "url": "https://friend.example.com",
            "avatar": "not-a-url",
        },
    )
    invalid_email = await client.post(
        "/api/v1/friend-links/apply",
        json={
            "name": "Friend",
            "url": "https://friend.example.com",
            "email": "not-an-email",
        },
    )

    assert missing_name.status_code == 422
    assert invalid_url.status_code == 422
    assert invalid_avatar.status_code == 422
    assert invalid_email.status_code == 422
