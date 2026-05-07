"""Friend link with admin-side moderation."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base, big_int_pk
from src.core.mixins import TimestampMixin


class FriendLink(Base, TimestampMixin):
    __tablename__ = "friend_link"

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    url: Mapped[str] = mapped_column(String(512), nullable=False)
    avatar: Mapped[str | None] = mapped_column(String(512))
    description: Mapped[str | None] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(128))

    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    reject_reason: Mapped[str | None] = mapped_column(String(255))
    sort: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime)
