"""Create or reset the first super-user account.

Two ways to invoke (env-driven is preferred for CI / prod automation):

    ADMIN_USERNAME=admin ADMIN_PASSWORD=secret \
        uv run python -m scripts.create_superuser

    uv run python -m scripts.create_superuser \
        --username admin --password secret [--email admin@example.com]

Defaults: `--username admin`. Password is required (no default — exit 2
if missing).

Idempotent:
    - If the user already exists, the script EXITS WITHOUT CHANGES.
    - Pass `--force` to reset the password, ensure `is_super=True`,
      `status=normal`, undelete, and rebind to the `admin` role.

The script also runs `services.sync_rbac()` first, so a fresh deploy
or one with newly-added permission/role definitions ends up consistent
in a single command — including creating the `admin` role itself.

Prerequisites:
    `alembic upgrade head` must have run (this script needs the schema
    in place; all RBAC seed data is then created by `sync_rbac`).
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

# Importing the registry registers every ORM class on Base.metadata so
# cross-app relationship strings (e.g. User.blogs -> "Blog") can resolve
# when the User mapper initializes. Without this, the first ORM query
# raises `InvalidRequestError: expression 'Blog' failed to locate a name`.
import src.registry  # noqa: F401

from src.apps.user import services
from src.core.constants import Roles, UserStatus
from src.core.database import AsyncSessionLocal


async def _run(args: argparse.Namespace) -> int:
    async with AsyncSessionLocal() as db:
        # Step 1: align permissions, roles, and bindings with the
        # source-of-truth constants. Cheap, idempotent, additive only.
        sync = await services.sync_rbac(db)
        if sync["added_permissions"]:
            print(
                f"+ synced {len(sync['added_permissions'])} new permission(s): "
                f"{', '.join(sync['added_permissions'])}"
            )
        if sync["added_roles"]:
            print(
                f"+ synced {len(sync['added_roles'])} new role(s): "
                f"{', '.join(sync['added_roles'])}"
            )
        if sync["added_bindings"]:
            print(
                f"+ added {len(sync['added_bindings'])} role-permission binding(s)"
            )

        # Step 2: locate the admin role (sync_rbac just guaranteed it exists).
        admin_role = await services.get_role_by_code(db, Roles.ADMIN)
        assert admin_role is not None, "sync_rbac did not create the admin role"

        # Step 3: create or update the super-user.
        existing = await services.get_user_by_username(
            db, args.username, include_deleted=True
        )

        if existing is not None and not args.force:
            print(
                f"= user {args.username!r} already exists "
                f"(id={existing.id}); skipping. Pass --force to overwrite."
            )
            return 0

        if existing is not None and args.force:
            await services.admin_reset_password(db, existing, args.password)
            existing.is_super = True
            existing.status = UserStatus.NORMAL
            existing.deleted_at = None
            existing.roles = [admin_role]
            if args.email:
                existing.email = args.email
            await db.commit()
            print(f"+ updated super user id={existing.id} username={existing.username!r}")
            return 0

        try:
            user = await services.create_user(
                db,
                username=args.username,
                password=args.password,
                email=args.email,
                is_super=True,
                role_ids=[admin_role.id],
            )
        except services.ConflictError as exc:
            # Race / duplicate email; surface clearly.
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1

        print(f"+ created super user id={user.id} username={user.username!r}")
        return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create or reset the first super-user.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--username",
        default=os.getenv("ADMIN_USERNAME", "admin"),
        help="default: 'admin' (env: ADMIN_USERNAME)",
    )
    parser.add_argument(
        "--password",
        default=os.getenv("ADMIN_PASSWORD"),
        help="required (env: ADMIN_PASSWORD)",
    )
    parser.add_argument(
        "--email",
        default=os.getenv("ADMIN_EMAIL"),
        help="optional (env: ADMIN_EMAIL)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite an existing user with the same username",
    )
    args = parser.parse_args()

    if not args.password:
        print(
            "ERROR: must supply --password or ADMIN_PASSWORD env var.",
            file=sys.stderr,
        )
        raise SystemExit(2)

    raise SystemExit(asyncio.run(_run(args)))


if __name__ == "__main__":
    main()
