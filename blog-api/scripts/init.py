"""Initialize business data on a fresh DB. Run after `alembic upgrade
head` and before `scripts.create_superuser`.

Currently performs:
    - RBAC seed: align `permission` / `role` / `role_permission` with
      `Permissions` and `ROLE_DEFINITIONS` constants
      (`src.core.constants`). See `services.sync_rbac` for the contract.

Reserved for future expansion (NOT implemented yet, listed so this file
stays the obvious home for new init steps):
    - Site config seed: copyright info, image-host config, etc. read from
      a config file (`.env` / `site_config.toml`) into the `site_config`
      table.
    - Other per-environment defaults the CMS needs on first launch.

Strictly idempotent and additive — every step is safe to re-run.
For "I just added a permission, only sync RBAC" use the lighter
`scripts.sync_rbac` instead.

Usage:
    uv run python -m scripts.init
"""

from __future__ import annotations

import asyncio

# Registers every ORM class on Base.metadata so cross-app relationship
# strings can resolve when mappers initialize. Same reason as in
# create_superuser.py / sync_rbac.py.
import src.registry  # noqa: F401

from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.user import services
from src.core.database import AsyncSessionLocal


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
            f"+ inserted {len(result['added_roles'])} role(s): "
            f"{', '.join(result['added_roles'])}"
        )
    else:
        print("= no new roles to insert")

    if result["added_bindings"]:
        print(f"+ added {len(result['added_bindings'])} role-permission binding(s)")
        for role_code, perm_code in result["added_bindings"]:
            print(f"    {role_code} -> {perm_code}")
    else:
        print("= no new role-permission bindings")


async def _run() -> int:
    async with AsyncSessionLocal() as db:
        await _init_rbac(db)
        # Future steps go here, e.g.:
        # await _init_site_config(db)
    return 0


def main() -> None:
    raise SystemExit(asyncio.run(_run()))


if __name__ == "__main__":
    main()
