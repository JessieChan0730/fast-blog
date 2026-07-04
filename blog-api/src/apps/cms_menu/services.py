"""Business logic for CMS backend menus."""

from __future__ import annotations

from typing import NotRequired, TypedDict

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.cms_menu.models import CmsMenu
from src.apps.cms_menu.schemas import (
    CmsMenuCreate,
    CmsMenuRead,
    CmsMenuUpdate,
    CmsRouteMeta,
    CmsRouteRead,
)
from src.apps.user.models import User
from src.core.constants import Permissions


class DefaultCmsMenu(TypedDict):
    name: str
    path: str
    title: str
    access_codes: list[str]
    affix_tab: NotRequired[bool]
    component: NotRequired[str | None]
    enabled: NotRequired[bool]
    en_title: NotRequired[str]
    hide_in_menu: NotRequired[bool]
    icon: NotRequired[str | None]
    keep_alive: NotRequired[bool]
    order: NotRequired[int]
    parent: NotRequired[str | None]


# 默认的 cms 路由
class SyncDefaultMenusResult(TypedDict):
    added_menus: list[str]
    removed_menus: list[str]
    updated_menus: list[str]


REMOVED_DEFAULT_CMS_MENU_NAMES = ("Workspace",)


# Default CMS routes managed by code and synchronized by scripts.sync_router.
DEFAULT_CMS_MENUS: list[DefaultCmsMenu] = [
    {
        "name": "Dashboard",
        "path": "/dashboard",
        "title": "仪表盘",
        "en_title": "Dashboard",
        "icon": "lucide:layout-dashboard",
        "order": -1,
        "access_codes": [],
    },
    {
        "parent": "Dashboard",
        "name": "Analytics",
        "path": "/analytics",
        "component": "/dashboard/analytics/index.vue",
        "title": "分析页",
        "en_title": "Analytics",
        "icon": "lucide:area-chart",
        "order": 0,
        "affix_tab": True,
        "access_codes": [],
    },
    # Workspace is intentionally commented out for now. The blog CMS uses
    # Analytics as the default home page; re-enable this menu when daily
    # operations such as comment review, friend-link review, draft
    # collaboration, or task queues need a separate workbench.
    # {
    #     "parent": "Dashboard",
    #     "name": "Workspace",
    #     "path": "/workspace",
    #     "component": "/dashboard/workspace/index.vue",
    #     "title": "工作台",
    #     "icon": "carbon:workspace",
    #     "order": 1,
    #     "access_codes": [],
    # },
    {
        "name": "Content",
        "path": "/content",
        "title": "内容管理",
        "en_title": "Content",
        "icon": "lucide:file-text",
        "order": 100,
        "access_codes": [
            Permissions.ARTICLE_READ,
            Permissions.CATEGORY_READ,
            Permissions.COMMENT_READ,
            Permissions.TAG_READ,
        ],
    },
    {
        "parent": "Content",
        "name": "ContentArticles",
        "path": "/content/articles",
        "component": "/content/articles/index.vue",
        "title": "文章管理",
        "en_title": "Articles",
        "icon": "lucide:file-text",
        "order": 0,
        "access_codes": [Permissions.ARTICLE_READ],
    },
    {
        "parent": "Content",
        "name": "ContentArticleEdit",
        "path": "/content/articles/edit/:id?",
        "component": "/content/articles/edit.vue",
        "title": "编辑文章",
        "en_title": "Edit Article",
        "icon": "lucide:file-text",
        "order": 0,
        "hide_in_menu": True,
        "access_codes": [Permissions.ARTICLE_READ],
    },
    {
        "parent": "Content",
        "name": "ContentCategories",
        "path": "/content/categories",
        "component": "/content/categories/index.vue",
        "title": "分类管理",
        "en_title": "Categories",
        "icon": "lucide:folder-tree",
        "order": 1,
        "access_codes": [Permissions.CATEGORY_READ],
    },
    {
        "parent": "Content",
        "name": "ContentComments",
        "path": "/content/comments",
        "component": "/content/comments/index.vue",
        "title": "评论管理",
        "en_title": "Comments",
        "icon": "lucide:message-square",
        "order": 2,
        "access_codes": [Permissions.COMMENT_READ],
    },
    {
        "parent": "Content",
        "name": "ContentTags",
        "path": "/content/tags",
        "component": "/content/tags/index.vue",
        "title": "标签管理",
        "en_title": "Tags",
        "icon": "lucide:tags",
        "order": 3,
        "access_codes": [Permissions.TAG_READ],
    },
    {
        "name": "Photos",
        "path": "/photos",
        "component": "/photos/index.vue",
        "title": "相册管理",
        "en_title": "Photos",
        "icon": "lucide:images",
        "order": 200,
        "access_codes": [Permissions.PHOTO_READ],
    },
    {
        "name": "FriendLinks",
        "path": "/friend-links",
        "component": "/friend-links/index.vue",
        "title": "友链管理",
        "en_title": "Friend Links",
        "icon": "lucide:link-2",
        "order": 300,
        "access_codes": [Permissions.FRIEND_LINK_READ],
    },
    {
        "name": "Site",
        "path": "/site",
        "title": "站点管理",
        "en_title": "Site",
        "icon": "lucide:settings",
        "order": 400,
        "access_codes": [Permissions.SITE_PROFILE_READ, Permissions.SITE_CONFIG_READ],
    },
    {
        "parent": "Site",
        "name": "SiteProfile",
        "path": "/site/profile",
        "component": "/site/profile/index.vue",
        "title": "站点资料",
        "en_title": "Site Profile",
        "icon": "lucide:id-card",
        "order": 0,
        "access_codes": [Permissions.SITE_PROFILE_READ],
    },
    {
        "parent": "Site",
        "name": "SiteConfig",
        "path": "/site/config",
        "component": "/site/config/index.vue",
        "title": "站点配置",
        "en_title": "Site Config",
        "icon": "lucide:cog",
        "order": 1,
        "access_codes": [Permissions.SITE_CONFIG_READ],
    },
    {
        "name": "System",
        "path": "/system",
        "title": "系统管理",
        "en_title": "System",
        "icon": "lucide:shield-check",
        "order": 500,
        "access_codes": [
            Permissions.USER_READ,
            Permissions.ROLE_READ,
            Permissions.PERMISSION_READ,
            Permissions.CMS_MENU_READ,
            Permissions.NOTIFICATION_READ,
            Permissions.REDIS_CACHE_READ,
            Permissions.SCHEDULED_TASK_READ,
        ],
    },
    {
        "parent": "System",
        "name": "SystemUsers",
        "path": "/system/users",
        "component": "/system/users/index.vue",
        "title": "用户管理",
        "en_title": "Users",
        "icon": "lucide:users",
        "order": 0,
        "access_codes": [Permissions.USER_READ],
    },
    {
        "parent": "System",
        "name": "SystemRoles",
        "path": "/system/roles",
        "component": "/system/roles/index.vue",
        "title": "角色管理",
        "en_title": "Roles",
        "icon": "lucide:user-cog",
        "order": 1,
        "access_codes": [Permissions.ROLE_READ],
    },
    {
        "parent": "System",
        "name": "SystemPermissions",
        "path": "/system/permissions",
        "component": "/system/permissions/index.vue",
        "title": "权限管理",
        "en_title": "Permissions",
        "icon": "lucide:key-round",
        "order": 2,
        "access_codes": [Permissions.PERMISSION_READ],
    },
    {
        "parent": "System",
        "name": "SystemCmsMenus",
        "path": "/system/cms-menus",
        "component": "/system/cms-menus/index.vue",
        "title": "路由管理",
        "en_title": "Route Management",
        "icon": "lucide:route",
        "order": 3,
        "access_codes": [Permissions.CMS_MENU_READ],
    },
    {
        "parent": "System",
        "name": "SystemNotifications",
        "path": "/system/notifications",
        "component": "/system/notifications/index.vue",
        "title": "通知管理",
        "en_title": "Notifications",
        "icon": "lucide:bell",
        "order": 4,
        "access_codes": [Permissions.NOTIFICATION_READ],
    },
    {
        "parent": "System",
        "name": "SystemRedisCache",
        "path": "/system/redis-cache",
        "component": "/system/redis-cache/index.vue",
        "title": "Redis缓存",
        "en_title": "Redis Cache",
        "icon": "lucide:database",
        "order": 5,
        "access_codes": [Permissions.REDIS_CACHE_READ],
    },
    {
        "parent": "System",
        "name": "SystemScheduledTasks",
        "path": "/system/scheduled-tasks",
        "component": "/system/scheduled-tasks/index.vue",
        "title": "定时任务",
        "en_title": "Scheduled Tasks",
        "icon": "lucide:timer",
        "order": 6,
        "access_codes": [Permissions.SCHEDULED_TASK_READ],
    },
    {
        "name": "Logs",
        "path": "/logs",
        "title": "日志管理",
        "en_title": "Logs",
        "icon": "lucide:clipboard-list",
        "order": 600,
        "access_codes": [
            Permissions.OPERATION_LOG_READ,
            Permissions.EXCEPTION_LOG_READ,
            Permissions.VISITOR_LOG_READ,
            Permissions.LOGIN_LOG_READ,
        ],
    },
    {
        "parent": "Logs",
        "name": "LogOperations",
        "path": "/logs/operations",
        "component": "/logs/operations/index.vue",
        "title": "操作日志",
        "en_title": "Operation Logs",
        "icon": "lucide:list-checks",
        "order": 0,
        "access_codes": [Permissions.OPERATION_LOG_READ],
    },
    {
        "parent": "Logs",
        "name": "LogExceptions",
        "path": "/logs/exceptions",
        "component": "/logs/exceptions/index.vue",
        "title": "错误日志",
        "en_title": "Error Logs",
        "icon": "lucide:bug",
        "order": 1,
        "access_codes": [Permissions.EXCEPTION_LOG_READ],
    },
    {
        "parent": "Logs",
        "name": "LogVisitors",
        "path": "/logs/visitors",
        "component": "/logs/visitors/index.vue",
        "title": "访客日志",
        "en_title": "Visitor Logs",
        "icon": "lucide:monitor-dot",
        "order": 2,
        "access_codes": [Permissions.VISITOR_LOG_READ],
    },
    {
        "parent": "Logs",
        "name": "LogLogins",
        "path": "/logs/logins",
        "component": "/logs/logins/index.vue",
        "title": "登录日志",
        "en_title": "Login Logs",
        "icon": "lucide:log-in",
        "order": 3,
        "access_codes": [Permissions.LOGIN_LOG_READ],
    },
]

