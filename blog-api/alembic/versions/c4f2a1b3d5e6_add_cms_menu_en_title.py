"""add cms_menu en_title

Revision ID: c4f2a1b3d5e6
Revises: b7e1c2d3a4f5
Create Date: 2026-06-08 00:00:00.000000+00:00

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c4f2a1b3d5e6"
down_revision: str | None = "b7e1c2d3a4f5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# English titles for the default CMS routes, keyed by their (immutable) route name.
# Inlined here on purpose: a migration is a point-in-time snapshot and must not
# depend on application code that may drift after this revision ships.
DEFAULT_EN_TITLES: dict[str, str] = {
    "Dashboard": "Dashboard",
    "Analytics": "Analytics",
    "Content": "Content",
    "ContentArticles": "Articles",
    "ContentArticleEdit": "Edit Article",
    "ContentCategories": "Categories",
    "ContentComments": "Comments",
    "ContentTags": "Tags",
    "Photos": "Photos",
    "FriendLinks": "Friend Links",
    "Site": "Site",
    "SiteProfile": "Site Profile",
    "SiteConfig": "Site Config",
    "System": "System",
    "SystemUsers": "Users",
    "SystemRoles": "Roles",
    "SystemPermissions": "Permissions",
    "SystemCmsMenus": "Route Management",
    "SystemNotifications": "Notifications",
    "SystemRedisCache": "Redis Cache",
    "SystemScheduledTasks": "Scheduled Tasks",
    "Logs": "Logs",
    "LogOperations": "Operation Logs",
    "LogExceptions": "Error Logs",
    "LogVisitors": "Visitor Logs",
    "LogLogins": "Login Logs",
}


def upgrade() -> None:
    op.add_column("cms_menu", sa.Column("en_title", sa.String(length=64), nullable=True))

    menu_table = sa.table(
        "cms_menu",
        sa.column("name", sa.String()),
        sa.column("en_title", sa.String()),
    )
    bind = op.get_bind()
    # Backfill the shipped default routes so existing databases get English
    # titles after `alembic upgrade head`. `sync_default_menus` is insert-only
    # and never touches rows that already exist, so the backfill lives here.
    # Only fill rows that have not been given an English title yet, to avoid
    # clobbering values an admin may have set.
    for name, en_title in DEFAULT_EN_TITLES.items():
        bind.execute(
            menu_table.update()
            .where(menu_table.c.name == name)
            .where(menu_table.c.en_title.is_(None))
            .values(en_title=en_title)
        )


def downgrade() -> None:
    op.drop_column("cms_menu", "en_title")
