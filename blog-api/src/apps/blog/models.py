"""Blog post + per-post stat counters.

`BlogStat` is split out so that high-frequency view/like increments don't
touch the main `blog` row. The plan is to bump counters in Redis and flush
them back here on a schedule.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    func,
)
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base, big_int_pk
from src.core.mixins import SoftDeleteMixin, TimestampMixin

if TYPE_CHECKING:
    from src.apps.category.models import Category
    from src.apps.comment.models import Comment
    from src.apps.tag.models import Tag
    from src.apps.user.models import User


blog_tag = Table(
    "blog_tag",
    Base.metadata,
    Column(
        "blog_id",
        BigInteger,
        ForeignKey("blog.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tag_id",
        BigInteger,
        ForeignKey("tag.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Blog(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "blog"
    __table_args__ = (
        Index("idx_blog_status_pub", "status", "published_at"),
        Index("idx_blog_category", "category_id"),
    )

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("category.id"), nullable=False
    )
    author_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("user.id"), nullable=False
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    summary: Mapped[str | None] = mapped_column(String(512))
    content: Mapped[str] = mapped_column(
        Text().with_variant(LONGTEXT(), "mysql"), nullable=False
    )

    status: Mapped[str] = mapped_column(String(16), default="draft", nullable=False)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allow_comment: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    word_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reading_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime)

    category: Mapped["Category"] = relationship(back_populates="blogs")
    author: Mapped["User"] = relationship(back_populates="blogs")
    tags: Mapped[list["Tag"]] = relationship(
        secondary=blog_tag, back_populates="blogs", lazy="selectin"
    )
    stat: Mapped["BlogStat"] = relationship(
        back_populates="blog",
        uselist=False,
        cascade="all, delete-orphan",
    )
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="blog", cascade="all, delete-orphan"
    )


class BlogStat(Base):
    __tablename__ = "blog_stat"

    blog_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("blog.id", ondelete="CASCADE"),
        primary_key=True,
    )
    view_count: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    like_count: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
        nullable=False,
    )

    blog: Mapped["Blog"] = relationship(back_populates="stat")
