"""Sync CMS backend route/menu defaults with application code.

Idempotently aligns `cms_menu` rows managed by `DEFAULT_CMS_MENUS`.
Default routes are code-managed: existing default route fields are
updated to match code, missing default routes are inserted, and legacy
default routes listed by the service are removed.

Usage:
    uv run python -m scripts.sync_router
"""

from __future__ import annotations

import asyncio

# Registers every ORM class on Base.metadata so cross-app relationship
# strings can resolve when mappers initialize. See sync_rbac.py.
import src.registry  # noqa: F401
from src.apps.cms_menu import services
from src.core.database import AsyncSessionLocal


def _print_group(label: str, items: list[str], empty_message: str) -> None:
    if items:
        print(f"+ {label} {len(items)} CMS menu(s): {', '.join(items)}")
        return
    print(f"= {empty_message}")


async def _run() -> int:
    async with AsyncSessionLocal() as db:
        result = await services.sync_default_menus(db)

    _print_group("inserted", result["added_menus"], "no CMS menus to insert")
    _print_group("updated", result["updated_menus"], "no CMS menus to update")
    _print_group("removed", result["removed_menus"], "no CMS menus to remove")
    return 0


def main() -> None:
    raise SystemExit(asyncio.run(_run()))


if __name__ == "__main__":
    main()