DEFAULT_CMS_MENU_NAMES = frozenset(item["name"] for item in DEFAULT_CMS_MENUS)


class CmsMenuError(Exception):
    """Base class for CMS menu write errors."""


class CmsMenuConflictError(CmsMenuError):
    pass


class CmsMenuNotFoundError(CmsMenuError):
    pass


class CmsMenuProtectedError(CmsMenuError):
    pass


class CmsMenuValidationError(CmsMenuError):
    pass


async def list_enabled_menus(db: AsyncSession) -> list[CmsMenu]:
    stmt = select(CmsMenu).where(CmsMenu.enabled.is_(True))
    return list((await db.execute(stmt)).scalars().all())


async def get_menu_by_id(db: AsyncSession, menu_id: int) -> CmsMenu | None:
    return await db.get(CmsMenu, menu_id)


async def get_menu_by_name(db: AsyncSession, name: str) -> CmsMenu | None:
    stmt = select(CmsMenu).where(CmsMenu.name == name)
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_menus(db: AsyncSession) -> list[CmsMenu]:
    return list((await db.execute(select(CmsMenu))).scalars().all())


def _default_menu_values(
    definition: DefaultCmsMenu,
    parent: CmsMenu | None,
) -> dict[str, object]:
    return {
        "access_codes": list(definition["access_codes"]),
        "affix_tab": definition.get("affix_tab", False),
        "component": definition.get("component"),
        "enabled": definition.get("enabled", True),
        "en_title": definition.get("en_title"),
        "hide_in_menu": definition.get("hide_in_menu", False),
        "icon": definition.get("icon"),
        "keep_alive": definition.get("keep_alive", False),
        "order": definition.get("order", 0),
        "parent_id": parent.id if parent else None,
        "path": definition["path"],
        "title": definition["title"],
    }


