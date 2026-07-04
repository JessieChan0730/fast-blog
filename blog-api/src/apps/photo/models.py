"""Photo gallery."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base, big_int_pk
from src.core.mixins import SoftDeleteMixin, TimestampMixin

if TYPE_CHECKING:
    from src.apps.category.models import Category
    from src.apps.tag.models import Tag


photo_tag = Table(
    "photo_tag",
    Base.metadata,
    Column(
        "photo_id",
        BigInteger,
        ForeignKey("photo.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tag_id",
        BigInteger,
        ForeignKey("tag.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Photo(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "photo"
    __table_args__ = (Index("idx_photo_cat", "category_id"),)

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    category_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("category.id", ondelete="SET NULL")
    )

    title: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(String(512))
    image_url: Mapped[str] = mapped_column(String(512), nullable=False)
    thumbnail_url: Mapped[str | None] = mapped_column(String(512))

    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    mime_type: Mapped[str | None] = mapped_column(String(64))
    location: Mapped[str | None] = mapped_column(String(128))
    exif: Mapped[dict | None] = mapped_column(JSON)
    taken_at: Mapped[datetime | None] = mapped_column(DateTime)

    is_visible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sort: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    category: Mapped[Category | None] = relationship(back_populates="photos")
    tags: Mapped[list[Tag]] = relationship(
        secondary=photo_tag, back_populates="photos", lazy="selectin"
    )
    images: Mapped[list[PhotoImage]] = relationship(
        back_populates="photo",
        cascade="all, delete-orphan",
        order_by="PhotoImage.sort.asc(), PhotoImage.id.asc()",
        lazy="selectin",
    )


class PhotoImage(Base, TimestampMixin):
    __tablename__ = "photo_image"
    __table_args__ = (Index("idx_photo_image_photo", "photo_id"),)

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    photo_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("photo.id", ondelete="CASCADE"), nullable=False
    )
    image_url: Mapped[str] = mapped_column(String(512), nullable=False)
    thumbnail_url: Mapped[str | None] = mapped_column(String(512))
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    mime_type: Mapped[str | None] = mapped_column(String(64))
    sort: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    photo: Mapped[Photo] = relationship(back_populates="images")
