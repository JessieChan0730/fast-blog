"""Model smoke tests: each ORM module must round-trip through the DB and
the relationships declared in the design must work end-to-end.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.blog.models import Blog, BlogStat
from src.apps.category.models import Category
from src.apps.comment.models import Comment
from src.apps.friend_link.models import FriendLink
from src.apps.media.models import Media
from src.apps.operation_log.models import OperationLog
from src.apps.photo.models import Photo
from src.apps.profile.models import Profile, ProfileContact, ProfileTag
from src.apps.site_config.models import SiteConfig
from src.apps.tag.models import Tag
from src.apps.user.models import Permission, Role, User


async def test_create_user_defaults(db_session: AsyncSession) -> None:
    user = User(username="alice", password_hash="hashed")
    db_session.add(user)
    await db_session.commit()

    fetched = (
        await db_session.execute(select(User).where(User.username == "alice"))
    ).scalar_one()
    assert fetched.id is not None
    assert fetched.is_super is False
    assert fetched.status == "normal"
    assert fetched.failed_login_count == 0


async def test_rbac_user_role_permission(db_session: AsyncSession) -> None:
    perm = Permission(code="blog:create", name="Create blog", group="blog")
    role = Role(code="editor", name="Editor", permissions=[perm])
    user = User(username="bob", password_hash="h", roles=[role])
    db_session.add_all([perm, role, user])
    await db_session.commit()

    await db_session.refresh(user, ["roles"])
    assert [r.code for r in user.roles] == ["editor"]
    await db_session.refresh(role, ["permissions"])
    assert [p.code for p in role.permissions] == ["blog:create"]


async def test_blog_with_tags_and_stat(db_session: AsyncSession) -> None:
    user = User(username="author", password_hash="h")
    cat = Category(type="blog", name="Tech", slug="tech")
    py = Tag(name="Python", slug="python")
    fa = Tag(name="FastAPI", slug="fastapi")
    db_session.add_all([user, cat, py, fa])
    await db_session.flush()

    blog = Blog(
        category_id=cat.id,
        author_id=user.id,
        title="Build FastAPI",
        slug="build-fastapi",
        content="post body",
        tags=[py, fa],
        stat=BlogStat(view_count=0, like_count=0),
    )
    db_session.add(blog)
    await db_session.commit()

    fetched = (
        await db_session.execute(select(Blog).where(Blog.slug == "build-fastapi"))
    ).scalar_one()
    assert fetched.status == "draft"
    await db_session.refresh(fetched, ["tags", "stat", "author", "category"])
    assert sorted(t.slug for t in fetched.tags) == ["fastapi", "python"]
    assert fetched.stat.view_count == 0
    assert fetched.author.username == "author"
    assert fetched.category.slug == "tech"


async def test_comment_self_reference(db_session: AsyncSession) -> None:
    user = User(username="u", password_hash="h")
    cat = Category(type="blog", name="Misc", slug="misc")
    db_session.add_all([user, cat])
    await db_session.flush()
    blog = Blog(
        category_id=cat.id,
        author_id=user.id,
        title="t",
        slug="t-slug",
        content="c",
    )
    db_session.add(blog)
    await db_session.flush()

    parent = Comment(
        blog_id=blog.id, nickname="A", email="a@x.com", content="hi"
    )
    db_session.add(parent)
    await db_session.flush()
    parent.root_id = parent.id

    child = Comment(
        blog_id=blog.id,
        parent_id=parent.id,
        root_id=parent.id,
        nickname="B",
        email="b@x.com",
        content="reply",
    )
    db_session.add(child)
    await db_session.commit()

    children = (
        await db_session.execute(select(Comment).where(Comment.parent_id == parent.id))
    ).scalars().all()
    assert len(children) == 1
    assert children[0].content == "reply"


async def test_profile_with_contacts_and_tags(db_session: AsyncSession) -> None:
    py = Tag(name="Python", slug="python")
    fa = Tag(name="FastAPI", slug="fastapi")
    db_session.add_all([py, fa])
    await db_session.flush()

    profile = Profile(
        nickname="Neuromancer",
        signature="builds things",
        bio="hello world",
        location="Earth",
        mbti="ESTJ",
        job="code crafter",
        contacts=[
            ProfileContact(platform_key="github", url="https://github.com/x", sort=0),
            ProfileContact(platform_key="x", url="https://x.com/y", sort=1),
        ],
        tag_associations=[
            ProfileTag(tag_id=py.id, sort=0),
            ProfileTag(tag_id=fa.id, sort=1),
        ],
    )
    db_session.add(profile)
    await db_session.commit()

    fetched = (
        await db_session.execute(select(Profile).where(Profile.id == profile.id))
    ).scalar_one()
    await db_session.refresh(fetched, ["contacts", "tag_associations"])
    assert [c.platform_key for c in fetched.contacts] == ["github", "x"]
    assert [a.tag.slug for a in fetched.tag_associations] == ["python", "fastapi"]


async def test_category_unique_per_type(db_session: AsyncSession) -> None:
    db_session.add_all(
        [
            Category(type="blog", name="Tech", slug="tech"),
            Category(type="photo", name="Tech", slug="tech"),
        ]
    )
    await db_session.commit()
    rows = (await db_session.execute(select(Category))).scalars().all()
    assert {(r.type, r.slug) for r in rows} == {("blog", "tech"), ("photo", "tech")}


async def test_photo_with_exif_json(db_session: AsyncSession) -> None:
    cat = Category(type="photo", name="Travel", slug="travel")
    db_session.add(cat)
    await db_session.flush()
    photo = Photo(
        category_id=cat.id,
        title="Sunset",
        image_url="/static/sunset.jpg",
        width=1920,
        height=1080,
        exif={"camera": "X100V", "iso": 200},
    )
    db_session.add(photo)
    await db_session.commit()

    fetched = (await db_session.execute(select(Photo))).scalar_one()
    assert fetched.exif["camera"] == "X100V"
    assert fetched.is_visible is True


async def test_friend_link_default_pending(db_session: AsyncSession) -> None:
    fl = FriendLink(name="Friend", url="https://friend.example", email="f@x.com")
    db_session.add(fl)
    await db_session.commit()
    fetched = (await db_session.execute(select(FriendLink))).scalar_one()
    assert fetched.status == "pending"


async def test_site_config_kv(db_session: AsyncSession) -> None:
    db_session.add(
        SiteConfig(
            config_key="site.copyright",
            config_value="(c) 2026 neuromancer.club",
            label="Copyright",
            group="general",
        )
    )
    await db_session.commit()
    row = (
        await db_session.execute(
            select(SiteConfig).where(SiteConfig.config_key == "site.copyright")
        )
    ).scalar_one()
    assert row.config_value == "(c) 2026 neuromancer.club"
    assert row.is_secret is False


async def test_media_and_operation_log(db_session: AsyncSession) -> None:
    user = User(username="admin", password_hash="h", is_super=True)
    db_session.add(user)
    await db_session.flush()
    db_session.add_all(
        [
            Media(
                uploader_id=user.id,
                filename="a.jpg",
                url="/static/a.jpg",
                storage="local",
                ref_count=1,
            ),
            OperationLog(
                user_id=user.id,
                module="blog",
                action="create",
                target_type="blog",
                target_id="1",
                detail={"title": "Hello"},
            ),
        ]
    )
    await db_session.commit()
    media = (await db_session.execute(select(Media))).scalar_one()
    log = (await db_session.execute(select(OperationLog))).scalar_one()
    assert media.uploader_id == user.id
    assert log.detail["title"] == "Hello"
