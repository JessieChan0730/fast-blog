"""CMS menu model used to generate backend-driven admin routes."""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base, big_int_pk
from src.core.mixins import TimestampMixin


class CmsMenu(Base, TimestampMixin):
    __tablename__ = "cms_menu"

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    parent_id: Mapped[int | None] = mapped_column(
        big_int_pk(),
        ForeignKey("cms_menu.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    path: Mapped[str] = mapped_column(String(255), nullable=False)
    component: Mapped[str | None] = mapped_column(String(255))
    title: Mapped[str] = mapped_column(String(64), nullable=False)
    en_title: Mapped[str | None] = mapped_column(String(64))
    icon: Mapped[str | None] = mapped_column(String(128))
    order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    affix_tab: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    keep_alive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hide_in_menu: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    access_codes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    parent: Mapped[CmsMenu | None] = relationship(
        back_populates="children",
        remote_side=[id],
    )
    children: Mapped[list[CmsMenu]] = relationship(
        back_populates="parent",
        cascade="all, delete-orphan",
        single_parent=True,
    )

    def normalized_access_codes(self) -> list[str]:
        raw: Any = self.access_codes or []
        if not isinstance(raw, list):
            return []
        return [code for code in raw if isinstance(code, str) and code]
