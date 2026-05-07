"""Category model, shared by blog and photo via the `type` discriminator."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base, big_int_pk
from src.core.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.apps.blog.models import Blog
    from src.apps.photo.models import Photo


class Category(Base, TimestampMixin):
    __tablename__ = "category"
    __table_args__ = (
        UniqueConstraint("type", "slug", name="uk_type_slug"),
    )

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    slug: Mapped[str] = mapped_column(String(64), nullable=False)
    sort: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    blogs: Mapped[list["Blog"]] = relationship(back_populates="category")
    photos: Mapped[list["Photo"]] = relationship(back_populates="category")