async def sync_default_menus(db: AsyncSession) -> SyncDefaultMenusResult:
    existing = list((await db.execute(select(CmsMenu))).scalars().all())
    by_name = {menu.name: menu for menu in existing}
    added_menus: list[str] = []
    updated_menus: list[str] = []

    removed_menus = [name for name in REMOVED_DEFAULT_CMS_MENU_NAMES if name in by_name]
    if removed_menus:
        await db.execute(delete(CmsMenu).where(CmsMenu.name.in_(removed_menus)))
        for name in removed_menus:
            by_name.pop(name, None)

    for definition in DEFAULT_CMS_MENUS:
        name = definition["name"]
        parent_name = definition.get("parent")
        parent = by_name.get(parent_name) if parent_name else None
        values = _default_menu_values(definition, parent)

        if name in by_name:
            menu = by_name[name]
            changed = False
            for field, value in values.items():
                if getattr(menu, field) == value:
                    continue
                setattr(menu, field, value)
                changed = True
            if changed:
                updated_menus.append(name)
            continue

        menu = CmsMenu(name=name, **values)
        db.add(menu)
        await db.flush()
        by_name[name] = menu
        added_menus.append(name)

    if added_menus or updated_menus or removed_menus:
        await db.commit()

    return {
        "added_menus": added_menus,
        "removed_menus": removed_menus,
        "updated_menus": updated_menus,
    }


