"""Business logic for the shared tag table."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.tag.models import Tag


async def list_tags(db: AsyncSession) -> list[Tag]:
    stmt = select(Tag).order_by(Tag.name.asc())
    result = await db.execute(stmt)
    return list(result.scalars().all())
