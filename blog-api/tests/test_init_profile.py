"""Tests for README/profile bootstrap data seeded by scripts.init."""

from __future__ import annotations

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

import scripts.init as init_script
from src.apps.profile.models import Profile, ProfileContact, ProfileTag
from src.apps.profile.services import PROFILE_SINGLETON_ID
from src.apps.tag.models import Tag

PROFILE_SETTING_KEYS = (
    "PROFILE_NICKNAME",
    "PROFILE_AVATAR",
    "PROFILE_SIGNATURE",
    "PROFILE_BIO",
    "PROFILE_LOCATION",
    "PROFILE_MBTI",
    "PROFILE_JOB",
    "PROFILE_TAGS",
    "CONTACT_TWITTER",
    "CONTACT_INSTAGRAM",
    "CONTACT_STEAM",
    "CONTACT_GITHUB",
    "CONTACT_X",
    "CONTACT_INS",
)


def set_profile_settings(monkeypatch: pytest.MonkeyPatch, **values: str) -> None:
    for key in PROFILE_SETTING_KEYS:
        monkeypatch.setattr(init_script.settings, key, values.get(key, ""))


async def count_rows(db: AsyncSession, model: type) -> int:
    return (await db.execute(select(func.count()).select_from(model))).scalar_one()


async def test_init_profile_skips_when_nickname_is_empty(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_profile_settings(
        monkeypatch,
        PROFILE_TAGS="FastAPI,Python",
        CONTACT_GITHUB="https://github.com/neo",
    )

    await init_script._init_profile(db_session)

    assert await count_rows(db_session, Profile) == 0
    assert await count_rows(db_session, ProfileContact) == 0
    assert await count_rows(db_session, ProfileTag) == 0
    assert await count_rows(db_session, Tag) == 0


async def test_init_profile_creates_full_payload(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_profile_settings(
        monkeypatch,
        PROFILE_NICKNAME="Neo",
        PROFILE_AVATAR="/static/avatar.png",
        PROFILE_SIGNATURE="Wake up",
        PROFILE_BIO="Writes code and notes.",
        PROFILE_LOCATION="Matrix",
        PROFILE_MBTI="INTJ",
        PROFILE_JOB="Operator",
        PROFILE_TAGS="FastAPI, Python, FastAPI",
        CONTACT_GITHUB="https://github.com/neo",
        CONTACT_TWITTER="https://twitter.com/neo",
        CONTACT_INSTAGRAM="https://instagram.com/neo",
        CONTACT_STEAM="https://steamcommunity.com/id/neo",
    )

    await init_script._init_profile(db_session)

    profile = (
        await db_session.execute(select(Profile).where(Profile.id == PROFILE_SINGLETON_ID))
    ).scalar_one()
    assert profile.nickname == "Neo"
    assert profile.avatar == "/static/avatar.png"
    assert profile.signature == "Wake up"
    assert profile.bio == "Writes code and notes."
    assert profile.location == "Matrix"
    assert profile.mbti == "INTJ"
    assert profile.job == "Operator"

    contacts = (
        (await db_session.execute(select(ProfileContact).order_by(ProfileContact.sort.asc())))
        .scalars()
        .all()
    )
    assert [contact.platform_key for contact in contacts] == [
        "github",
        "twitter",
        "instagram",
        "steam",
    ]
    assert [contact.label for contact in contacts] == [
        "github@Neo",
        "twitter@Neo",
        "instagram@Neo",
        "steam@Neo",
    ]
    assert [contact.icon for contact in contacts] == [
        "/static/icons/github.svg",
        "/static/icons/twitter.svg",
        "/static/icons/ins.svg",
        "/static/icons/steam.svg",
    ]

    tags = (await db_session.execute(select(Tag).order_by(Tag.id.asc()))).scalars().all()
    assert [(tag.name, tag.slug) for tag in tags] == [
        ("FastAPI", "fastapi"),
        ("Python", "python"),
    ]

    links = (
        (await db_session.execute(select(ProfileTag).order_by(ProfileTag.sort.asc())))
        .scalars()
        .all()
    )
    assert [(link.profile_id, link.tag_id, link.sort) for link in links] == [
        (PROFILE_SINGLETON_ID, tags[0].id, 0),
        (PROFILE_SINGLETON_ID, tags[1].id, 1),
    ]


async def test_init_profile_is_idempotent(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_profile_settings(
        monkeypatch,
        PROFILE_NICKNAME="Neo",
        PROFILE_TAGS="FastAPI,Python",
        CONTACT_GITHUB="https://github.com/neo",
    )

    await init_script._init_profile(db_session)
    await init_script._init_profile(db_session)

    assert await count_rows(db_session, Profile) == 1
    assert await count_rows(db_session, ProfileContact) == 4
    assert await count_rows(db_session, ProfileTag) == 2
    assert await count_rows(db_session, Tag) == 2


async def test_init_profile_inserts_default_contacts_when_env_urls_are_empty(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_profile_settings(monkeypatch, PROFILE_NICKNAME="Neo")

    await init_script._init_profile(db_session)

    contacts = (
        (await db_session.execute(select(ProfileContact).order_by(ProfileContact.sort.asc())))
        .scalars()
        .all()
    )
    assert [contact.platform_key for contact in contacts] == [
        "github",
        "twitter",
        "instagram",
        "steam",
    ]
    assert [contact.url for contact in contacts] == [
        "https://github.com",
        "https://x.com",
        "https://instagram.com",
        "https://steamcommunity.com",
    ]


async def test_init_profile_maps_legacy_contact_env_names_to_canonical_keys(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_profile_settings(
        monkeypatch,
        PROFILE_NICKNAME="Neo",
        CONTACT_X="https://x.com/neo",
        CONTACT_INS="https://instagram.com/neo",
    )

    await init_script._init_profile(db_session)

    contacts = (
        (await db_session.execute(select(ProfileContact).order_by(ProfileContact.sort.asc())))
        .scalars()
        .all()
    )
    assert [contact.platform_key for contact in contacts] == [
        "github",
        "twitter",
        "instagram",
        "steam",
    ]
    assert [contact.url for contact in contacts] == [
        "https://github.com",
        "https://x.com/neo",
        "https://instagram.com/neo",
        "https://steamcommunity.com",
    ]


async def test_init_profile_fills_only_missing_existing_values(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    fastapi = Tag(name="FastAPI", slug="fastapi")
    profile = Profile(
        id=PROFILE_SINGLETON_ID,
        nickname="Existing",
        signature="keep me",
        contacts=[
            ProfileContact(
                platform_key="github",
                label="custom",
                icon="/custom.svg",
                url="https://old.example/github",
                sort=9,
            ),
            ProfileContact(platform_key="twitter", label=None, icon=None, url="", sort=7),
        ],
    )
    db_session.add_all([fastapi, profile])
    await db_session.commit()

    set_profile_settings(
        monkeypatch,
        PROFILE_NICKNAME="New",
        PROFILE_AVATAR="/static/new-avatar.png",
        PROFILE_SIGNATURE="replace me",
        PROFILE_TAGS="FastAPI,Docker",
        CONTACT_GITHUB="https://github.com/new",
        CONTACT_TWITTER="https://twitter.com/existing",
    )

    await init_script._init_profile(db_session)

    profile = (
        await db_session.execute(select(Profile).where(Profile.id == PROFILE_SINGLETON_ID))
    ).scalar_one()
    assert profile.nickname == "Existing"
    assert profile.signature == "keep me"
    assert profile.avatar == "/static/new-avatar.png"

    contacts = {
        contact.platform_key: contact
        for contact in (await db_session.execute(select(ProfileContact))).scalars().all()
    }
    assert contacts["github"].label == "custom"
    assert contacts["github"].icon == "/custom.svg"
    assert contacts["github"].url == "https://old.example/github"
    assert contacts["twitter"].label == "twitter@Existing"
    assert contacts["twitter"].icon == "/static/icons/twitter.svg"
    assert contacts["twitter"].url == "https://twitter.com/existing"
    assert contacts["instagram"].label == "instagram@Existing"
    assert contacts["instagram"].icon == "/static/icons/ins.svg"
    assert contacts["instagram"].url == "https://instagram.com"
    assert contacts["steam"].label == "steam@Existing"
    assert contacts["steam"].icon == "/static/icons/steam.svg"
    assert contacts["steam"].url == "https://steamcommunity.com"

    tags = (await db_session.execute(select(Tag).order_by(Tag.name))).scalars().all()
    assert [(tag.name, tag.slug) for tag in tags] == [
        ("Docker", "docker"),
        ("FastAPI", "fastapi"),
    ]
    assert await count_rows(db_session, ProfileTag) == 2
