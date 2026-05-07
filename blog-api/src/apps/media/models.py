"""Uploaded media (images, attachments).

`hash` lets you de-dup uploads of the same file. `ref_count` is bumped
whenever a blog/photo/profile references this media row, and decremented
on unlink — the admin job sweeps `ref_count = 0` rows to drop orphans.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base, big_int_pk
from src.core.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from src.apps.user.models import User


class Media(Base, CreatedAtMixin):
    __tablename__ = "media"
    __table_args__ = (Index("idx_media_hash", "hash"),)

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    uploader_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("user.id", ondelete="SET NULL")
    )

    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(512), nullable=False)
    storage: Mapped[str] = mapped_column(String(32), default="local", nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(64))
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    hash: Mapped[str | None] = mapped_column(String(64))
    ref_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    uploader: Mapped["User | None"] = relationship(back_populates="media_uploads")
