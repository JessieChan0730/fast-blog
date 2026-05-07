"""Central API router. Each app's routers are included here so
`src/main.py` only knows about one router and version prefixing happens
in exactly one place.
"""

from __future__ import annotations

from fastapi import APIRouter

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
api_router.include_router(
    permission_router, prefix="/permissions", tags=["permissions"]
)

# Wire other app routers here as they're implemented, e.g.:
#
#   from src.apps.blog.routes import router as blog_router
#   api_router.include_router(blog_router, prefix="/blogs", tags=["blogs"])
