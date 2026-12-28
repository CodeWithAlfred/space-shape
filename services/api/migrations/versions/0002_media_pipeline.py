"""media pipeline

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-27 09:17:14.350137
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "listing_media",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("listing_id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.Text(), server_default="photo", nullable=False),
        sa.Column("status", sa.Text(), server_default="pending", nullable=False),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
        sa.Column("filename", sa.Text(), nullable=True),
        sa.Column("original_key", sa.Text(), nullable=False),
        sa.Column("content_type", sa.Text(), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("sha256", sa.Text(), nullable=True),
        sa.Column("phash", sa.BigInteger(), nullable=True),
        sa.Column(
            "variants",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "alt_text",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "flags",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("kind IN ('photo', 'floorplan')", name=op.f("ck_listing_media_kind")),
        sa.CheckConstraint(
            "status IN ('pending', 'uploaded', 'processing', 'ready', 'rejected')",
            name=op.f("ck_listing_media_status"),
        ),
        sa.CheckConstraint("size_bytes > 0", name=op.f("ck_listing_media_size_positive")),
        sa.ForeignKeyConstraint(
            ["listing_id"],
            ["listings.id"],
            name=op.f("fk_listing_media_listing_id_listings"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_listing_media")),
    )
    op.create_index(
        "ix_listing_media_listing_position",
        "listing_media",
        ["listing_id", "position"],
        unique=False,
    )
    op.create_index(
        "ix_listing_media_phash",
        "listing_media",
        ["phash"],
        unique=False,
        postgresql_where=sa.text("phash IS NOT NULL"),
    )
    op.add_column(
        "outbox_events", sa.Column("attempts", sa.Integer(), server_default="0", nullable=False)
    )
    op.add_column("outbox_events", sa.Column("last_error", sa.Text(), nullable=True))
    op.add_column(
        "outbox_events", sa.Column("failed_at", sa.DateTime(timezone=True), nullable=True)
    )
    # The pending-events index must also skip parked (failed) events; Alembic cannot see predicate changes.
    op.drop_index(
        "ix_outbox_events_pending",
        table_name="outbox_events",
        postgresql_where=sa.text("processed_at IS NULL"),
    )
    op.create_index(
        "ix_outbox_events_pending",
        "outbox_events",
        ["id"],
        unique=False,
        postgresql_where=sa.text("processed_at IS NULL AND failed_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "ix_outbox_events_pending",
        table_name="outbox_events",
        postgresql_where=sa.text("processed_at IS NULL AND failed_at IS NULL"),
    )
    op.create_index(
        "ix_outbox_events_pending",
        "outbox_events",
        ["id"],
        unique=False,
        postgresql_where=sa.text("processed_at IS NULL"),
    )
    op.drop_column("outbox_events", "failed_at")
    op.drop_column("outbox_events", "last_error")
    op.drop_column("outbox_events", "attempts")
    op.drop_index(
        "ix_listing_media_phash",
        table_name="listing_media",
        postgresql_where=sa.text("phash IS NOT NULL"),
    )
    op.drop_index("ix_listing_media_listing_position", table_name="listing_media")
    op.drop_table("listing_media")
