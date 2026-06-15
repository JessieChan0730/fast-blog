"""HTTP routes for the public profile API."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from src.apps.operation_log import services as log_services
from src.apps.profile.schemas import ProfileRead, ProfileUpdate
from src.apps.profile.services import (
    create_profile,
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
    request: Request,
    db: DBSession,
    current_user: Annotated[User, Depends(require_permission(Permissions.SITE_PROFILE_UPDATE))],
) -> ApiResponse[ProfileRead]:
    profile = await get_public_profile(db)
    created = profile is None
    updated = (
        await create_profile(db, payload)
        if profile is None
        else await update_profile(db, profile, payload)
    )
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="profile",
        action="create" if created else "update",
        target_type="profile",
        target_id=updated.id,
        detail={"changes": payload.model_dump(exclude_unset=True)},
        ip=log_services.get_client_ip(request),
    )
    return success(to_profile_read(updated))
