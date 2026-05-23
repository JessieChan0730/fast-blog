"""HTTP routes for the shared tag table."""

from __future__ import annotations

from fastapi import APIRouter

from src.apps.tag.schemas import TagRead
from src.apps.tag.services import list_tags
from src.core.deps import CurrentUser, DBSession
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("", response_model=ApiResponse[list[TagRead]])
async def list_tags_endpoint(
    db: DBSession,
    _: CurrentUser,
) -> ApiResponse[list[TagRead]]:
    tags = await list_tags(db)
    return success([TagRead.model_validate(t) for t in tags])
