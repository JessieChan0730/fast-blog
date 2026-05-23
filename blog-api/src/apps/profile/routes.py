"""HTTP routes for the public profile API."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from src.apps.profile.schemas import ProfileRead, ProfileUpdate
from src.apps.profile.services import (
    get_public_profile,
    to_profile_read,
    update_profile,
)
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("", response_model=ApiResponse[ProfileRead])
async def get_profile_endpoint(db: DBSession) -> ApiResponse[ProfileRead]:
    profile = await get_public_profile(db)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not configured")
    return success(to_profile_read(profile))


@router.patch("", response_model=ApiResponse[ProfileRead])
async def update_profile_endpoint(
    payload: ProfileUpdate,
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.SITE_PROFILE_UPDATE))],
) -> ApiResponse[ProfileRead]:
    profile = await get_public_profile(db)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not configured")
    updated = await update_profile(db, profile, payload)
    return success(to_profile_read(updated))
