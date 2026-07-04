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


class ScheduledTaskStatus:
    ENABLED = "enabled"
    DISABLED = "disabled"


class ScheduledTaskTriggerType:
    SCHEDULE = "schedule"
    MANUAL = "manual"


class ScheduledTaskRunStatus:
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    SKIPPED = "skipped"


class Permissions:
    """Application-defined permission codes (`resource:action`).

    This class IS the source of truth: `services.sync_rbac()` reads it
    on every deploy and inserts any missing rows into the `permission`
    table. To add a new permission:

        1. Add a class attribute here, e.g. `BLOG_READ = "blog:read"`.
        2. (Optional) Add a friendly label to `PERMISSION_LABELS`.
        3. Run `uv run python -m scripts.sync_rbac` (or the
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

    # CMS menu
    CMS_MENU_READ = "cms_menu:read"
    CMS_MENU_CREATE = "cms_menu:create"
    CMS_MENU_UPDATE = "cms_menu:update"
    CMS_MENU_DELETE = "cms_menu:delete"

    # Content
    ARTICLE_READ = "article:read"
    ARTICLE_CREATE = "article:create"
    ARTICLE_UPDATE = "article:update"
    ARTICLE_DELETE = "article:delete"
    CATEGORY_READ = "category:read"
    CATEGORY_CREATE = "category:create"
    CATEGORY_UPDATE = "category:update"
    CATEGORY_DELETE = "category:delete"
    COMMENT_READ = "comment:read"
    COMMENT_CREATE = "comment:create"
    COMMENT_UPDATE = "comment:update"
    COMMENT_DELETE = "comment:delete"

    # Photos
    PHOTO_READ = "photo:read"
    PHOTO_CREATE = "photo:create"
    PHOTO_UPDATE = "photo:update"
    PHOTO_DELETE = "photo:delete"

    # Friend links
    FRIEND_LINK_READ = "friend_link:read"
    FRIEND_LINK_UPDATE = "friend_link:update"
    FRIEND_LINK_DELETE = "friend_link:delete"

    # Tag
    TAG_READ = "tag:read"
    TAG_CREATE = "tag:create"
    TAG_UPDATE = "tag:update"
    TAG_DELETE = "tag:delete"

    # Site
    SITE_PROFILE_READ = "site_profile:read"
    SITE_PROFILE_UPDATE = "site_profile:update"
    SITE_CONFIG_READ = "site_config:read"
    SITE_CONFIG_UPDATE = "site_config:update"

    # Notification
    NOTIFICATION_READ = "notification:read"
    NOTIFICATION_DELETE = "notification:delete"

    # Redis cache
    REDIS_CACHE_READ = "redis_cache:read"
    REDIS_CACHE_DELETE = "redis_cache:delete"

    # Scheduled tasks
    SCHEDULED_TASK_READ = "scheduled_task:read"
    SCHEDULED_TASK_CREATE = "scheduled_task:create"
    SCHEDULED_TASK_UPDATE = "scheduled_task:update"
    SCHEDULED_TASK_DELETE = "scheduled_task:delete"
    SCHEDULED_TASK_EXECUTE = "scheduled_task:execute"

    # Logs
    OPERATION_LOG_READ = "operation_log:read"
    OPERATION_LOG_DELETE = "operation_log:delete"
    EXCEPTION_LOG_READ = "exception_log:read"
    EXCEPTION_LOG_DELETE = "exception_log:delete"
    VISITOR_LOG_READ = "visitor_log:read"
    VISITOR_LOG_DELETE = "visitor_log:delete"
    LOGIN_LOG_READ = "login_log:read"
    LOGIN_LOG_DELETE = "login_log:delete"

    @classmethod
    def all(cls) -> list[str]:
        """Every defined permission code, in declaration order."""
        return [v for k, v in vars(cls).items() if not k.startswith("_") and isinstance(v, str)]


# Friendly UI label per code. Optional — sync_rbac falls back to the
# code itself if a label is missing. Operators can also override via
# the CMS (PATCH /permissions/{id}).
PERMISSION_LABELS: dict[str, str] = {
    Permissions.CMS_MENU_CREATE: "Create CMS route",
    Permissions.CMS_MENU_DELETE: "Delete CMS route",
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
    Permissions.CMS_MENU_READ: "查看路由",
    Permissions.CMS_MENU_UPDATE: "编辑路由",
    Permissions.ARTICLE_READ: "查看文章",
    Permissions.ARTICLE_CREATE: "新增文章",
    Permissions.ARTICLE_UPDATE: "编辑文章",
    Permissions.ARTICLE_DELETE: "删除文章",
    Permissions.CATEGORY_READ: "查看分类",
    Permissions.CATEGORY_CREATE: "新增分类",
    Permissions.CATEGORY_UPDATE: "编辑分类",
    Permissions.CATEGORY_DELETE: "删除分类",
    Permissions.COMMENT_READ: "查看评论",
    Permissions.COMMENT_CREATE: "管理员回复",
    Permissions.COMMENT_UPDATE: "审核评论",
    Permissions.COMMENT_DELETE: "删除评论",
    Permissions.PHOTO_READ: "查看相册",
    Permissions.PHOTO_CREATE: "新增照片",
    Permissions.PHOTO_UPDATE: "编辑照片",
    Permissions.PHOTO_DELETE: "删除照片",
    Permissions.FRIEND_LINK_READ: "查看友链",
    Permissions.FRIEND_LINK_UPDATE: "审核友链",
    Permissions.FRIEND_LINK_DELETE: "删除友链",
    Permissions.TAG_READ: "查看标签",
    Permissions.TAG_CREATE: "新增标签",
    Permissions.TAG_UPDATE: "编辑标签",
    Permissions.TAG_DELETE: "删除标签",
    Permissions.SITE_PROFILE_READ: "查看站点资料",
    Permissions.SITE_PROFILE_UPDATE: "编辑站点资料",
    Permissions.SITE_CONFIG_READ: "查看站点配置",
    Permissions.SITE_CONFIG_UPDATE: "Edit site config",
    Permissions.NOTIFICATION_READ: "查看通知",
    Permissions.NOTIFICATION_DELETE: "删除通知",
    Permissions.REDIS_CACHE_READ: "查看 Redis 缓存",
    Permissions.REDIS_CACHE_DELETE: "删除 Redis 缓存",
    Permissions.SCHEDULED_TASK_READ: "查看定时任务",
    Permissions.SCHEDULED_TASK_CREATE: "新增定时任务",
    Permissions.SCHEDULED_TASK_UPDATE: "编辑定时任务",
    Permissions.SCHEDULED_TASK_DELETE: "删除定时任务",
    Permissions.SCHEDULED_TASK_EXECUTE: "执行定时任务",
    Permissions.OPERATION_LOG_READ: "查看操作日志",
    Permissions.OPERATION_LOG_DELETE: "删除操作日志",
    Permissions.EXCEPTION_LOG_READ: "查看错误日志",
    Permissions.EXCEPTION_LOG_DELETE: "删除错误日志",
    Permissions.VISITOR_LOG_READ: "查看访客日志",
    Permissions.VISITOR_LOG_DELETE: "删除访客日志",
    Permissions.LOGIN_LOG_READ: "查看登录日志",
    Permissions.LOGIN_LOG_DELETE: "删除登录日志",
}


class Roles:
    """Built-in role codes.

    Role *defaults* — name, description, and which permissions a role
    holds out of the box — live in `ROLE_DEFINITIONS` below; this class
    only declares the codes so they can be referenced by string in
    routes, queries, and migrations.
    """

    ADMIN = "admin"
    NORMAL_USER = "normal_user"


# Default role seed data, consumed by `services.sync_rbac()`. Same model
# as `Permissions`: the constant IS the source of truth, sync inserts
# anything missing on every deploy.
#
# To add a new default role:
#   1. Add the code on `Roles` above.
#   2. Add an entry here with name/description and the permission codes
#      it should hold by default. Use `"*"` to mean "every permission
#      currently in the DB" (only `admin` should need this).
#   3. Run `uv run python -m scripts.sync_rbac` on every env.
#
# Sync is additive: it only INSERTs missing rows and missing bindings.
# It will NEVER remove permissions an operator added to a role through
# the CMS — that's a policy decision, not a deploy artifact.
#
# Never RENAME a role code that has already shipped (same rule as
# permission codes — `role_permission` and `user_role` rows reference
# the role by id which is bound to the code on first insert).
ROLE_DEFINITIONS: list[dict[str, object]] = [
    {
        "code": Roles.ADMIN,
        "name": "管理员",
        "description": "Full CMS access. Holds every permission code.",
        "permissions": "*",
    },
    {
        "code": Roles.NORMAL_USER,
        "name": "普通用户",
        "description": "Front-end / blog reader. Can read notifications by default.",
        "permissions": [Permissions.NOTIFICATION_READ],
    },
]
