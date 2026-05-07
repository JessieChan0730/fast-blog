"""Admin operation audit log.

`user_id` is intentionally not a foreign key — log rows must outlive
the user that produced them.
"""

from __future__ import annotations

from sqlalchemy import JSON, BigInteger, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base, big_int_pk
from src.core.mixins import CreatedAtMixin


class OperationLog(Base, CreatedAtMixin):
    __tablename__ = "operation_log"
    __table_args__ = (Index("idx_op_user", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger)
    module: Mapped[str | None] = mapped_column(String(32))
    action: Mapped[str | None] = mapped_column(String(32))
    target_type: Mapped[str | None] = mapped_column(String(32))
    target_id: Mapped[str | None] = mapped_column(String(64))
    detail: Mapped[dict | None] = mapped_column(JSON)
    ip: Mapped[str | None] = mapped_column(String(64))
