"""Initialize business data on a fresh DB. Run after `alembic upgrade
head` and before `scripts.create_superuser`.

Currently performs:
    - RBAC seed: align `permission` / `role` / `role_permission` with
      `Permissions` and `ROLE_DEFINITIONS` constants
      (`src.core.constants`). See `services.sync_rbac` for the contract.
    - CMS menu seed: align default admin route/menu definitions used by
      the mixed router in blog-cms.
    - Profile seed: read README/profile fields, contacts, and tags from
      `.env.<APP_ENV>` and insert missing `profile`, `profile_contact`,
      `tag`, and `profile_tag` rows.

Reserved for future expansion (NOT implemented yet, listed so this file
stays the obvious home for new init steps):
    - Site config seed: copyright info, image-host config, etc. read from
      `.env.<APP_ENV>` into the `site_config` table.
    - Other per-environment defaults the CMS needs on first launch.

Strictly idempotent and additive — every step is safe to re-run.
CMS menu sync is the exception: it also updates code-managed default
routes and removes legacy default routes.
For targeted syncs, use `scripts.sync_rbac` or `scripts.sync_router`.

Usage:
    uv run python -m scripts.init
"""

from __future__ import annotations

import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

# Registers every ORM class on Base.metadata so cross-app relationship
# strings can resolve when mappers initialize. Same reason as in
# create_superuser.py / sync_rbac.py.
import src.registry  # noqa: F401
from src.apps.cms_menu import services as cms_menu_services
from src.apps.profile.models import Profile, ProfileContact, ProfileTag
from src.apps.profile.services import PROFILE_SINGLETON_ID
from src.apps.site_config import services as site_config_services
from src.apps.tag.models import Tag
from src.apps.tag.services import _unique_tag_slug
from src.apps.user import services
from src.core.config import settings
from src.core.database import AsyncSessionLocal

CONTACT_CONFIG = (
    ("github", ("CONTACT_GITHUB",), "/static/icons/github.svg", "https://github.com"),
    ("twitter", ("CONTACT_TWITTER", "CONTACT_X"), "/static/icons/twitter.svg", "https://x.com"),
    (
        "instagram",
        ("CONTACT_INSTAGRAM", "CONTACT_INS"),
        "/static/icons/ins.svg",
        "https://instagram.com",
    ),
    ("steam", ("CONTACT_STEAM",), "/static/icons/steam.svg", "https://steamcommunity.com"),
)


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _profile_tags() -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    for raw in settings.PROFILE_TAGS.split(","):
        name = raw.strip()
        key = name.casefold()
        if not name or key in seen:
            continue
        names.append(name)
        seen.add(key)
    return names


async def _get_or_create_tag(db: AsyncSession, name: str) -> Tag:
    tag = (await db.execute(select(Tag).where(Tag.name == name))).scalar_one_or_none()
    if tag is not None:
        return tag

    tag = Tag(name=name, slug=await _unique_tag_slug(db, name))
    db.add(tag)
    await db.flush()
    return tag


async def _init_rbac(db: AsyncSession) -> None:
    """Step: RBAC seed (permissions + roles + bindings)."""
    print("==> initializing RBAC")
    result = await services.sync_rbac(db)

    if result["added_permissions"]:
        print(
            f"+ inserted {len(result['added_permissions'])} permission(s): "
            f"{', '.join(result['added_permissions'])}"
        )
    else:
        print("= no new permissions to insert")

    if result["added_roles"]:
        print(
            f"+ inserted {len(result['added_roles'])} role(s): {', '.join(result['added_roles'])}"
        )
    else:
        print("= no new roles to insert")

    if result["added_bindings"]:
        print(f"+ added {len(result['added_bindings'])} role-permission binding(s)")
        for role_code, perm_code in result["added_bindings"]:
            print(f"    {role_code} -> {perm_code}")
    else:
        print("= no new role-permission bindings")


async def _init_cms_menus(db: AsyncSession) -> None:
    """Step: CMS menu sync (backend route tree for mixed routing)."""
    print("==> initializing CMS menus")
    result = await cms_menu_services.sync_default_menus(db)

    if result["added_menus"]:
        print(
            f"+ inserted {len(result['added_menus'])} CMS menu(s): "
            f"{', '.join(result['added_menus'])}"
        )
    else:
        print("= no CMS menus to insert")

    if result["updated_menus"]:
        print(
            f"+ updated {len(result['updated_menus'])} CMS menu(s): "
            f"{', '.join(result['updated_menus'])}"
        )
    else:
        print("= no CMS menus to update")

    if result["removed_menus"]:
        print(
            f"+ removed {len(result['removed_menus'])} CMS menu(s): "
            f"{', '.join(result['removed_menus'])}"
        )
    else:
        print("= no CMS menus to remove")


