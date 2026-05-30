"""HTTP routes for the media app."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, UploadFile, status

from src.apps.media.schemas import MediaUploadRead
from src.apps.media.services import MediaUploadService
from src.core.deps import CurrentUser, DBSession
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.post(
    "/upload",
    response_model=ApiResponse[MediaUploadRead],
    status_code=status.HTTP_201_CREATED,
    summary="Upload a single image and return its public URL",
)
async def upload_file(
    _: CurrentUser,
    db: DBSession,
    file: Annotated[UploadFile, File(...)],
) -> ApiResponse[MediaUploadRead]:
    service = MediaUploadService(db=db)
    return success(await service.upload_image(file))
