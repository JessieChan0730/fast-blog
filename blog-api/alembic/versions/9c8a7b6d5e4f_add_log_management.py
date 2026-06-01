"""add log management

Revision ID: 9c8a7b6d5e4f
Revises: 2f0b8e9c6a31
Create Date: 2026-05-31 00:00:00.000000+00:00

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9c8a7b6d5e4f"
down_revision: str | None = "2f0b8e9c6a31"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


LOG_PERMISSIONS = [
    ("operation_log:read", "查看操作日志", "operation_log"),
    ("operation_log:delete", "删除操作日志", "operation_log"),
    ("exception_log:read", "查看错误日志", "exception_log"),
    ("exception_log:delete", "删除错误日志", "exception_log"),
    ("visitor_log:read", "查看访客日志", "visitor_log"),
    ("visitor_log:delete", "删除访客日志", "visitor_log"),
    ("login_log:read", "查看登录日志", "login_log"),
    ("login_log:delete", "删除登录日志", "login_log"),
]


def _menu_rows() -> list[dict[str, object]]:
    return [
        {
            "id": 60,
            "parent_id": None,
            "name": "Logs",
            "path": "/logs",
            "component": None,
            "title": "日志管理",
            "icon": "lucide:clipboard-list",
            "order": 600,
            "enabled": True,
            "affix_tab": False,
            "keep_alive": False,
            "hide_in_menu": False,
            "access_codes": [
                "operation_log:read",
                "exception_log:read",
                "visitor_log:read",
                "login_log:read",
            ],
        },
        {
            "id": 61,
            "parent_id": 60,
            "name": "LogOperations",
            "path": "/logs/operations",
            "component": "/logs/operations/index.vue",
            "title": "操作日志",
            "icon": "lucide:list-checks",
            "order": 0,
            "enabled": True,
            "affix_tab": False,
            "keep_alive": False,
            "hide_in_menu": False,
            "access_codes": ["operation_log:read"],
        },
        {
            "id": 62,
            "parent_id": 60,
            "name": "LogExceptions",
            "path": "/logs/exceptions",
            "component": "/logs/exceptions/index.vue",
            "title": "错误日志",
            "icon": "lucide:bug",
            "order": 1,
            "enabled": True,
            "affix_tab": False,
            "keep_alive": False,
            "hide_in_menu": False,
            "access_codes": ["exception_log:read"],
        },
        {
            "id": 63,
            "parent_id": 60,
            "name": "LogVisitors",
            "path": "/logs/visitors",
            "component": "/logs/visitors/index.vue",
            "title": "访客日志",
            "icon": "lucide:monitor-dot",
            "order": 2,
            "enabled": True,
            "affix_tab": False,
            "keep_alive": False,
            "hide_in_menu": False,
            "access_codes": ["visitor_log:read"],
        },
        {
            "id": 64,
            "parent_id": 60,
            "name": "LogLogins",
            "path": "/logs/logins",
            "component": "/logs/logins/index.vue",
            "title": "登录日志",
            "icon": "lucide:log-in",
            "order": 3,
            "enabled": True,
            "affix_tab": False,
            "keep_alive": False,
            "hide_in_menu": False,
            "access_codes": ["login_log:read"],
        },
    ]


def upgrade() -> None:
    op.create_table(
        "exception_log",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("method", sa.String(length=16), nullable=True),
        sa.Column("path", sa.String(length=255), nullable=True),
        sa.Column("query_string", sa.String(length=1024), nullable=True),
        sa.Column("status_code", sa.Integer(), nullable=True),
        sa.Column("exception_type", sa.String(length=128), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("traceback", sa.Text(), nullable=True),
        sa.Column("ip", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_exception_log")),
    )
    op.create_index("idx_exception_created_at", "exception_log", ["created_at"], unique=False)
    op.create_index("idx_exception_path", "exception_log", ["path"], unique=False)

    op.create_table(
        "visitor_log",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("ip", sa.String(length=64), nullable=True),
        sa.Column("method", sa.String(length=16), nullable=True),
        sa.Column("path", sa.String(length=255), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column("referer", sa.String(length=512), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column("browser", sa.String(length=128), nullable=True),
        sa.Column("os", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_visitor_log")),
    )
    op.create_index("idx_visitor_ip_created_at", "visitor_log", ["ip", "created_at"], unique=False)
    op.create_index("idx_visitor_path", "visitor_log", ["path"], unique=False)

    op.create_table(
        "login_log",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("username", sa.String(length=64), nullable=True),
        sa.Column("success", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=True),
        sa.Column("ip", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_login_log")),
    )
    op.create_index(
        "idx_login_user_created_at", "login_log", ["user_id", "created_at"], unique=False
    )
    op.create_index(
        "idx_login_username_created_at", "login_log", ["username", "created_at"], unique=False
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

    bind = op.get_bind()
    codes = [code for code, _, _ in LOG_PERMISSIONS]
    existing_codes = set(
        bind.execute(sa.select(permission_table.c.code).where(permission_table.c.code.in_(codes)))
        .scalars()
        .all()
    )
    missing_permissions = [
        {"code": code, "name": name, "group": group, "description": None}
        for code, name, group in LOG_PERMISSIONS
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
    op.bulk_insert(menu_table, _menu_rows())


def downgrade() -> None:
    bind = op.get_bind()
    codes = [code for code, _, _ in LOG_PERMISSIONS]
    bind.execute(sa.text("DELETE FROM cms_menu WHERE id IN (60, 61, 62, 63, 64)"))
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
    op.drop_index("idx_login_username_created_at", table_name="login_log")
    op.drop_index("idx_login_user_created_at", table_name="login_log")
    op.drop_table("login_log")
    op.drop_index("idx_visitor_path", table_name="visitor_log")
    op.drop_index("idx_visitor_ip_created_at", table_name="visitor_log")
    op.drop_table("visitor_log")
    op.drop_index("idx_exception_path", table_name="exception_log")
    op.drop_index("idx_exception_created_at", table_name="exception_log")
    op.drop_table("exception_log")
