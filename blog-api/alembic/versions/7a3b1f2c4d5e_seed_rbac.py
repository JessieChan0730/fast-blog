"""seed rbac

Seed reference data for RBAC: 12 permissions, 2 roles (admin / normal_user)
and the role↔permission links between them. The first super-user is NOT
created here — it's a secret and ships via `scripts/create_superuser.py`
instead.

This migration is intentionally a *data* migration; there are no schema
changes. We hand-rolled it because autogenerate doesn't track row data.

Revision ID: 7a3b1f2c4d5e
Revises: 0456b85c6842
Create Date: 2026-05-07 00:00:00.000000+00:00
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

from src.core.constants import Permissions, Roles

# revision identifiers, used by Alembic.
revision: str = "7a3b1f2c4d5e"
down_revision: Union[str, None] = "0456b85c6842"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ---------------------------------------------------------------------------
# Seed payload — kept here verbatim so the migration is self-contained and
# reviewable in isolation. Codes are pulled from `Permissions` / `Roles`
# constants so a typo in either place breaks at import time, not at SQL
# time.
# ---------------------------------------------------------------------------

PERMISSION_ROWS: list[dict[str, str | None]] = [
    # User
    {"code": Permissions.USER_READ,   "name": "查看用户", "group": "user",
     "description": "List/get users"},
    {"code": Permissions.USER_CREATE, "name": "新增用户", "group": "user",
     "description": "Create users"},
    {"code": Permissions.USER_UPDATE, "name": "编辑用户", "group": "user",
     "description": "Update profile, status, password, roles"},
    {"code": Permissions.USER_DELETE, "name": "删除用户", "group": "user",
     "description": "Soft-delete users"},

    # Role
    {"code": Permissions.ROLE_READ,   "name": "查看角色", "group": "role",
     "description": "List/get roles"},
    {"code": Permissions.ROLE_CREATE, "name": "新增角色", "group": "role",
     "description": "Create roles"},
    {"code": Permissions.ROLE_UPDATE, "name": "编辑角色", "group": "role",
     "description": "Update role + assign permissions"},
    {"code": Permissions.ROLE_DELETE, "name": "删除角色", "group": "role",
     "description": "Delete roles"},

    # Permission
    {"code": Permissions.PERMISSION_READ,   "name": "查看权限", "group": "permission",
     "description": "List/get permissions"},
    {"code": Permissions.PERMISSION_CREATE, "name": "新增权限", "group": "permission",
     "description": "Create permissions"},
    {"code": Permissions.PERMISSION_UPDATE, "name": "编辑权限", "group": "permission",
     "description": "Update permissions"},
    {"code": Permissions.PERMISSION_DELETE, "name": "删除权限", "group": "permission",
     "description": "Delete permissions"},
]

ROLE_ROWS: list[dict[str, str | None]] = [
    {"code": Roles.ADMIN,       "name": "管理员",
     "description": "Full CMS access. Holds every permission code."},
    {"code": Roles.NORMAL_USER, "name": "普通用户",
     "description": "Front-end / blog reader. Currently only user:read."},
]

# Role → permission code mapping. Translated to (role_id, permission_id)
# pairs at upgrade-time after we know the autoincrement IDs.
ROLE_PERMISSION_MAP: dict[str, list[str]] = {
    Roles.ADMIN: [row["code"] for row in PERMISSION_ROWS],  # all 12
    Roles.NORMAL_USER: [Permissions.USER_READ],
}

ALL_PERMISSION_CODES: list[str] = [row["code"] for row in PERMISSION_ROWS]
ALL_ROLE_CODES: list[str] = [row["code"] for row in ROLE_ROWS]


# ---------------------------------------------------------------------------
# Ad-hoc table shims. Migrations should NEVER import live ORM models — the
# models evolve, this migration is frozen in time. These minimal `sa.table`
# definitions only cover the columns this migration touches.
# ---------------------------------------------------------------------------


def _permission_table() -> sa.sql.expression.TableClause:
    return sa.table(
        "permission",
        sa.column("id", sa.BigInteger),
        sa.column("code", sa.String),
        sa.column("name", sa.String),
        sa.column("group", sa.String),
        sa.column("description", sa.String),
    )


def _role_table() -> sa.sql.expression.TableClause:
    return sa.table(
        "role",
        sa.column("id", sa.BigInteger),
        sa.column("code", sa.String),
        sa.column("name", sa.String),
        sa.column("description", sa.String),
    )


def _role_permission_table() -> sa.sql.expression.TableClause:
    return sa.table(
        "role_permission",
        sa.column("role_id", sa.BigInteger),
        sa.column("permission_id", sa.BigInteger),
    )


# ---------------------------------------------------------------------------
# upgrade / downgrade
# ---------------------------------------------------------------------------


def upgrade() -> None:
    permission = _permission_table()
    role = _role_table()
    role_permission = _role_permission_table()
    bind = op.get_bind()

    # 1. permissions — skip codes that already exist (sync_permissions may
    #    have inserted them ahead of this migration on a partially-bootstrapped
    #    DB). Idempotency lets ops re-run `alembic upgrade head` safely.
    already_perm = {
        row[0]
        for row in bind.execute(
            sa.select(permission.c.code).where(
                permission.c.code.in_(ALL_PERMISSION_CODES)
            )
        ).all()
    }
    new_perm_rows = [r for r in PERMISSION_ROWS if r["code"] not in already_perm]
    if new_perm_rows:
        op.bulk_insert(permission, new_perm_rows)

    # 2. roles — same idempotency
    already_role = {
        row[0]
        for row in bind.execute(
            sa.select(role.c.code).where(role.c.code.in_(ALL_ROLE_CODES))
        ).all()
    }
    new_role_rows = [r for r in ROLE_ROWS if r["code"] not in already_role]
    if new_role_rows:
        op.bulk_insert(role, new_role_rows)

    # 3. resolve IDs by code (autoincrement, so we can't predict them).
    perm_id_by_code: dict[str, int] = dict(
        bind.execute(
            sa.select(permission.c.code, permission.c.id).where(
                permission.c.code.in_(ALL_PERMISSION_CODES)
            )
        ).all()
    )
    role_id_by_code: dict[str, int] = dict(
        bind.execute(
            sa.select(role.c.code, role.c.id).where(
                role.c.code.in_(ALL_ROLE_CODES)
            )
        ).all()
    )

    # 4. link rows — also idempotent (skip pairs that already exist)
    desired_links: list[tuple[int, int]] = []
    for role_code, perm_codes in ROLE_PERMISSION_MAP.items():
        rid = role_id_by_code[role_code]
        for pcode in perm_codes:
            desired_links.append((rid, perm_id_by_code[pcode]))

    if desired_links:
        existing_links = {
            (r[0], r[1])
            for r in bind.execute(
                sa.select(
                    role_permission.c.role_id, role_permission.c.permission_id
                ).where(
                    role_permission.c.role_id.in_({rid for rid, _ in desired_links}),
                    role_permission.c.permission_id.in_(
                        {pid for _, pid in desired_links}
                    ),
                )
            ).all()
        }
        new_link_rows = [
            {"role_id": rid, "permission_id": pid}
            for rid, pid in desired_links
            if (rid, pid) not in existing_links
        ]
        if new_link_rows:
            op.bulk_insert(role_permission, new_link_rows)


def downgrade() -> None:
    permission = _permission_table()
    role = _role_table()
    role_permission = _role_permission_table()

    bind = op.get_bind()

    # Resolve IDs the same way upgrade() did so we only delete what we
    # seeded — never touch rows an operator added through the CMS.
    perm_ids = [
        row[0]
        for row in bind.execute(
            sa.select(permission.c.id).where(
                permission.c.code.in_(ALL_PERMISSION_CODES)
            )
        ).all()
    ]
    role_ids = [
        row[0]
        for row in bind.execute(
            sa.select(role.c.id).where(role.c.code.in_(ALL_ROLE_CODES))
        ).all()
    ]

    if role_ids and perm_ids:
        bind.execute(
            sa.delete(role_permission).where(
                role_permission.c.role_id.in_(role_ids),
                role_permission.c.permission_id.in_(perm_ids),
            )
        )
    if role_ids:
        bind.execute(sa.delete(role).where(role.c.id.in_(role_ids)))
    if perm_ids:
        bind.execute(sa.delete(permission).where(permission.c.id.in_(perm_ids)))
