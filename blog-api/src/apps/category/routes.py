"""HTTP routes for public category APIs."""

from __future__ import annotations

from fastapi import APIRouter, Query

from src.apps.category.schemas import CategoryRead
from src.apps.category.services import list_categories
from src.core.deps import DBSession
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("", response_model=ApiResponse[list[CategoryRead]])
async def list_categories_endpoint(
    db: DBSession,
    category_type: str | None = Query(None, alias="type"),
) -> ApiResponse[list[CategoryRead]]:
    items = await list_categories(db, category_type=category_type)
    return success(items)