async def _init_profile(db: AsyncSession) -> None:
    """Step: public README/profile seed from .env.<APP_ENV>."""
    print("==> initializing profile")

    nickname = _clean(settings.PROFILE_NICKNAME)
    profile = (
        await db.execute(select(Profile).where(Profile.id == PROFILE_SINGLETON_ID))
    ).scalar_one_or_none()

    if profile is None and nickname is None:
        print("= PROFILE_NICKNAME is empty; skipping profile bootstrap")
        return

    added_profile = False
    changed_fields: list[str] = []
    if profile is None:
        profile = Profile(id=PROFILE_SINGLETON_ID, nickname=nickname)
        db.add(profile)
        await db.flush()
        added_profile = True
    else:
        if not profile.nickname and nickname:
            profile.nickname = nickname
            changed_fields.append("nickname")

    scalar_fields = {
        "avatar": settings.PROFILE_AVATAR,
        "signature": settings.PROFILE_SIGNATURE,
        "bio": settings.PROFILE_BIO,
        "location": settings.PROFILE_LOCATION,
        "mbti": settings.PROFILE_MBTI,
        "job": settings.PROFILE_JOB,
    }
    for field, raw_value in scalar_fields.items():
        value = _clean(raw_value)
        if value is None or getattr(profile, field):
            continue
        setattr(profile, field, value)
        changed_fields.append(field)

    existing_contacts = {
        contact.platform_key: contact
        for contact in (
            await db.execute(select(ProfileContact).where(ProfileContact.profile_id == profile.id))
        ).scalars()
    }
    added_contacts: list[str] = []
    updated_contacts: list[str] = []
    for sort, (platform_key, env_keys, icon, default_url) in enumerate(CONTACT_CONFIG):
        url = next(
            (
                cleaned
                for env_key in env_keys
                if (cleaned := _clean(getattr(settings, env_key))) is not None
            ),
            default_url,
        )

        label = f"{platform_key}@{profile.nickname}"
        contact = existing_contacts.get(platform_key)
        if contact is None:
            db.add(
                ProfileContact(
                    profile_id=profile.id,
                    platform_key=platform_key,
                    label=label,
                    icon=icon,
                    url=url,
                    sort=sort,
                )
            )
            added_contacts.append(platform_key)
            continue

        updated = False
        if not contact.url:
            contact.url = url
            updated = True
        if not contact.label:
            contact.label = label
            updated = True
        if not contact.icon:
            contact.icon = icon
            updated = True
        if updated:
            updated_contacts.append(platform_key)

    existing_profile_tag_ids = set(
        (
            await db.execute(select(ProfileTag.tag_id).where(ProfileTag.profile_id == profile.id))
        ).scalars()
    )
    added_tags: list[str] = []
    added_tag_links: list[str] = []
    for sort, tag_name in enumerate(_profile_tags()):
        existed = (
            await db.execute(select(Tag.id).where(Tag.name == tag_name))
        ).scalar_one_or_none() is not None
        tag = await _get_or_create_tag(db, tag_name)
        if not existed:
            added_tags.append(tag.name)
        if tag.id not in existing_profile_tag_ids:
            db.add(ProfileTag(profile_id=profile.id, tag_id=tag.id, sort=sort))
            existing_profile_tag_ids.add(tag.id)
            added_tag_links.append(tag.name)

    if (
        added_profile
        or changed_fields
        or added_contacts
        or updated_contacts
        or added_tags
        or added_tag_links
    ):
        await db.commit()

    if added_profile:
        print(f"+ created profile id={profile.id} nickname={profile.nickname!r}")
    elif changed_fields:
        print(f"+ filled profile field(s): {', '.join(changed_fields)}")
    else:
        print("= no profile fields to insert")

    if added_contacts:
        print(f"+ inserted {len(added_contacts)} contact(s): {', '.join(added_contacts)}")
    elif updated_contacts:
        print(f"+ filled {len(updated_contacts)} contact(s): {', '.join(updated_contacts)}")
    else:
        print("= no contacts to insert")

    if added_tags:
        print(f"+ inserted {len(added_tags)} tag(s): {', '.join(added_tags)}")
    else:
        print("= no tags to insert")

    if added_tag_links:
        print(f"+ linked {len(added_tag_links)} profile tag(s): {', '.join(added_tag_links)}")
    else:
        print("= no profile tags to link")


async def _init_site_configs(db: AsyncSession) -> None:
    """Step: site config seed from .env.<APP_ENV>."""
    print("==> initializing site configs")
    added_keys = await site_config_services.ensure_default_site_configs(db)

    if added_keys:
        print(f"+ inserted {len(added_keys)} site config(s): {', '.join(added_keys)}")
    else:
        print("= no site configs to insert")


async def _run() -> int:
    async with AsyncSessionLocal() as db:
        await _init_rbac(db)
        await _init_cms_menus(db)
        await _init_profile(db)
        await _init_site_configs(db)
    return 0


def main() -> None:
    raise SystemExit(asyncio.run(_run()))


if __name__ == "__main__":
    main()
