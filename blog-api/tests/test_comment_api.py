"""API tests for public comment endpoints."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.blog.models import Blog, BlogStat
from src.apps.category.models import Category
from src.apps.comment.models import Comment
from src.apps.user.models import Permission, Role, User
from src.core.constants import BlogStatus, CategoryType, CommentStatus
from src.core.security import create_access_token

API = "/api/v1"


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _find_admin_comment(items: list[dict], comment_id: int) -> dict | None:
    for item in items:
        if item["id"] == comment_id:
            return item
        found = _find_admin_comment(item.get("children", []), comment_id)
        if found is not None:
            return found
    return None


async def _make_user(
    db_session: AsyncSession,
    *,
    is_super: bool = False,
    permission_codes: list[str] | None = None,
    username: str = "comment-user",
) -> User:
    permissions: list[Permission] = []
    for code in permission_codes or []:
        permission = Permission(code=code, name=code, group=code.split(":", 1)[0])
        permissions.append(permission)
    user = User(username=username, password_hash="hashed", is_super=is_super)
    if permissions:
        user.roles = [
            Role(
                code=f"{username}_role",
                name=f"{username} role",
                permissions=permissions,
            )
        ]
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def seed_comment_data(
    db_session: AsyncSession, *, allow_comment: bool = True
) -> dict[str, int]:
    """Build a minimal blog plus a thread of comments covering each
    moderation status. Returns ids the tests need by name.
    """
    author = User(username="author", nickname="Author", password_hash="hashed")
    category = Category(type=CategoryType.BLOG, name="Tech", slug="tech", sort=1)
    db_session.add_all([author, category])
    await db_session.flush()

    now = datetime.now(UTC).replace(tzinfo=None)
    primary = Blog(
        category_id=category.id,
        author_id=author.id,
        title="Primary Post",
        slug="primary-post",
        summary="Primary",
        content="Primary content",
        status=BlogStatus.PUBLISHED,
        allow_comment=allow_comment,
        published_at=now - timedelta(days=1),
        stat=BlogStat(view_count=0, like_count=0),
    )
    other = Blog(
        category_id=category.id,
        author_id=author.id,
        title="Other Post",
        slug="other-post",
        summary="Other",
        content="Other content",
        status=BlogStatus.PUBLISHED,
        published_at=now - timedelta(days=2),
        stat=BlogStat(view_count=0, like_count=0),
    )
    draft = Blog(
        category_id=category.id,
        author_id=author.id,
        title="Draft Post",
        slug="draft-post",
        summary="Draft",
        content="Draft content",
        status=BlogStatus.DRAFT,
    )
    db_session.add_all([primary, other, draft])
    await db_session.flush()

    # Build a thread on `primary`:
    #   c_top1 (approved) -> c_reply1 (approved), c_reply_pending (pending)
    #   c_top2 (approved)
    #   c_top_pending (pending)
    #   c_top_rejected (rejected)
    #   c_top_spam (spam)
    c_top1 = Comment(
        blog_id=primary.id,
        nickname="Alice",
        email="alice@example.com",
        content="First top-level",
        status=CommentStatus.APPROVED,
    )
    c_top2 = Comment(
        blog_id=primary.id,
        nickname="Bob",
        email="bob@example.com",
        content="Second top-level",
        status=CommentStatus.APPROVED,
    )
    c_top_pending = Comment(
        blog_id=primary.id,
        nickname="Carol",
        email="carol@example.com",
        content="Pending top-level",
        status=CommentStatus.PENDING,
    )
    c_top_rejected = Comment(
        blog_id=primary.id,
        nickname="Mallory",
        email="mallory@example.com",
        content="Rejected top-level",
        status=CommentStatus.REJECTED,
    )
    c_top_spam = Comment(
        blog_id=primary.id,
        nickname="Spambot",
        email="spam@example.com",
        content="Spam top-level",
        status=CommentStatus.SPAM,
    )
    c_other = Comment(
        blog_id=other.id,
        nickname="Eve",
        email="eve@example.com",
        content="Other blog top-level",
        status=CommentStatus.APPROVED,
    )
    db_session.add_all([c_top1, c_top2, c_top_pending, c_top_rejected, c_top_spam, c_other])
    await db_session.flush()

    # Set root_id for top-level rows (per the model's docstring).
    for top in (c_top1, c_top2, c_top_pending, c_top_rejected, c_top_spam, c_other):
        top.root_id = top.id

    c_reply1 = Comment(
        blog_id=primary.id,
        parent_id=c_top1.id,
        root_id=c_top1.id,
        nickname="Dan",
        email="dan@example.com",
        content="Approved reply",
        status=CommentStatus.APPROVED,
    )
    c_reply_pending = Comment(
        blog_id=primary.id,
        parent_id=c_top1.id,
        root_id=c_top1.id,
        nickname="Frank",
        email="frank@example.com",
        content="Pending reply",
        status=CommentStatus.PENDING,
    )
    db_session.add_all([c_reply1, c_reply_pending])
    await db_session.commit()

    return {
        "primary": primary.id,
        "other": other.id,
        "draft": draft.id,
        "top1": c_top1.id,
        "top2": c_top2.id,
        "top_pending": c_top_pending.id,
        "top_rejected": c_top_rejected.id,
        "top_spam": c_top_spam.id,
        "other_top": c_other.id,
        "reply1": c_reply1.id,
        "reply_pending": c_reply_pending.id,
    }


async def test_list_comments_returns_publicly_visible_threaded(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)

    response = await client.get(f"/api/v1/blogs/{ids['primary']}/comments")
    assert response.status_code == 200

    body = response.json()
    assert body["code"] == 200
    data = body["data"]
    # Approved and pending top-level comments count toward total.
    assert data["total"] == 3
    assert data["page"] == 1
    assert data["pageSize"] == 10

    returned_ids = [item["id"] for item in data["list"]]
    assert ids["top_pending"] in returned_ids
    assert ids["top_rejected"] not in returned_ids
    assert ids["top_spam"] not in returned_ids
    assert ids["other_top"] not in returned_ids

    top1 = next(item for item in data["list"] if item["id"] == ids["top1"])
    assert top1["author"]["name"] == "Alice"
    assert top1["postId"] == ids["primary"]
    assert top1["parentId"] is None
    child_ids = [child["id"] for child in top1["children"]]
    assert child_ids == [ids["reply1"], ids["reply_pending"]]
    assert "email" not in top1["author"]


async def test_list_comments_paginates_top_level(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)

    response = await client.get(
        f"/api/v1/blogs/{ids['primary']}/comments",
        params={"page": 1, "pageSize": 1},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["total"] == 3
    assert body["data"]["page"] == 1
    assert body["data"]["pageSize"] == 1
    assert len(body["data"]["list"]) == 1

    page2 = await client.get(
        f"/api/v1/blogs/{ids['primary']}/comments",
        params={"page": 2, "pageSize": 1},
    )
    assert page2.status_code == 200
    page2_ids = [item["id"] for item in page2.json()["data"]["list"]]
    assert page2_ids
    assert page2_ids[0] != body["data"]["list"][0]["id"]


async def test_list_comments_returns_404_for_unknown_or_unpublished_blog(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)

    missing = await client.get("/api/v1/blogs/999999/comments")
    assert missing.status_code == 404
    assert missing.json() == {"code": 404, "err": "Blog not found"}

    draft = await client.get(f"/api/v1/blogs/{ids['draft']}/comments")
    assert draft.status_code == 404
    assert draft.json() == {"code": 404, "err": "Blog not found"}


async def test_create_top_level_comment_persists_pending_with_self_root(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)

    response = await client.post(
        f"/api/v1/blogs/{ids['primary']}/comments",
        json={
            "authorName": "Newbie",
            "authorEmail": "newbie@example.com",
            "avatar": "https://cdn.example.com/n.png",
            "content": "First time poster",
            "subscribeReply": True,
        },
    )
    assert response.status_code == 201
    payload = response.json()["data"]
    assert payload["postId"] == ids["primary"]
    assert payload["parentId"] is None
    assert payload["author"]["name"] == "Newbie"
    assert payload["author"]["avatar"] == "https://cdn.example.com/n.png"
    assert payload["children"] == []

    db_row = await db_session.get(Comment, payload["id"])
    assert db_row is not None
    assert db_row.status == CommentStatus.PENDING
    assert db_row.is_admin is False
    assert db_row.subscribe_reply is True
    assert db_row.root_id == db_row.id

    list_response = await client.get(f"/api/v1/blogs/{ids['primary']}/comments")
    assert list_response.status_code == 200
    returned_ids = [item["id"] for item in list_response.json()["data"]["list"]]
    assert payload["id"] in returned_ids


async def test_create_comment_filters_sensitive_words(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)

    response = await client.post(
        f"/api/v1/blogs/{ids['primary']}/comments",
        json={
            "authorName": "Filtered",
            "authorEmail": "filtered@example.com",
            "content": "This BadWord and 敏感词 should be hidden",
        },
    )

    assert response.status_code == 201
    payload = response.json()["data"]
    assert payload["content"] == "This ******* and *** should be hidden"

    db_row = await db_session.get(Comment, payload["id"])
    assert db_row is not None
    assert db_row.content == payload["content"]


async def test_create_reply_inherits_parent_root_id(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)

    response = await client.post(
        f"/api/v1/blogs/{ids['primary']}/comments",
        json={
            "parentId": ids["top1"],
            "authorName": "Replier",
            "authorEmail": "replier@example.com",
            "content": "Threaded under top1",
        },
    )
    assert response.status_code == 201
    payload = response.json()["data"]
    assert payload["parentId"] == ids["top1"]

    db_row = await db_session.get(Comment, payload["id"])
    assert db_row is not None
    assert db_row.parent_id == ids["top1"]
    assert db_row.root_id == ids["top1"]
    assert db_row.status == CommentStatus.PENDING


async def test_create_reply_allows_pending_parent(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)

    response = await client.post(
        f"/api/v1/blogs/{ids['primary']}/comments",
        json={
            "parentId": ids["top_pending"],
            "authorName": "Replier",
            "authorEmail": "replier@example.com",
            "content": "Replying to visible pending comment",
        },
    )

    assert response.status_code == 201
    payload = response.json()["data"]
    assert payload["parentId"] == ids["top_pending"]


async def test_create_reply_rejects_parent_from_other_blog(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)

    response = await client.post(
        f"/api/v1/blogs/{ids['primary']}/comments",
        json={
            "parentId": ids["other_top"],
            "authorName": "X",
            "authorEmail": "x@example.com",
            "content": "Wrong blog",
        },
    )
    assert response.status_code == 400


async def test_create_reply_rejects_hidden_parent(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)

    response = await client.post(
        f"/api/v1/blogs/{ids['primary']}/comments",
        json={
            "parentId": ids["top_rejected"],
            "authorName": "X",
            "authorEmail": "x@example.com",
            "content": "Replying to a rejected comment",
        },
    )
    assert response.status_code == 400

    spam_response = await client.post(
        f"/api/v1/blogs/{ids['primary']}/comments",
        json={
            "parentId": ids["top_spam"],
            "authorName": "X",
            "authorEmail": "x@example.com",
            "content": "Replying to a spam comment",
        },
    )
    assert spam_response.status_code == 400


async def test_create_reply_rejects_missing_parent(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)

    response = await client.post(
        f"/api/v1/blogs/{ids['primary']}/comments",
        json={
            "parentId": 9_999_999,
            "authorName": "X",
            "authorEmail": "x@example.com",
            "content": "Ghost parent",
        },
    )
    assert response.status_code == 404


async def test_create_comment_blocked_when_blog_disallows_comments(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session, allow_comment=False)

    response = await client.post(
        f"/api/v1/blogs/{ids['primary']}/comments",
        json={
            "authorName": "Blocked",
            "authorEmail": "blocked@example.com",
            "content": "Should not land",
        },
    )
    assert response.status_code == 403
    assert response.json() == {
        "code": 403,
        "err": "Comments are disabled for this post",
    }


async def test_create_comment_requires_valid_email(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)

    response = await client.post(
        f"/api/v1/blogs/{ids['primary']}/comments",
        json={
            "authorName": "Bad email",
            "authorEmail": "not-an-email",
            "content": "Invalid email",
        },
    )
    assert response.status_code == 422
    body = response.json()
    assert "code" not in body
    assert isinstance(body["detail"], list)


async def test_admin_reply_to_top_level_is_visible_in_admin_list(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)
    admin = User(
        username="comment-admin",
        nickname="Moderator",
        email="moderator@example.com",
        avatar="https://cdn.example.com/admin.png",
        password_hash="hashed",
        is_super=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    response = await client.post(
        f"{API}/comments/admin/{ids['top1']}/reply",
        headers=_auth(admin),
        json={"content": "Admin reply under top-level"},
    )

    assert response.status_code == 201
    reply = response.json()["data"]
    assert reply["parent_id"] == ids["top1"]
    assert reply["root_id"] == ids["top1"]
    assert reply["is_admin"] is True
    assert reply["status"] == CommentStatus.APPROVED
    assert reply["avatar"] == "https://cdn.example.com/admin.png"

    list_response = await client.get(f"{API}/comments/admin", headers=_auth(admin))
    assert list_response.status_code == 200
    top1 = next(item for item in list_response.json()["data"]["list"] if item["id"] == ids["top1"])
    child = next(child for child in top1["children"] if child["id"] == reply["id"])
    assert child["avatar"] == "https://cdn.example.com/admin.png"


async def test_admin_reply_to_child_is_nested_in_admin_list(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)
    admin = User(
        username="nested-comment-admin",
        nickname="Moderator",
        email="nested-moderator@example.com",
        password_hash="hashed",
        is_super=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    response = await client.post(
        f"{API}/comments/admin/{ids['reply1']}/reply",
        headers=_auth(admin),
        json={"content": "Admin reply under child"},
    )

    assert response.status_code == 201
    reply = response.json()["data"]
    assert reply["parent_id"] == ids["reply1"]
    assert reply["root_id"] == ids["top1"]
    assert reply["is_admin"] is True

    list_response = await client.get(f"{API}/comments/admin", headers=_auth(admin))
    assert list_response.status_code == 200
    top1 = next(item for item in list_response.json()["data"]["list"] if item["id"] == ids["top1"])
    reply1 = next(child for child in top1["children"] if child["id"] == ids["reply1"])
    nested_child_ids = [child["id"] for child in reply1["children"]]
    assert reply["id"] in nested_child_ids


async def test_admin_reply_to_child_with_missing_root_stays_visible_in_admin_list(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    ids = await seed_comment_data(db_session)
    child = await db_session.get(Comment, ids["reply1"])
    assert child is not None
    child.root_id = None
    admin = User(
        username="legacy-comment-admin",
        nickname="Moderator",
        email="legacy-moderator@example.com",
        password_hash="hashed",
        is_super=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    response = await client.post(
        f"{API}/comments/admin/{ids['reply1']}/reply",
        headers=_auth(admin),
        json={"content": "Admin reply under legacy child"},
    )

    assert response.status_code == 201
    reply = response.json()["data"]
    assert reply["parent_id"] == ids["reply1"]
    assert reply["root_id"] == ids["top1"]
    assert reply["is_admin"] is True

    list_response = await client.get(f"{API}/comments/admin", headers=_auth(admin))
    assert list_response.status_code == 200
    top1 = next(item for item in list_response.json()["data"]["list"] if item["id"] == ids["top1"])
    assert _find_admin_comment([top1], reply["id"]) is not None


async def test_update_admin_comment_status_requires_update_permission(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    ids = await seed_comment_data(db_session)
    user = await _make_user(
        db_session,
        permission_codes=["comment:read"],
        username="comment-reader",
    )

    response = await client.patch(
        f"{API}/comments/admin/{ids['top_pending']}/status",
        headers=_auth(user),
        json={"status": CommentStatus.APPROVED},
    )

    assert response.status_code == 403


async def test_update_admin_comment_status_updates_single_comment(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    ids = await seed_comment_data(db_session)
    user = await _make_user(
        db_session,
        permission_codes=["comment:update"],
        username="comment-reviewer",
    )

    response = await client.patch(
        f"{API}/comments/admin/{ids['top_pending']}/status",
        headers=_auth(user),
        json={"status": CommentStatus.APPROVED},
    )

    assert response.status_code == 200
    body = response.json()["data"]
    assert body["id"] == ids["top_pending"]
    assert body["status"] == CommentStatus.APPROVED
    db_row = await db_session.get(Comment, ids["top_pending"])
    assert db_row is not None
    assert db_row.status == CommentStatus.APPROVED


async def test_update_admin_comment_status_rejected_and_spam_hide_from_public_list(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    ids = await seed_comment_data(db_session)
    user = await _make_user(
        db_session,
        permission_codes=["comment:update"],
        username="comment-hider",
    )

    reject_response = await client.patch(
        f"{API}/comments/admin/{ids['top_pending']}/status",
        headers=_auth(user),
        json={"status": CommentStatus.REJECTED},
    )
    assert reject_response.status_code == 200

    public_response = await client.get(f"{API}/blogs/{ids['primary']}/comments")
    assert public_response.status_code == 200
    returned_ids = [item["id"] for item in public_response.json()["data"]["list"]]
    assert ids["top_pending"] not in returned_ids

    spam_response = await client.patch(
        f"{API}/comments/admin/{ids['top_pending']}/status",
        headers=_auth(user),
        json={"status": CommentStatus.SPAM},
    )
    assert spam_response.status_code == 200

    restore_response = await client.patch(
        f"{API}/comments/admin/{ids['top_pending']}/status",
        headers=_auth(user),
        json={"status": CommentStatus.APPROVED},
    )
    assert restore_response.status_code == 200

    restored_public = await client.get(f"{API}/blogs/{ids['primary']}/comments")
    restored_ids = [item["id"] for item in restored_public.json()["data"]["list"]]
    assert ids["top_pending"] in restored_ids


async def test_update_admin_comment_status_does_not_cascade_to_children(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    ids = await seed_comment_data(db_session)
    user = await _make_user(
        db_session,
        permission_codes=["comment:update"],
        username="comment-noncascade",
    )

    response = await client.patch(
        f"{API}/comments/admin/{ids['top1']}/status",
        headers=_auth(user),
        json={"status": CommentStatus.REJECTED},
    )

    assert response.status_code == 200
    reply = await db_session.get(Comment, ids["reply1"])
    pending_reply = await db_session.get(Comment, ids["reply_pending"])
    assert reply is not None
    assert pending_reply is not None
    assert reply.status == CommentStatus.APPROVED
    assert pending_reply.status == CommentStatus.PENDING


async def test_update_admin_comment_status_rejects_missing_or_invalid_status(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    ids = await seed_comment_data(db_session)
    user = await _make_user(
        db_session,
        permission_codes=["comment:update"],
        username="comment-invalid-reviewer",
    )

    missing = await client.patch(
        f"{API}/comments/admin/999999/status",
        headers=_auth(user),
        json={"status": CommentStatus.APPROVED},
    )
    assert missing.status_code == 404

    invalid = await client.patch(
        f"{API}/comments/admin/{ids['top_pending']}/status",
        headers=_auth(user),
        json={"status": "deleted"},
    )
    assert invalid.status_code == 422
