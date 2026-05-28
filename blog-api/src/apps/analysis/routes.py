"""HTTP routes for CMS analysis dashboard APIs."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.apps.analysis.schemas import AnalysisOverviewRead
from src.apps.analysis.services import get_analysis_overview
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import DBSession, require_permission
from src.core.schemas import ApiResponse, success

router = APIRouter()


@router.get("/overview", response_model=ApiResponse[AnalysisOverviewRead])
async def get_analysis_overview_endpoint(
    db: DBSession,
    _: Annotated[User, Depends(require_permission(Permissions.ARTICLE_READ))],
    year: int | None = Query(None, ge=1970, le=9999),
) -> ApiResponse[AnalysisOverviewRead]:
    return success(await get_analysis_overview(db, heatmap_year=year))
