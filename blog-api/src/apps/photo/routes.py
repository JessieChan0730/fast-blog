"""HTTP routes for public photo APIs."""

from __future__ import annotations

from fastapi import APIRouter, Query

from src.apps.photo.schemas import PaginatedPhotos
from src.apps.photo.services import list_photos, to_photo_read
from src.core.deps import DBSession
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("", response_model=ApiResponse[PaginatedPhotos])
async def list_photos_endpoint(
    db: DBSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, alias="pageSize", ge=1, le=100),
    category_id: int | None = Query(None, alias="categoryId"),
) -> ApiResponse[PaginatedPhotos]:
    items, total = await list_photos(
        db,
        page=page,
        page_size=page_size,
        category_id=category_id,
    )
    return success(
        PaginatedPhotos(
            list=[to_photo_read(photo) for photo in items],
            total=total,
            page=page,
            page_size=page_size,
            has_more=page * page_size < total,
        )
    )
