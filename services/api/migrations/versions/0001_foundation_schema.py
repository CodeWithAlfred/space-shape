"""foundation schema

Revision ID: 0001
Revises:
Create Date: 2026-12-26 18:28:41.507575
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geography
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.create_table(
        "currencies",
        sa.Column("code", sa.CHAR(length=3), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("minor_unit", sa.SmallInteger(), nullable=False),
        sa.CheckConstraint("code = upper(code)", name=op.f("ck_currencies_code_upper")),
        sa.CheckConstraint(
            "minor_unit BETWEEN 0 AND 4", name=op.f("ck_currencies_minor_unit_range")
        ),
        sa.PrimaryKeyConstraint("code", name=op.f("pk_currencies")),
    )
    op.create_table(
        "markets",
        sa.Column("country_code", sa.CHAR(length=2), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("default_currency", sa.CHAR(length=3), nullable=False),
        sa.Column("default_locale", sa.Text(), nullable=False),
        sa.Column(
            "supported_locales", postgresql.ARRAY(sa.Text()), server_default="{}", nullable=False
        ),
        sa.Column("area_unit", sa.Text(), server_default="m2", nullable=False),
        sa.Column(
            "listing_kinds", postgresql.ARRAY(sa.Text()), server_default="{}", nullable=False
        ),
        sa.Column("status", sa.Text(), server_default="planned", nullable=False),
        sa.Column(
            "config",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.CheckConstraint("area_unit IN ('m2', 'sqft')", name=op.f("ck_markets_area_unit")),
        sa.CheckConstraint("status IN ('planned', 'beta', 'live')", name=op.f("ck_markets_status")),
        sa.CheckConstraint(
            "country_code = upper(country_code)", name=op.f("ck_markets_country_upper")
        ),
        sa.PrimaryKeyConstraint("country_code", name=op.f("pk_markets")),
    )
    op.create_table(
        "outbox_events",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("topic", sa.Text(), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_outbox_events")),
    )
    op.create_index(
        "ix_outbox_events_pending",
        "outbox_events",
        ["id"],
        unique=False,
        postgresql_where=sa.text("processed_at IS NULL"),
    )
    op.create_table(
        "profiles",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=True),
        sa.Column("username", sa.Text(), nullable=True),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("locale", sa.Text(), server_default="en", nullable=False),
        sa.Column("is_staff", sa.Boolean(), server_default="false", nullable=False),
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
        sa.CheckConstraint(
            "username ~ '^[a-z0-9_]{3,30}$'", name=op.f("ck_profiles_username_format")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_profiles")),
    )
    op.create_index(
        "uq_profiles_username_lower",
        "profiles",
        [sa.literal_column("lower(username)")],
        unique=True,
    )
    op.create_table(
        "fx_rates",
        sa.Column("currency", sa.CHAR(length=3), nullable=False),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("usd_per_unit", sa.Numeric(precision=18, scale=8), nullable=False),
        sa.CheckConstraint("usd_per_unit > 0", name=op.f("ck_fx_rates_positive_rate")),
        sa.ForeignKeyConstraint(
            ["currency"], ["currencies.code"], name=op.f("fk_fx_rates_currency_currencies")
        ),
        sa.PrimaryKeyConstraint("currency", "as_of", name=op.f("pk_fx_rates")),
    )
    op.create_table(
        "organizations",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("country_code", sa.CHAR(length=2), nullable=True),
        sa.Column("verification_status", sa.Text(), server_default="unverified", nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "kind IN ('agency', 'developer', 'landlord', 'feed_partner')",
            name=op.f("ck_organizations_kind"),
        ),
        sa.CheckConstraint(
            "verification_status IN ('unverified', 'pending', 'verified', 'rejected')",
            name=op.f("ck_organizations_verification_status"),
        ),
        sa.ForeignKeyConstraint(
            ["country_code"],
            ["markets.country_code"],
            name=op.f("fk_organizations_country_code_markets"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["profiles.id"], name=op.f("fk_organizations_created_by_profiles")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_organizations")),
        sa.UniqueConstraint("slug", name=op.f("uq_organizations_slug")),
    )
    op.create_geospatial_table(
        "places",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("parent_id", sa.UUID(), nullable=True),
        sa.Column("country_code", sa.CHAR(length=2), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("names", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("lat", sa.Float(), nullable=True),
        sa.Column("lng", sa.Float(), nullable=True),
        sa.Column(
            "centroid",
            Geography(
                geometry_type="POINT",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeogFromText",
                name="geography",
            ),
            sa.Computed("ST_SetSRID(ST_MakePoint(lng, lat), 4326)::geography", persisted=True),
            nullable=True,
        ),
        sa.Column(
            "external_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("lat BETWEEN -90 AND 90", name=op.f("ck_places_lat_range")),
        sa.CheckConstraint("lng BETWEEN -180 AND 180", name=op.f("ck_places_lng_range")),
        sa.ForeignKeyConstraint(
            ["country_code"], ["markets.country_code"], name=op.f("fk_places_country_code_markets")
        ),
        sa.ForeignKeyConstraint(
            ["parent_id"], ["places.id"], name=op.f("fk_places_parent_id_places")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_places")),
        sa.UniqueConstraint(
            "country_code",
            "parent_id",
            "slug",
            name=op.f("uq_places_country_code_parent_id_slug"),
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_geospatial_index(
        "idx_places_centroid",
        "places",
        ["centroid"],
        unique=False,
        postgresql_using="gist",
        postgresql_ops={},
    )
    op.create_geospatial_table(
        "listings",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=True),
        sa.Column("owner_id", sa.UUID(), nullable=False),
        sa.Column("country_code", sa.CHAR(length=2), nullable=False),
        sa.Column("place_id", sa.UUID(), nullable=True),
        sa.Column("listing_kind", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("property_type", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), server_default="draft", nullable=False),
        sa.Column("source", sa.Text(), server_default="manual", nullable=False),
        sa.Column("source_ref", sa.Text(), nullable=True),
        sa.Column("price_minor", sa.BigInteger(), nullable=True),
        sa.Column("currency", sa.CHAR(length=3), nullable=True),
        sa.Column("price_period", sa.Text(), nullable=True),
        sa.Column("price_usd_minor", sa.BigInteger(), nullable=True),
        sa.Column("area_m2", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("bedrooms", sa.SmallInteger(), nullable=True),
        sa.Column("bathrooms", sa.Numeric(precision=3, scale=1), nullable=True),
        sa.Column("exact_lat", sa.Float(), nullable=True),
        sa.Column("exact_lng", sa.Float(), nullable=True),
        sa.Column("location_precision", sa.Text(), server_default="area", nullable=False),
        sa.Column("public_lat", sa.Float(), nullable=True),
        sa.Column("public_lng", sa.Float(), nullable=True),
        sa.Column(
            "public_location",
            Geography(
                geometry_type="POINT",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeogFromText",
                name="geography",
            ),
            sa.Computed(
                "ST_SetSRID(ST_MakePoint(public_lng, public_lat), 4326)::geography", persisted=True
            ),
            nullable=True,
        ),
        sa.Column("address", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("original_locale", sa.Text(), nullable=False),
        sa.Column(
            "attributes",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.CheckConstraint(
            "listing_kind IN ('sale', 'rent', 'lease', 'short_stay')",
            name=op.f("ck_listings_listing_kind"),
        ),
        sa.CheckConstraint(
            "location_precision IN ('exact', 'street', 'area')", name=op.f("ck_listings_precision")
        ),
        sa.CheckConstraint(
            "price_period IS NULL OR price_period IN ('week', 'month', 'night', 'year')",
            name=op.f("ck_listings_price_period"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'in_review', 'active', 'under_offer', 'closed', 'expired', 'removed')",
            name=op.f("ck_listings_status"),
        ),
        sa.CheckConstraint(
            "(price_minor IS NULL) = (currency IS NULL)",
            name=op.f("ck_listings_price_has_currency"),
        ),
        sa.CheckConstraint(
            "area_m2 IS NULL OR area_m2 > 0", name=op.f("ck_listings_area_positive")
        ),
        sa.CheckConstraint(
            "bedrooms IS NULL OR bedrooms >= 0", name=op.f("ck_listings_bedrooms_non_negative")
        ),
        sa.CheckConstraint(
            "price_minor IS NULL OR price_minor >= 0", name=op.f("ck_listings_price_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["country_code"],
            ["markets.country_code"],
            name=op.f("fk_listings_country_code_markets"),
        ),
        sa.ForeignKeyConstraint(
            ["currency"], ["currencies.code"], name=op.f("fk_listings_currency_currencies")
        ),
        sa.ForeignKeyConstraint(
            ["org_id"], ["organizations.id"], name=op.f("fk_listings_org_id_organizations")
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["profiles.id"], name=op.f("fk_listings_owner_id_profiles")
        ),
        sa.ForeignKeyConstraint(
            ["place_id"], ["places.id"], name=op.f("fk_listings_place_id_places")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_listings")),
        sa.UniqueConstraint(
            "org_id", "source", "source_ref", name=op.f("uq_listings_org_id_source_source_ref")
        ),
        sa.UniqueConstraint("slug", name=op.f("uq_listings_slug")),
    )
    op.create_geospatial_index(
        "idx_listings_public_location",
        "listings",
        ["public_location"],
        unique=False,
        postgresql_using="gist",
        postgresql_ops={},
    )
    op.create_index(
        "ix_listings_active_browse",
        "listings",
        ["country_code", "listing_kind", "category", "price_usd_minor"],
        unique=False,
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_index(
        "ix_listings_active_newest",
        "listings",
        ["country_code", sa.literal_column("published_at DESC"), sa.literal_column("id DESC")],
        unique=False,
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_index(op.f("ix_listings_org_id"), "listings", ["org_id"], unique=False)
    op.create_index(op.f("ix_listings_owner_id"), "listings", ["owner_id"], unique=False)
    op.create_table(
        "org_members",
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "role IN ('owner', 'admin', 'agent', 'viewer')", name=op.f("ck_org_members_role")
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organizations.id"],
            name=op.f("fk_org_members_org_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["profiles.id"],
            name=op.f("fk_org_members_user_id_profiles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("org_id", "user_id", name=op.f("pk_org_members")),
    )
    op.create_index(op.f("ix_org_members_user_id"), "org_members", ["user_id"], unique=False)
    op.create_table(
        "listing_price_history",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("listing_id", sa.UUID(), nullable=False),
        sa.Column("price_minor", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.CHAR(length=3), nullable=False),
        sa.Column(
            "changed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["listing_id"],
            ["listings.id"],
            name=op.f("fk_listing_price_history_listing_id_listings"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_listing_price_history")),
    )
    op.create_index(
        op.f("ix_listing_price_history_listing_id"),
        "listing_price_history",
        ["listing_id"],
        unique=False,
    )
    op.create_table(
        "listing_status_history",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("listing_id", sa.UUID(), nullable=False),
        sa.Column("from_status", sa.Text(), nullable=True),
        sa.Column("to_status", sa.Text(), nullable=False),
        sa.Column("actor_id", sa.UUID(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["actor_id"], ["profiles.id"], name=op.f("fk_listing_status_history_actor_id_profiles")
        ),
        sa.ForeignKeyConstraint(
            ["listing_id"],
            ["listings.id"],
            name=op.f("fk_listing_status_history_listing_id_listings"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_listing_status_history")),
    )
    op.create_index(
        op.f("ix_listing_status_history_listing_id"),
        "listing_status_history",
        ["listing_id"],
        unique=False,
    )
    op.create_table(
        "listing_translations",
        sa.Column("listing_id", sa.UUID(), nullable=False),
        sa.Column("locale", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("origin", sa.Text(), server_default="human", nullable=False),
        sa.Column("reviewed", sa.Boolean(), server_default="false", nullable=False),
        sa.Column(
            "search_tsv",
            postgresql.TSVECTOR(),
            sa.Computed(
                "to_tsvector('simple', coalesce(title, '') || ' ' || coalesce(description, ''))",
                persisted=True,
            ),
            nullable=True,
        ),
        sa.CheckConstraint(
            "origin IN ('human', 'machine')", name=op.f("ck_listing_translations_origin")
        ),
        sa.ForeignKeyConstraint(
            ["listing_id"],
            ["listings.id"],
            name=op.f("fk_listing_translations_listing_id_listings"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("listing_id", "locale", name=op.f("pk_listing_translations")),
    )
    op.create_index(
        "ix_listing_translations_search_tsv",
        "listing_translations",
        ["search_tsv"],
        unique=False,
        postgresql_using="gin",
    )


def downgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_index(
        "ix_listing_translations_search_tsv",
        table_name="listing_translations",
        postgresql_using="gin",
    )
    op.drop_table("listing_translations")
    op.drop_index(op.f("ix_listing_status_history_listing_id"), table_name="listing_status_history")
    op.drop_table("listing_status_history")
    op.drop_index(op.f("ix_listing_price_history_listing_id"), table_name="listing_price_history")
    op.drop_table("listing_price_history")
    op.drop_index(op.f("ix_org_members_user_id"), table_name="org_members")
    op.drop_table("org_members")
    op.drop_index(op.f("ix_listings_owner_id"), table_name="listings")
    op.drop_index(op.f("ix_listings_org_id"), table_name="listings")
    op.drop_index(
        "ix_listings_active_newest",
        table_name="listings",
        postgresql_where=sa.text("status = 'active'"),
    )
    op.drop_index(
        "ix_listings_active_browse",
        table_name="listings",
        postgresql_where=sa.text("status = 'active'"),
    )
    op.drop_geospatial_index(
        "idx_listings_public_location",
        table_name="listings",
        postgresql_using="gist",
        column_name="public_location",
    )
    op.drop_geospatial_table("listings")
    op.drop_geospatial_index(
        "idx_places_centroid", table_name="places", postgresql_using="gist", column_name="centroid"
    )
    op.drop_geospatial_table("places")
    op.drop_table("organizations")
    op.drop_table("fx_rates")
    op.drop_index("uq_profiles_username_lower", table_name="profiles")
    op.drop_table("profiles")
    op.drop_index(
        "ix_outbox_events_pending",
        table_name="outbox_events",
        postgresql_where=sa.text("processed_at IS NULL"),
    )
    op.drop_table("outbox_events")
    op.drop_table("markets")
    op.drop_table("currencies")