def _sort_key(menu: CmsMenu) -> tuple[int, int]:
    return (menu.order, menu.id)


def _user_access_codes(user: User) -> set[str]:
    return {permission.code for role in user.roles for permission in role.permissions}


def _menu_matches(menu: CmsMenu, codes: set[str]) -> bool:
    required = menu.normalized_access_codes()
    return not required or any(code in codes for code in required)


def _to_route(menu: CmsMenu, children: list[CmsRouteRead]) -> CmsRouteRead:
    access_codes = menu.normalized_access_codes()
    meta = CmsRouteMeta(
        title=menu.title,
        enTitle=menu.en_title,
        accessCodes=access_codes or None,
        affixTab=menu.affix_tab or None,
        hideInMenu=menu.hide_in_menu or None,
        icon=menu.icon,
        keepAlive=menu.keep_alive or None,
        order=menu.order if menu.parent_id is None else None,
    )
    return CmsRouteRead(
        name=menu.name,
        path=menu.path,
        component=menu.component,
        meta=meta,
        children=children,
    )


def _to_menu_read(menu: CmsMenu, children: list[CmsMenuRead]) -> CmsMenuRead:
    return CmsMenuRead(
        id=menu.id,
        parent_id=menu.parent_id,
        name=menu.name,
        path=menu.path,
        component=menu.component,
        title=menu.title,
        en_title=menu.en_title,
        icon=menu.icon,
        order=menu.order,
        enabled=menu.enabled,
        affix_tab=menu.affix_tab,
        keep_alive=menu.keep_alive,
        hide_in_menu=menu.hide_in_menu,
        access_codes=menu.normalized_access_codes(),
        created_at=menu.created_at,
        updated_at=menu.updated_at,
        children=children,
    )


def build_accessible_route_tree(menus: list[CmsMenu], user: User) -> list[CmsRouteRead]:
    by_parent: dict[int | None, list[CmsMenu]] = {}
    for menu in menus:
        by_parent.setdefault(menu.parent_id, []).append(menu)

    for siblings in by_parent.values():
        siblings.sort(key=_sort_key)

    access_codes = _user_access_codes(user)

    def visit(menu: CmsMenu) -> CmsRouteRead | None:
        children = [
            child_route
            for child in by_parent.get(menu.id, [])
            if (child_route := visit(child)) is not None
        ]
        if user.is_super or children or (menu.component and _menu_matches(menu, access_codes)):
            return _to_route(menu, children)
        return None

    return [route for menu in by_parent.get(None, []) if (route := visit(menu)) is not None]


async def list_my_routes(db: AsyncSession, user: User) -> list[CmsRouteRead]:
    menus = await list_enabled_menus(db)
    return build_accessible_route_tree(menus, user)


def build_menu_tree(menus: list[CmsMenu]) -> list[CmsMenuRead]:
    by_parent: dict[int | None, list[CmsMenu]] = {}
    for menu in menus:
        by_parent.setdefault(menu.parent_id, []).append(menu)

    for siblings in by_parent.values():
        siblings.sort(key=_sort_key)

    def visit(menu: CmsMenu) -> CmsMenuRead:
        children = [visit(child) for child in by_parent.get(menu.id, [])]
        return _to_menu_read(menu, children)

    return [visit(menu) for menu in by_parent.get(None, [])]


