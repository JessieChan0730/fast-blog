"""add photo images

Revision ID: d8f6a2c4b9e1
Revises: c4f2a1b3d5e6
Create Date: 2026-07-04 00:00:00.000000+00:00

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d8f6a2c4b9e1"
down_revision: str | None = "c4f2a1b3d5e6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "photo_image",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer(), "sqlite"),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("photo_id", sa.BigInteger(), nullable=False),
        sa.Column("image_url", sa.String(length=512), nullable=False),
        sa.Column("thumbnail_url", sa.String(length=512), nullable=True),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("mime_type", sa.String(length=64), nullable=True),
        sa.Column("sort", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["photo_id"],
            ["photo.id"],
            name=op.f("fk_photo_image_photo_id_photo"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_photo_image")),
    )
    op.create_index("idx_photo_image_photo", "photo_image", ["photo_id"], unique=False)

    op.execute(
        sa.text(
            """
            INSERT INTO photo_image (
                photo_id,
                image_url,
                thumbnail_url,
                width,
                height,
                size_bytes,
                mime_type,
                sort,
                created_at,
                updated_at
            )
            SELECT
                id,
                image_url,
                thumbnail_url,
                width,
                height,
                size_bytes,
                mime_type,
                0,
                created_at,
                updated_at
            FROM photo
            WHERE image_url IS NOT NULL
            """
        )
    )


def downgrade() -> None:
    op.drop_index("idx_photo_image_photo", table_name="photo_image")
    op.drop_table("photo_image")
