"""Sync the `permission` table with `src.core.constants.Permissions`.

Idempotent. Inserts any missing codes; never deletes. By default also
ensures the `admin` role holds every permission (project convention).

Usage:
    uv run python -m scripts.sync_permissions
    uv run python -m scripts.sync_permissions --no-bind-admin
"""

from __future__ import annotations

import argparse
import asyncio

# Registers every ORM class on Base.metadata so cross-app relationship
# strings can resolve when mappers initialize. See create_superuser.py
# for the same comment.
import src.registry  # noqa: F401

from src.apps.user import services
from src.core.database import AsyncSessionLocal


async def _run(*, auto_bind_admin: bool) -> int:
    async with AsyncSessionLocal() as db:
        result = await services.sync_permissions(
            db, auto_bind_admin=auto_bind_admin
        )
    added = result["added"]
    bound = result["bound_to_admin"]
    if added:
        print(f"+ inserted {len(added)} permission(s): {', '.join(added)}")
    else:
        print("= no new permissions to insert")
    if bound:
        print(f"+ bound {len(bound)} permission(s) to admin: {', '.join(bound)}")
    elif auto_bind_admin:
        print("= admin role already holds every permission")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--no-bind-admin",
        action="store_true",
        help="Skip auto-binding new permissions to the admin role.",
    )
    args = parser.parse_args()
    raise SystemExit(asyncio.run(_run(auto_bind_admin=not args.no_bind_admin)))


if __name__ == "__main__":
    main()
