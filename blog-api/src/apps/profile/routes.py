"""HTTP routes for the public profile API."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from src.apps.profile.schemas import ProfileRead
from src.apps.profile.services import get_public_profile, to_profile_read
from src.core.deps import DBSession
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("", response_model=ApiResponse[ProfileRead])
async def get_profile_endpoint(db: DBSession) -> ApiResponse[ProfileRead]:
    profile = await get_public_profile(db)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not configured")
    return success(to_profile_read(profile))
