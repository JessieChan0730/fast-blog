"""add scheduled tasks

Revision ID: b7e1c2d3a4f5
Revises: 9c8a7b6d5e4f
Create Date: 2026-06-03 00:00:00.000000+00:00

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7e1c2d3a4f5"
down_revision: str | None = "9c8a7b6d5e4f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


SCHEDULED_TASK_PERMISSIONS = [
    ("scheduled_task:read", "View scheduled tasks", "scheduled_task"),
    ("scheduled_task:create", "Create scheduled tasks", "scheduled_task"),
    ("scheduled_task:update", "Update scheduled tasks", "scheduled_task"),
    ("scheduled_task:delete", "Delete scheduled tasks", "scheduled_task"),
    ("scheduled_task:execute", "Execute scheduled tasks", "scheduled_task"),
]


def upgrade() -> None:
    id_type = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
    op.create_table(
        "scheduled_task",
        sa.Column("id", id_type, autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("description", sa.String(length=512), nullable=True),
        sa.Column("cron_expr", sa.String(length=64), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("params", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("timeout_seconds", sa.Integer(), nullable=False),
        sa.Column("last_run_at", sa.DateTime(), nullable=True),
        sa.Column("next_run_at", sa.DateTime(), nullable=True),
        sa.Column("created_by", sa.BigInteger(), nullable=True),
        sa.Column("updated_by", sa.BigInteger(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_scheduled_task")),
    )
    op.create_index(
        "idx_scheduled_task_status_next_run",
        "scheduled_task",
        ["status", "next_run_at"],
        unique=False,
    )
    op.create_index(
        "idx_scheduled_task_updated_at",
        "scheduled_task",
        ["updated_at"],
        unique=False,
    )

    op.create_table(
        "scheduled_task_run",
        sa.Column("id", id_type, autoincrement=True, nullable=False),
        sa.Column("task_id", id_type, nullable=False),
        sa.Column("trigger_type", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("stdout", sa.Text(), nullable=True),
        sa.Column("stderr", sa.Text(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("locked_by", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["task_id"],
            ["scheduled_task.id"],
            name=op.f("fk_scheduled_task_run_task_id_scheduled_task"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_scheduled_task_run")),
    )
    op.create_index(
        "idx_scheduled_task_run_status_started",
        "scheduled_task_run",
        ["status", "started_at"],
        unique=False,
    )
    op.create_index(
        "idx_scheduled_task_run_task_created",
        "scheduled_task_run",
        ["task_id", "created_at"],
        unique=False,
    )

    permission_table = sa.table(
        "permission",
        sa.column("id", sa.BigInteger()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("group", sa.String()),
        sa.column("description", sa.String()),
    )
    role_table = sa.table(
        "role",
        sa.column("id", sa.BigInteger()),
        sa.column("code", sa.String()),
    )
    role_permission_table = sa.table(
        "role_permission",
        sa.column("role_id", sa.BigInteger()),
        sa.column("permission_id", sa.BigInteger()),
    )
    menu_table = sa.table(
        "cms_menu",
        sa.column("id", sa.BigInteger()),
        sa.column("parent_id", sa.BigInteger()),
        sa.column("name", sa.String()),
        sa.column("path", sa.String()),
        sa.column("component", sa.String()),
        sa.column("title", sa.String()),
        sa.column("icon", sa.String()),
        sa.column("order", sa.Integer()),
        sa.column("enabled", sa.Boolean()),
        sa.column("affix_tab", sa.Boolean()),
        sa.column("keep_alive", sa.Boolean()),
        sa.column("hide_in_menu", sa.Boolean()),
        sa.column("access_codes", sa.JSON()),
    )

    bind = op.get_bind()
    codes = [code for code, _, _ in SCHEDULED_TASK_PERMISSIONS]
    existing_codes = set(
        bind.execute(sa.select(permission_table.c.code).where(permission_table.c.code.in_(codes)))
        .scalars()
        .all()
    )
    missing_permissions = [
        {"code": code, "name": name, "group": group, "description": None}
        for code, name, group in SCHEDULED_TASK_PERMISSIONS
        if code not in existing_codes
    ]
    if missing_permissions:
        op.bulk_insert(permission_table, missing_permissions)

    admin_role_id = bind.execute(
        sa.select(role_table.c.id).where(role_table.c.code == "admin")
    ).scalar_one_or_none()
    if admin_role_id is not None:
        permission_ids = list(
            bind.execute(sa.select(permission_table.c.id).where(permission_table.c.code.in_(codes)))
            .scalars()
            .all()
        )
        existing_permission_ids = set(
            bind.execute(
                sa.select(role_permission_table.c.permission_id).where(
                    role_permission_table.c.role_id == admin_role_id,
                    role_permission_table.c.permission_id.in_(permission_ids),
                )
            )
            .scalars()
            .all()
        )
        missing_bindings = [
            {"role_id": admin_role_id, "permission_id": permission_id}
            for permission_id in permission_ids
            if permission_id not in existing_permission_ids
        ]
        if missing_bindings:
            op.bulk_insert(role_permission_table, missing_bindings)

    system_menu = bind.execute(
        sa.select(menu_table.c.id, menu_table.c.access_codes).where(menu_table.c.name == "System")
    ).first()
    if system_menu is not None:
        system_id, access_codes = system_menu
        current_codes = access_codes if isinstance(access_codes, list) else []
        if "scheduled_task:read" not in current_codes:
            bind.execute(
                menu_table.update()
                .where(menu_table.c.id == system_id)
                .values(access_codes=[*current_codes, "scheduled_task:read"])
            )

        exists = bind.execute(
            sa.select(menu_table.c.id).where(menu_table.c.name == "SystemScheduledTasks")
        ).scalar_one_or_none()
        if exists is None:
            op.bulk_insert(
                menu_table,
                [
                    {
                        "parent_id": system_id,
                        "name": "SystemScheduledTasks",
                        "path": "/system/scheduled-tasks",
                        "component": "/system/scheduled-tasks/index.vue",
                        "title": "定时任务",
                        "icon": "lucide:timer",
                        "order": 6,
                        "enabled": True,
                        "affix_tab": False,
                        "keep_alive": False,
                        "hide_in_menu": False,
                        "access_codes": ["scheduled_task:read"],
                    }
                ],
            )


def downgrade() -> None:
    bind = op.get_bind()
    codes = [code for code, _, _ in SCHEDULED_TASK_PERMISSIONS]
    bind.execute(sa.text("DELETE FROM cms_menu WHERE name = 'SystemScheduledTasks'"))

    menu_table = sa.table(
        "cms_menu",
        sa.column("id", sa.BigInteger()),
        sa.column("name", sa.String()),
        sa.column("access_codes", sa.JSON()),
    )
    system_menu = bind.execute(
        sa.select(menu_table.c.id, menu_table.c.access_codes).where(menu_table.c.name == "System")
    ).first()
    if system_menu is not None:
        system_id, access_codes = system_menu
        if isinstance(access_codes, list):
            bind.execute(
                menu_table.update()
                .where(menu_table.c.id == system_id)
                .values(
                    access_codes=[code for code in access_codes if code != "scheduled_task:read"]
                )
            )

    bind.execute(
        sa.text(
            """
            DELETE FROM role_permission
            WHERE permission_id IN (
                SELECT id FROM permission WHERE code IN :codes
            )
            """
        ).bindparams(sa.bindparam("codes", expanding=True)),
        {"codes": codes},
    )
    bind.execute(
        sa.text("DELETE FROM permission WHERE code IN :codes").bindparams(
            sa.bindparam("codes", expanding=True)
        ),
        {"codes": codes},
    )

    op.drop_index("idx_scheduled_task_run_task_created", table_name="scheduled_task_run")
    op.drop_index("idx_scheduled_task_run_status_started", table_name="scheduled_task_run")
    op.drop_table("scheduled_task_run")
    op.drop_index("idx_scheduled_task_updated_at", table_name="scheduled_task")
    op.drop_index("idx_scheduled_task_status_next_run", table_name="scheduled_task")
    op.drop_table("scheduled_task")
