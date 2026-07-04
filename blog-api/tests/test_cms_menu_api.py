"""Tests for CMS backend menu routes."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from scripts import sync_router
from scripts.init import _init_cms_menus
from src.apps.cms_menu import services as cms_menu_services
from src.apps.cms_menu.models import CmsMenu
from src.apps.user import services as user_services
from src.apps.user.models import Permission, Role, User
from src.core.config import settings
from src.core.constants import Permissions
from src.core.security import create_access_token

API = settings.APP_PREFIX


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _data(response) -> object:
    body = response.json()
    assert body["code"] == 200
    assert body["msg"] == "请求成功"
    return body["data"]


async def _seed_menus(db: AsyncSession) -> None:
    db.add_all(
        [
            CmsMenu(
                id=1,
                name="Dashboard",
                path="/dashboard",
                title="Dashboard",
                icon="lucide:layout-dashboard",
                order=-1,
                access_codes=[],
            ),
            CmsMenu(
                id=2,
                parent_id=1,
                name="Analytics",
                path="/analytics",
                component="/dashboard/analytics/index.vue",
                title="Analytics",
                en_title="Analytics EN",
                icon="lucide:area-chart",
                affix_tab=True,
                access_codes=[],
            ),
            CmsMenu(
                id=10,
                name="Content",
                path="/content",
                title="Content",
                icon="lucide:file-text",
                order=100,
                access_codes=[
                    Permissions.ARTICLE_READ,
                    Permissions.CATEGORY_READ,
                    Permissions.COMMENT_READ,
                ],
            ),
            CmsMenu(
                id=11,
                parent_id=10,
                name="ContentArticles",
                path="/content/articles",
                component="/content/articles/index.vue",
                title="Articles",
                icon="lucide:file-text",
                order=0,
                access_codes=[Permissions.ARTICLE_READ],
            ),
            CmsMenu(
                id=12,
                parent_id=10,
                name="ContentCategories",
                path="/content/categories",
                component="/content/categories/index.vue",
                title="Categories",
                icon="lucide:folder-tree",
                order=1,
                access_codes=[Permissions.CATEGORY_READ],
            ),
            CmsMenu(
                id=13,
                parent_id=10,
                name="ContentComments",
                path="/content/comments",
                component="/content/comments/index.vue",
                title="Comments",
                icon="lucide:message-square",
                order=2,
                enabled=False,
                access_codes=[Permissions.COMMENT_READ],
            ),
            CmsMenu(
                id=50,
                name="System",
                path="/system",
                title="System",
                icon="lucide:shield-check",
                order=500,
                access_codes=[Permissions.USER_READ, Permissions.CMS_MENU_READ],
            ),
            CmsMenu(
                id=51,
                parent_id=50,
                name="SystemUsers",
                path="/system/users",
                component="/system/users/index.vue",
                title="Users",
                icon="lucide:users",
                access_codes=[Permissions.USER_READ],
            ),
            CmsMenu(
                id=52,
                parent_id=50,
                name="SystemCmsMenus",
                path="/system/cms-menus",
                component="/system/cms-menus/index.vue",
                title="CMS menus",
                icon="lucide:route",
                order=1,
                access_codes=[Permissions.CMS_MENU_READ],
            ),
        ]
    )
    await db.commit()


async def _make_user(
    db: AsyncSession,
    *,
    username: str,
    is_super: bool = False,
    permission_codes: list[str] | None = None,
) -> User:
    user = User(username=username, password_hash="hashed", is_super=is_super)
    if permission_codes:
        permissions: list[Permission] = []
        for code in permission_codes:
            existing = await user_services.get_permission_by_code(db, code)
            permissions.append(
                existing or Permission(code=code, name=code, group=code.split(":", 1)[0])
            )
        role = Role(code=f"{username}_role", name=f"{username} role", permissions=permissions)
        user.roles = [role]
    db.add(user)
    await db.commit()
    loaded = await user_services.get_user_by_id(db, user.id)
    assert loaded is not None
    return loaded


async def test_my_menus_requires_auth(client: AsyncClient) -> None:
    response = await client.get(f"{API}/cms-menus/my")
    assert response.status_code == 401


async def test_super_user_receives_all_enabled_menus(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(db_session, username="super", is_super=True)

    response = await client.get(f"{API}/cms-menus/my", headers=_auth(user))

    assert response.status_code == 200
    body = _data(response)
    names = [item["name"] for item in body]
    assert names == ["Dashboard", "Content", "System"]
    content = next(item for item in body if item["name"] == "Content")
    assert [child["name"] for child in content["children"]] == [
        "ContentArticles",
        "ContentCategories",
    ]
    assert all(child["name"] != "ContentComments" for child in content["children"])


async def test_normal_user_receives_matching_children_and_parents(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="category-editor",
        permission_codes=[Permissions.CATEGORY_READ],
    )

    response = await client.get(f"{API}/cms-menus/my", headers=_auth(user))

    assert response.status_code == 200
    body = _data(response)
    assert [item["name"] for item in body] == ["Dashboard", "Content"]

    content = next(item for item in body if item["name"] == "Content")
    assert [child["name"] for child in content["children"]] == ["ContentCategories"]
    assert content["meta"]["accessCodes"] == [
        Permissions.ARTICLE_READ,
        Permissions.CATEGORY_READ,
        Permissions.COMMENT_READ,
    ]
    assert content["children"][0]["component"] == "/content/categories/index.vue"


async def test_user_without_business_permissions_still_receives_open_dashboard(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(db_session, username="viewer")

    response = await client.get(f"{API}/cms-menus/my", headers=_auth(user))

    assert response.status_code == 200
    body = _data(response)
    assert [item["name"] for item in body] == ["Dashboard"]
    assert body[0]["children"][0]["name"] == "Analytics"
    assert body[0]["children"][0]["meta"]["affixTab"] is True
    assert body[0]["children"][0]["meta"]["enTitle"] == "Analytics EN"


async def test_user_without_cms_menu_permission_does_not_receive_route_management(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="user-admin",
        permission_codes=[Permissions.USER_READ],
    )

    response = await client.get(f"{API}/cms-menus/my", headers=_auth(user))

    assert response.status_code == 200
    body = _data(response)
    system = next(item for item in body if item["name"] == "System")
    assert [child["name"] for child in system["children"]] == ["SystemUsers"]


async def test_user_with_cms_menu_permission_receives_route_management(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="route-admin",
        permission_codes=[Permissions.CMS_MENU_READ],
    )

    response = await client.get(f"{API}/cms-menus/my", headers=_auth(user))

    assert response.status_code == 200
    body = _data(response)
    system = next(item for item in body if item["name"] == "System")
    assert [child["name"] for child in system["children"]] == ["SystemCmsMenus"]


async def test_list_cms_menus_requires_cms_menu_read(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="not-route-reader",
        permission_codes=[Permissions.USER_READ],
    )

    response = await client.get(f"{API}/cms-menus", headers=_auth(user))

    assert response.status_code == 403


async def test_list_cms_menus_returns_full_tree_for_reader(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="route-reader",
        permission_codes=[Permissions.CMS_MENU_READ],
    )

    response = await client.get(f"{API}/cms-menus", headers=_auth(user))

    assert response.status_code == 200
    body = _data(response)
    system = next(item for item in body if item["name"] == "System")
    assert [child["name"] for child in system["children"]] == [
        "SystemUsers",
        "SystemCmsMenus",
    ]


async def test_cms_menu_permission_options_use_cms_menu_read_permission(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await user_services.sync_rbac(db_session)
    user = await _make_user(
        db_session,
        username="route-options-reader",
        permission_codes=[Permissions.CMS_MENU_READ],
    )

    response = await client.get(
        f"{API}/cms-menus/permission-options",
        headers=_auth(user),
    )

    assert response.status_code == 200
    codes = {item["code"] for item in _data(response)}
    assert Permissions.CMS_MENU_READ in codes
    assert Permissions.PERMISSION_READ in codes


async def test_update_cms_menu_requires_update_permission(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="route-reader-only",
        permission_codes=[Permissions.CMS_MENU_READ],
    )

    response = await client.patch(
        f"{API}/cms-menus/52",
        headers=_auth(user),
        json={"title": "Routes"},
    )

    assert response.status_code == 403


async def test_create_cms_menu_requires_create_permission(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="route-reader-only",
        permission_codes=[Permissions.CMS_MENU_READ],
    )

    response = await client.post(
        f"{API}/cms-menus",
        headers=_auth(user),
        json={
            "name": "CustomReport",
            "path": "/custom-report",
            "title": "Custom Report",
        },
    )

    assert response.status_code == 403


async def test_create_cms_menu_creates_custom_route(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="route-creator",
        permission_codes=[Permissions.CMS_MENU_CREATE],
    )

    response = await client.post(
        f"{API}/cms-menus",
        headers=_auth(user),
        json={
            "access_codes": [Permissions.USER_READ, Permissions.USER_READ, ""],
            "component": "/custom/report.vue",
            "icon": "lucide:chart-no-axes-combined",
            "name": "CustomReport",
            "parent_id": 50,
            "path": "/custom-report",
            "title": "Custom Report",
        },
    )

    assert response.status_code == 201
    body = _data(response)
    assert body["name"] == "CustomReport"
    assert body["parent_id"] == 50
    assert body["access_codes"] == [Permissions.USER_READ]


async def test_create_cms_menu_rejects_duplicate_name(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="route-creator",
        permission_codes=[Permissions.CMS_MENU_CREATE],
    )

    response = await client.post(
        f"{API}/cms-menus",
        headers=_auth(user),
        json={
            "name": "SystemCmsMenus",
            "path": "/duplicate",
            "title": "Duplicate",
        },
    )

    assert response.status_code == 409


async def test_update_cms_menu_updates_allowed_fields(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="route-editor",
        permission_codes=[Permissions.CMS_MENU_UPDATE],
    )

    response = await client.patch(
        f"{API}/cms-menus/52",
        headers=_auth(user),
        json={
            "access_codes": [Permissions.CMS_MENU_READ, Permissions.CMS_MENU_READ, ""],
            "enabled": False,
            "icon": "lucide:map",
            "order": 9,
            "title": "Route Admin",
        },
    )

    assert response.status_code == 200
    body = _data(response)
    assert body["title"] == "Route Admin"
    assert body["path"] == "/system/cms-menus"
    assert body["enabled"] is False
    assert body["icon"] == "lucide:map"
    assert body["order"] == 9
    assert body["access_codes"] == [Permissions.CMS_MENU_READ]


async def test_update_cms_menu_updates_en_title(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="en-title-editor",
        permission_codes=[Permissions.CMS_MENU_UPDATE, Permissions.CMS_MENU_READ],
    )

    response = await client.patch(
        f"{API}/cms-menus/52",
        headers=_auth(user),
        json={"en_title": "Route Management"},
    )

    assert response.status_code == 200
    assert _data(response)["en_title"] == "Route Management"

    listing = await client.get(f"{API}/cms-menus", headers=_auth(user))
    system = next(item for item in _data(listing) if item["name"] == "System")
    cms_menus = next(child for child in system["children"] if child["name"] == "SystemCmsMenus")
    assert cms_menus["en_title"] == "Route Management"


async def test_delete_cms_menu_deletes_custom_route(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    custom = CmsMenu(
        name="CustomReport",
        path="/custom-report",
        component="/custom/report.vue",
        title="Custom Report",
        access_codes=[],
    )
    db_session.add(custom)
    await db_session.commit()
    user = await _make_user(
        db_session,
        username="route-deleter",
        permission_codes=[Permissions.CMS_MENU_DELETE],
    )

    response = await client.delete(f"{API}/cms-menus/{custom.id}", headers=_auth(user))

    assert response.status_code == 204
    assert await cms_menu_services.get_menu_by_id(db_session, custom.id) is None


async def test_delete_cms_menu_rejects_default_route(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed_menus(db_session)
    user = await _make_user(
        db_session,
        username="route-deleter",
        permission_codes=[Permissions.CMS_MENU_DELETE],
    )

    response = await client.delete(f"{API}/cms-menus/52", headers=_auth(user))

    assert response.status_code == 409
    assert "managed by sync_router" in response.json()["err"]


async def test_sync_default_menus_inserts_current_cms_routes_idempotently(
    db_session: AsyncSession,
) -> None:
    result = await cms_menu_services.sync_default_menus(db_session)

    assert result["added_menus"] == [item["name"] for item in cms_menu_services.DEFAULT_CMS_MENUS]
    assert result["removed_menus"] == []
    assert result["updated_menus"] == []

    routes = await cms_menu_services.list_enabled_menus(db_session)
    by_name = {route.name: route for route in routes}
    assert "Workspace" not in by_name
    assert "ContentCategories" in by_name
    assert "SystemCmsMenus" in by_name
    assert by_name["ContentCategories"].component == "/content/categories/index.vue"
    assert by_name["ContentCategories"].access_codes == [Permissions.CATEGORY_READ]
    assert by_name["ContentCategories"].parent_id == by_name["Content"].id
    assert by_name["System"].access_codes == [
        Permissions.USER_READ,
        Permissions.ROLE_READ,
        Permissions.PERMISSION_READ,
        Permissions.CMS_MENU_READ,
        Permissions.NOTIFICATION_READ,
        Permissions.REDIS_CACHE_READ,
        Permissions.SCHEDULED_TASK_READ,
    ]
    assert by_name["SystemCmsMenus"].component == "/system/cms-menus/index.vue"
    assert by_name["SystemCmsMenus"].access_codes == [Permissions.CMS_MENU_READ]
    assert by_name["SystemCmsMenus"].en_title == "Route Management"
    assert by_name["SystemRedisCache"].component == "/system/redis-cache/index.vue"
    assert by_name["SystemRedisCache"].access_codes == [Permissions.REDIS_CACHE_READ]
    assert by_name["SystemRedisCache"].parent_id == by_name["System"].id
    assert by_name["SystemScheduledTasks"].component == "/system/scheduled-tasks/index.vue"
    assert by_name["SystemScheduledTasks"].access_codes == [Permissions.SCHEDULED_TASK_READ]
    assert by_name["SystemScheduledTasks"].parent_id == by_name["System"].id
    assert by_name["Logs"].access_codes == [
        Permissions.OPERATION_LOG_READ,
        Permissions.EXCEPTION_LOG_READ,
        Permissions.VISITOR_LOG_READ,
        Permissions.LOGIN_LOG_READ,
    ]
    assert by_name["LogOperations"].component == "/logs/operations/index.vue"
    assert by_name["LogOperations"].parent_id == by_name["Logs"].id

    second_result = await cms_menu_services.sync_default_menus(db_session)
    assert second_result == {
        "added_menus": [],
        "removed_menus": [],
        "updated_menus": [],
    }


async def test_sync_default_menus_removes_legacy_workspace_route(
    db_session: AsyncSession,
) -> None:
    dashboard = CmsMenu(
        name="Dashboard",
        path="/dashboard",
        title="Dashboard",
        icon="lucide:layout-dashboard",
        order=-1,
        access_codes=[],
    )
    db_session.add(dashboard)
    await db_session.flush()
    db_session.add(
        CmsMenu(
            parent_id=dashboard.id,
            name="Workspace",
            path="/workspace",
            component="/dashboard/workspace/index.vue",
            title="Workspace",
            icon="carbon:workspace",
            order=1,
            access_codes=[],
        )
    )
    await db_session.commit()

    result = await cms_menu_services.sync_default_menus(db_session)

    routes = await cms_menu_services.list_enabled_menus(db_session)
    assert result["removed_menus"] == ["Workspace"]
    assert "Workspace" not in {route.name for route in routes}


async def test_sync_default_menus_updates_existing_default_route_fields(
    db_session: AsyncSession,
) -> None:
    db_session.add(
        CmsMenu(
            name="Dashboard",
            path="/old-dashboard",
            title="Old Dashboard",
            en_title="Old Dashboard EN",
            icon="old:dashboard",
            order=999,
            enabled=False,
            affix_tab=True,
            keep_alive=True,
            hide_in_menu=True,
            access_codes=[Permissions.USER_READ],
        )
    )
    await db_session.commit()

    result = await cms_menu_services.sync_default_menus(db_session)

    routes = await cms_menu_services.list_enabled_menus(db_session)
    by_name = {route.name: route for route in routes}
    dashboard = by_name["Dashboard"]
    assert "Dashboard" in result["updated_menus"]
    assert dashboard.path == "/dashboard"
    assert dashboard.title == cms_menu_services.DEFAULT_CMS_MENUS[0]["title"]
    assert dashboard.en_title == "Dashboard"
    assert dashboard.icon == "lucide:layout-dashboard"
    assert dashboard.order == -1
    assert dashboard.enabled is True
    assert dashboard.affix_tab is False
    assert dashboard.keep_alive is False
    assert dashboard.hide_in_menu is False
    assert dashboard.access_codes == []


async def test_sync_default_menus_preserves_custom_non_default_routes(
    db_session: AsyncSession,
) -> None:
    db_session.add(
        CmsMenu(
            name="CustomReport",
            path="/custom-report",
            component="/custom/report.vue",
            title="Custom Report",
            icon="lucide:chart-no-axes-combined",
            order=900,
            access_codes=[],
        )
    )
    await db_session.commit()

    await cms_menu_services.sync_default_menus(db_session)

    routes = await cms_menu_services.list_enabled_menus(db_session)
    by_name = {route.name: route for route in routes}
    assert by_name["CustomReport"].path == "/custom-report"
    assert by_name["CustomReport"].component == "/custom/report.vue"
    assert by_name["CustomReport"].title == "Custom Report"


async def test_sync_router_script_runs_cms_menu_sync(
    db_session: AsyncSession,
    monkeypatch,
) -> None:
    class SessionOverride:
        async def __aenter__(self):
            return db_session

        async def __aexit__(self, exc_type, exc, tb):
            return None

    monkeypatch.setattr(sync_router, "AsyncSessionLocal", SessionOverride)

    result = await sync_router._run()

    routes = await cms_menu_services.list_enabled_menus(db_session)
    assert result == 0
    assert "Dashboard" in {route.name for route in routes}


async def test_init_script_step_seeds_default_cms_routes(
    db_session: AsyncSession,
) -> None:
    await _init_cms_menus(db_session)

    routes = await cms_menu_services.list_enabled_menus(db_session)
    route_names = {route.name for route in routes}
    assert "Dashboard" in route_names
    assert "Workspace" not in route_names
    assert "ContentCategories" in route_names
    assert "SystemCmsMenus" in route_names
    assert "SystemNotifications" in route_names
    assert "SystemRedisCache" in route_names
    assert "SystemScheduledTasks" in route_names
    assert "LogOperations" in route_names
