import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from geoalchemy2 import Geography
from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    Computed,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column

from space_shape_api.db import Base

PUBLIC_STATUSES = ("active", "under_offer")


class Listing(Base):
    __tablename__ = "listings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(Text, unique=True)
    org_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id"), index=True)
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id"), index=True)
    country_code: Mapped[str] = mapped_column(ForeignKey("markets.country_code"))
    place_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("places.id"))
    listing_kind: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(Text)
    property_type: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, server_default="draft")
    source: Mapped[str] = mapped_column(Text, server_default="manual")
    source_ref: Mapped[str | None] = mapped_column(Text)
    price_minor: Mapped[int | None] = mapped_column(BigInteger)
    currency: Mapped[str | None] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    price_period: Mapped[str | None] = mapped_column(Text)
    price_usd_minor: Mapped[int | None] = mapped_column(BigInteger)
    area_m2: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    bedrooms: Mapped[int | None] = mapped_column(SmallInteger)
    bathrooms: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    # The owner's exact point is private. Public queries only ever see public_location.
    exact_lat: Mapped[float | None] = mapped_column(Float)
    exact_lng: Mapped[float | None] = mapped_column(Float)
    location_precision: Mapped[str] = mapped_column(Text, server_default="area")
    public_lat: Mapped[float | None] = mapped_column(Float)
    public_lng: Mapped[float | None] = mapped_column(Float)
    public_location = mapped_column(
        Geography("POINT", srid=4326, spatial_index=True),
        Computed(
            "ST_SetSRID(ST_MakePoint(public_lng, public_lat), 4326)::geography", persisted=True
        ),
    )
    address: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    original_locale: Mapped[str] = mapped_column(Text)
    attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'in_review', 'active', 'under_offer', 'closed', 'expired', "
            "'removed')",
            name="status",
        ),
        CheckConstraint(
            "listing_kind IN ('sale', 'rent', 'lease', 'short_stay')", name="listing_kind"
        ),
        CheckConstraint("location_precision IN ('exact', 'street', 'area')", name="precision"),
        CheckConstraint("price_minor IS NULL OR price_minor >= 0", name="price_non_negative"),
        CheckConstraint("(price_minor IS NULL) = (currency IS NULL)", name="price_has_currency"),
        CheckConstraint(
            "price_period IS NULL OR price_period IN ('week', 'month', 'night', 'year')",
            name="price_period",
        ),
        CheckConstraint("area_m2 IS NULL OR area_m2 > 0", name="area_positive"),
        CheckConstraint("bedrooms IS NULL OR bedrooms >= 0", name="bedrooms_non_negative"),
        UniqueConstraint("org_id", "source", "source_ref"),
        Index(
            "ix_listings_active_browse",
            "country_code",
            "listing_kind",
            "category",
            "price_usd_minor",
            postgresql_where=text("status = 'active'"),
        ),
        Index(
            "ix_listings_active_newest",
            "country_code",
            text("published_at DESC"),
            text("id DESC"),
            postgresql_where=text("status = 'active'"),
        ),
    )


class ListingTranslation(Base):
    __tablename__ = "listing_translations"

    listing_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), primary_key=True
    )
    locale: Mapped[str] = mapped_column(Text, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    origin: Mapped[str] = mapped_column(Text, server_default="human")
    reviewed: Mapped[bool] = mapped_column(server_default="false")
    search_tsv = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('simple', coalesce(title, '') || ' ' || coalesce(description, ''))",
            persisted=True,
        ),
    )

    __table_args__ = (
        CheckConstraint("origin IN ('human', 'machine')", name="origin"),
        Index("ix_listing_translations_search_tsv", "search_tsv", postgresql_using="gin"),
    )


class ListingPriceHistory(Base):
    __tablename__ = "listing_price_history"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    listing_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), index=True
    )
    price_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(CHAR(3))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ListingStatusHistory(Base):
    __tablename__ = "listing_status_history"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    listing_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), index=True
    )
    from_status: Mapped[str | None] = mapped_column(Text)
    to_status: Mapped[str] = mapped_column(Text)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("profiles.id"))  # NULL = system
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
