"""Sync `permission` / `role` / `role_permission` with the constants in
`src.core.constants` (`Permissions` and `ROLE_DEFINITIONS`).

Idempotent and strictly additive: inserts missing rows and missing
bindings, never deletes. Removals must go through an explicit alembic
migration so they're reviewable.

Usage:
    uv run python -m scripts.sync_rbac
"""

from __future__ import annotations

import asyncio

# Registers every ORM class on Base.metadata so cross-app relationship
# strings can resolve when mappers initialize. See create_superuser.py
# for the same comment.
import src.registry  # noqa: F401

from src.apps.user import services
from src.core.database import AsyncSessionLocal


async def _run() -> int:
    async with AsyncSessionLocal() as db:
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

    return 0


def main() -> None:
    raise SystemExit(asyncio.run(_run()))


if __name__ == "__main__":
    main()