async def list_menu_tree(db: AsyncSession) -> list[CmsMenuRead]:
    menus = await list_menus(db)
    return build_menu_tree(menus)


def _normalize_access_codes(codes: list[str] | None) -> list[str]:
    return list(dict.fromkeys(code for code in (codes or []) if code))


async def _validate_name_unique(
    db: AsyncSession,
    name: str,
    *,
    exclude_id: int | None = None,
) -> None:
    stmt = select(CmsMenu.id).where(CmsMenu.name == name)
    if exclude_id is not None:
        stmt = stmt.where(CmsMenu.id != exclude_id)
    if (await db.execute(stmt)).scalar_one_or_none() is not None:
        raise CmsMenuConflictError(f"CMS menu name already exists: {name}")


async def _validate_parent(
    db: AsyncSession,
    parent_id: int | None,
    *,
    current_id: int | None = None,
) -> CmsMenu | None:
    if parent_id is None:
        return None
    if current_id is not None and parent_id == current_id:
        raise CmsMenuValidationError("CMS menu cannot be its own parent")
    parent = await get_menu_by_id(db, parent_id)
    if parent is None:
        raise CmsMenuNotFoundError(f"Parent CMS menu not found: {parent_id}")
    if current_id is not None:
        cursor = parent
        while cursor is not None:
            if cursor.parent_id == current_id:
                raise CmsMenuValidationError("CMS menu cannot be moved under its descendant")
            cursor = await get_menu_by_id(db, cursor.parent_id) if cursor.parent_id else None
    return parent


def _clean_optional_str(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


async def create_menu(db: AsyncSession, payload: CmsMenuCreate) -> CmsMenuRead:
    name = payload.name.strip()
    path = payload.path.strip()
    title = payload.title.strip()
    if not name:
        raise CmsMenuValidationError("CMS menu name must not be empty")
    if not path:
        raise CmsMenuValidationError("CMS menu path must not be empty")
    if not title:
        raise CmsMenuValidationError("CMS menu title must not be empty")

    await _validate_name_unique(db, name)
    await _validate_parent(db, payload.parent_id)

    menu = CmsMenu(
        parent_id=payload.parent_id,
        name=name,
        path=path,
        component=_clean_optional_str(payload.component),
        title=title,
        en_title=_clean_optional_str(payload.en_title),
        icon=_clean_optional_str(payload.icon),
        order=payload.order or 0,
        enabled=payload.enabled,
        affix_tab=payload.affix_tab,
        keep_alive=payload.keep_alive,
        hide_in_menu=payload.hide_in_menu,
        access_codes=_normalize_access_codes(payload.access_codes),
    )
    db.add(menu)
    await db.commit()
    await db.refresh(menu)
    return _to_menu_read(menu, [])


async def update_menu(db: AsyncSession, menu: CmsMenu, payload: CmsMenuUpdate) -> CmsMenuRead:
    values = payload.model_dump(exclude_unset=True)
    if "name" in values and values["name"] is not None:
        values["name"] = values["name"].strip()
        if not values["name"]:
            raise CmsMenuValidationError("CMS menu name must not be empty")
        await _validate_name_unique(db, values["name"], exclude_id=menu.id)
    if "path" in values and values["path"] is not None:
        values["path"] = values["path"].strip()
        if not values["path"]:
            raise CmsMenuValidationError("CMS menu path must not be empty")
    if "title" in values and values["title"] is not None:
        values["title"] = values["title"].strip()
        if not values["title"]:
            raise CmsMenuValidationError("CMS menu title must not be empty")
    if "parent_id" in values:
        await _validate_parent(db, values["parent_id"], current_id=menu.id)
    if "access_codes" in values:
        values["access_codes"] = _normalize_access_codes(values["access_codes"])
    for field in ("component", "en_title", "icon"):
        if field in values:
            values[field] = _clean_optional_str(values[field])

    for field, value in values.items():
        setattr(menu, field, value)

    await db.commit()
    await db.refresh(menu)
    return _to_menu_read(menu, [])


async def delete_menu(db: AsyncSession, menu: CmsMenu) -> None:
    if menu.name in DEFAULT_CMS_MENU_NAMES:
        raise CmsMenuProtectedError("Default CMS menus are managed by sync_router")
    await db.delete(menu)
    await db.commit()
