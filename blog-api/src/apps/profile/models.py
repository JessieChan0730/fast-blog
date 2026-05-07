"""Site-facade Profile (singleton).

`Profile` holds a single row (id=1) representing the public "site owner"
surface; multi-admin auth lives in the user/role tables, intentionally
decoupled from this profile.

Tech tags reuse the global `Tag` table via `ProfileTag`, which carries
an extra `sort` column — hence the explicit association object pattern.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base, big_int_pk
from src.core.mixins import TimestampMixin

if TYPE_CHECKING:
    from src.apps.tag.models import Tag


class Profile(Base, TimestampMixin):
    __tablename__ = "profile"

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    nickname: Mapped[str] = mapped_column(String(64), nullable=False)
    avatar: Mapped[str | None] = mapped_column(String(512))
    signature: Mapped[str | None] = mapped_column(String(255))
    bio: Mapped[str | None] = mapped_column(
        Text().with_variant(MEDIUMTEXT(), "mysql")
    )
    location: Mapped[str | None] = mapped_column(String(128))
    mbti: Mapped[str | None] = mapped_column(String(8))
    job: Mapped[str | None] = mapped_column(String(64))

    contacts: Mapped[list["ProfileContact"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="ProfileContact.sort",
        lazy="selectin",
    )
    tag_associations: Mapped[list["ProfileTag"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="ProfileTag.sort",
        lazy="selectin",
    )


class ProfileContact(Base):
    __tablename__ = "profile_contact"

    id: Mapped[int] = mapped_column(big_int_pk(), primary_key=True, autoincrement=True)
    profile_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("profile.id", ondelete="CASCADE"),
        nullable=False,
    )
    platform_key: Mapped[str] = mapped_column(String(32), nullable=False)
    label: Mapped[str | None] = mapped_column(String(64))
    icon: Mapped[str | None] = mapped_column(String(255))
    url: Mapped[str] = mapped_column(String(512), nullable=False)
    sort: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    profile: Mapped["Profile"] = relationship(back_populates="contacts")


class ProfileTag(Base):
    __tablename__ = "profile_tag"

    profile_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("profile.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tag_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("tag.id", ondelete="CASCADE"),
        primary_key=True,
    )
    sort: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    profile: Mapped["Profile"] = relationship(back_populates="tag_associations")
    tag: Mapped["Tag"] = relationship(lazy="joined")
