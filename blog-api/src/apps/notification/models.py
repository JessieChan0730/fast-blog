"""ORM model for in-app notifications."""

from __future__ import annotations

from sqlalchemy import BigInteger, Boolean, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base, big_int_pk
from src.core.mixins import CreatedAtMixin


class Notification(Base, CreatedAtMixin):
    __tablename__ = "notification"

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    recipient_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("user.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    # JSON-encoded payload as a plain text column so SQLite (tests) and
    # MySQL (prod) agree on the storage type. Consumers parse with
    # `json.loads` at the service / UI boundary.
    content: Mapped[str | None] = mapped_column(Text)
    read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (Index("idx_notification_recipient_read", "recipient_id", "read"),)


class NotificationType:
    """Centralized notification `type` codes. Adding a new code here keeps
    the discriminator string consistent between producers and the UI."""

    PASSWORD_RESET_REQUEST = "password_reset_request"
