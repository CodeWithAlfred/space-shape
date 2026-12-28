"""tours panoramas and video

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-27 19:43:29.296734
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Alembic cannot see a changed CHECK constraint, so replace it explicitly.
    op.drop_constraint(op.f("ck_listing_media_kind"), "listing_media", type_="check")
    op.create_check_constraint(
        op.f("ck_listing_media_kind"),
        "listing_media",
        "kind IN ('photo', 'floorplan', 'panorama', 'video')",
    )
    op.create_table(
        "tour_providers",
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("hosts", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("id_pattern", sa.Text(), nullable=False),
        sa.Column("embed_template", sa.Text(), nullable=False),
        sa.Column("kinds", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("enabled", sa.Boolean(), server_default="true", nullable=False),
        sa.CheckConstraint(
            "embed_template LIKE 'https://%{id}%'",
            name=op.f("ck_tour_providers_embed_template_https"),
        ),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_tour_providers")),
    )
    op.create_table(
        "listing_tours",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("listing_id", sa.UUID(), nullable=False),
        sa.Column("provider_key", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("external_id", sa.Text(), nullable=False),
        sa.Column("embed_url", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("kind IN ('tour_3d', 'video')", name=op.f("ck_listing_tours_kind")),
        sa.ForeignKeyConstraint(
            ["created_by"], ["profiles.id"], name=op.f("fk_listing_tours_created_by_profiles")
        ),
        sa.ForeignKeyConstraint(
            ["listing_id"],
            ["listings.id"],
            name=op.f("fk_listing_tours_listing_id_listings"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["provider_key"],
            ["tour_providers.key"],
            name=op.f("fk_listing_tours_provider_key_tour_providers"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_listing_tours")),
    )
    op.create_index(
        op.f("ix_listing_tours_listing_id"), "listing_tours", ["listing_id"], unique=False
    )
    op.add_column(
        "listing_media",
        sa.Column("duration_seconds", sa.Numeric(precision=8, scale=2), nullable=True),
    )
    op.add_column("listing_media", sa.Column("label", sa.Text(), nullable=True))
    op.add_column(
        "listing_media",
        sa.Column(
            "hotspots",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.execute("DELETE FROM listing_media WHERE kind IN ('panorama', 'video')")
    op.drop_constraint(op.f("ck_listing_media_kind"), "listing_media", type_="check")
    op.create_check_constraint(
        op.f("ck_listing_media_kind"), "listing_media", "kind IN ('photo', 'floorplan')"
    )
    op.drop_column("listing_media", "hotspots")
    op.drop_column("listing_media", "label")
    op.drop_column("listing_media", "duration_seconds")
    op.drop_index(op.f("ix_listing_tours_listing_id"), table_name="listing_tours")
    op.drop_table("listing_tours")
    op.drop_table("tour_providers")
