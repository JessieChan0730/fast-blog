"""Central API router. Each app's routers are included here so
`src/main.py` only knows about one router and version prefixing happens
in exactly one place.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.apps.analysis.routes import router as analysis_router
from src.apps.blog.routes import router as blog_router
from src.apps.category.routes import router as category_router
from src.apps.cms_menu.routes import router as cms_menu_router
from src.apps.comment.routes import admin_router as comment_admin_router
from src.apps.comment.routes import router as comment_router
from src.apps.friend_link.routes import router as friend_link_router
from src.apps.media.routes import router as media_router
from src.apps.notification.routes import notification_router
from src.apps.operation_log.routes import router as log_router
from src.apps.operation_log.routes import visitor_router
from src.apps.photo.routes import router as photo_router
from src.apps.profile.routes import router as profile_router
from src.apps.redis_cache.routes import router as redis_cache_router
from src.apps.scheduled_task.routes import router as scheduled_task_router
from src.apps.site_config.routes import router as site_config_router
from src.apps.tag.routes import router as tag_router
from src.apps.user.routes import (
    auth_router,
    permission_router,
    role_router,
    user_router,
)

api_router = APIRouter()

# Auth & RBAC ----------------------------------------------------------------
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(user_router, prefix="/users", tags=["users"])
api_router.include_router(role_router, prefix="/roles", tags=["roles"])
api_router.include_router(permission_router, prefix="/permissions", tags=["permissions"])
api_router.include_router(cms_menu_router, prefix="/cms-menus", tags=["cms-menus"])
api_router.include_router(analysis_router, prefix="/analysis", tags=["analysis"])
api_router.include_router(blog_router, prefix="/blogs", tags=["blogs"])
api_router.include_router(category_router, prefix="/categories", tags=["categories"])
api_router.include_router(tag_router, prefix="/tags", tags=["tags"])
api_router.include_router(photo_router, prefix="/photos", tags=["photos"])
api_router.include_router(profile_router, prefix="/profile", tags=["profile"])
api_router.include_router(site_config_router, prefix="/site-config", tags=["site-config"])
api_router.include_router(friend_link_router, prefix="/friend-links", tags=["friend-links"])
api_router.include_router(media_router, prefix="/media", tags=["media"])
api_router.include_router(notification_router, prefix="/notifications", tags=["notifications"])
api_router.include_router(log_router, prefix="/logs", tags=["logs"])
api_router.include_router(visitor_router, prefix="/visitor-logs", tags=["visitor-logs"])
api_router.include_router(redis_cache_router, prefix="/redis-cache", tags=["redis-cache"])
api_router.include_router(
    scheduled_task_router,
    prefix="/scheduled-tasks",
    tags=["scheduled-tasks"],
)
# Comment routes are nested under /blogs/{blog_id}/comments — declared on
# each handler, so the router is mounted at the api root without a prefix.
api_router.include_router(comment_router, tags=["comments"])
api_router.include_router(comment_admin_router, prefix="/comments", tags=["comments-admin"])
