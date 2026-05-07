"""Status / type constants kept in one place to avoid stringly-typed code drift."""

from __future__ import annotations


class UserStatus:
    NORMAL = "normal"
    DISABLED = "disabled"


class BlogStatus:
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class CommentStatus:
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    SPAM = "spam"


class FriendLinkStatus:
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class CategoryType:
    BLOG = "blog"
    PHOTO = "photo"


class ConfigValueType:
    STRING = "string"
    INT = "int"
    BOOL = "bool"
    JSON = "json"


class Permissions:
    """Application-defined permission codes (`resource:action`).

    This class IS the source of truth: `services.sync_permissions()`
    reads it on every deploy and inserts any missing rows into the
    `permission` table. To add a new permission:

        1. Add a class attribute here, e.g. `BLOG_READ = "blog:read"`.
        2. (Optional) Add a friendly label to `PERMISSION_LABELS`.
        3. Run `uv run python -m scripts.sync_permissions` (or the
           `create_superuser` script which does it implicitly).

    Never RENAME a code that has already shipped — old `role_permission`
    rows reference it by the underlying string. Removals must go through
    an explicit alembic migration so the deletion is reviewable.
    """

    # User
    USER_READ = "user:read"
    USER_CREATE = "user:create"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"

    # Role
    ROLE_READ = "role:read"
    ROLE_CREATE = "role:create"
    ROLE_UPDATE = "role:update"
    ROLE_DELETE = "role:delete"

    # Permission
    PERMISSION_READ = "permission:read"
    PERMISSION_CREATE = "permission:create"
    PERMISSION_UPDATE = "permission:update"
    PERMISSION_DELETE = "permission:delete"

    @classmethod
    def all(cls) -> list[str]:
        """Every defined permission code, in declaration order."""
        return [
            v
            for k, v in vars(cls).items()
            if not k.startswith("_") and isinstance(v, str)
        ]


# Friendly UI label per code. Optional — sync_permissions falls back to
# the code itself if a label is missing. Operators can also override via
# the CMS (PATCH /permissions/{id}).
PERMISSION_LABELS: dict[str, str] = {
    Permissions.USER_READ: "查看用户",
    Permissions.USER_CREATE: "新增用户",
    Permissions.USER_UPDATE: "编辑用户",
    Permissions.USER_DELETE: "删除用户",
    Permissions.ROLE_READ: "查看角色",
    Permissions.ROLE_CREATE: "新增角色",
    Permissions.ROLE_UPDATE: "编辑角色",
    Permissions.ROLE_DELETE: "删除角色",
    Permissions.PERMISSION_READ: "查看权限",
    Permissions.PERMISSION_CREATE: "新增权限",
    Permissions.PERMISSION_UPDATE: "编辑权限",
    Permissions.PERMISSION_DELETE: "删除权限",
}


class Roles:
    """Built-in role codes."""

    ADMIN = "admin"
    NORMAL_USER = "normal_user"
