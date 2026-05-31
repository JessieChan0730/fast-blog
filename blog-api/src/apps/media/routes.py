"""HTTP routes for the media app."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Request, UploadFile, status

from src.apps.media.schemas import MediaUploadRead
from src.apps.media.services import MediaUploadService
from src.apps.operation_log import services as log_services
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
    current_user: CurrentUser,
    request: Request,
    db: DBSession,
    file: Annotated[UploadFile, File(...)],
) -> ApiResponse[MediaUploadRead]:
    service = MediaUploadService(db=db)
    item = await service.upload_image(file)
    await log_services.audit_operation(
        db,
        user_id=current_user.id,
        module="media",
        action="create",
        target_type="media",
        target_id=item.filename,
        detail={
            "filename": item.filename,
            "size_bytes": item.size_bytes,
            "mime_type": item.mime_type,
        },
        ip=log_services.get_client_ip(request),
    )
    return success(item)
