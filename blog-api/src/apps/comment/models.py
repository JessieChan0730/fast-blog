"""Blog comment, with self-reference for parent + denormalized root_id.

`root_id` lets the API fetch a whole thread under one top-level comment
in a single query (filter by root_id) instead of recursing parent links.
For top-level comments, set root_id = self.id after the row is inserted.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base, big_int_pk
from src.core.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.apps.blog.models import Blog


class Comment(Base, TimestampMixin):
    __tablename__ = "comment"
    __table_args__ = (
        Index("idx_comment_blog", "blog_id", "status", "created_at"),
        Index("idx_comment_root", "root_id"),
    )

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    blog_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("blog.id", ondelete="CASCADE"),
        nullable=False,
    )
    parent_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("comment.id", ondelete="SET NULL")
    )
    root_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("comment.id", ondelete="SET NULL")
    )

    nickname: Mapped[str] = mapped_column(String(64), nullable=False)
    email: Mapped[str] = mapped_column(String(128), nullable=False)
    avatar: Mapped[str | None] = mapped_column(String(512))
    content: Mapped[str] = mapped_column(Text, nullable=False)

    subscribe_reply: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    ip: Mapped[str | None] = mapped_column(String(64))
    user_agent: Mapped[str | None] = mapped_column(String(255))

    blog: Mapped["Blog"] = relationship(back_populates="comments")
    parent: Mapped["Comment | None"] = relationship(
        "Comment",
        remote_side="Comment.id",
        foreign_keys="Comment.parent_id",
    )
