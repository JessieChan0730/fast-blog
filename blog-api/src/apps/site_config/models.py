"""Site-wide KV configuration.

Anything that admins should be able to tweak from the CMS goes here:
copyright string, ICP filing number, image-host config, SMTP creds,
backup schedule, etc. `value_type` tells the CMS how to render the
input control; `is_secret` masks the value in the UI.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base, big_int_pk


class SiteConfig(Base):
    __tablename__ = "site_config"

    config_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    config_value: Mapped[str | None] = mapped_column(Text)
    value_type: Mapped[str] = mapped_column(String(16), default="string", nullable=False)
    # `group` is reserved in MySQL; SQLAlchemy quotes it automatically.
    group: Mapped[str] = mapped_column(String(32), default="general", nullable=False)
    label: Mapped[str | None] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(String(255))
    is_secret: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sort: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
        nullable=False,
    )
