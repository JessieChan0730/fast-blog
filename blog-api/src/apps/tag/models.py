"""Global Tag model, shared by blog / photo / profile."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base, big_int_pk
from src.core.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from src.apps.blog.models import Blog
    from src.apps.photo.models import Photo


class Tag(Base, CreatedAtMixin):
    __tablename__ = "tag"

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    color: Mapped[str | None] = mapped_column(String(16))

    blogs: Mapped[list["Blog"]] = relationship(
        secondary="blog_tag", back_populates="tags"
    )
    photos: Mapped[list["Photo"]] = relationship(
        secondary="photo_tag", back_populates="tags"
    )
