import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from geoalchemy2 import Geography
from sqlalchemy import (
    CHAR,
    CheckConstraint,
    Computed,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Numeric,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from space_shape_api.db import Base


class Market(Base):
    """One row per country the platform operates in. Drives currency, locale, units and rules."""

    __tablename__ = "markets"

    country_code: Mapped[str] = mapped_column(CHAR(2), primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    default_currency: Mapped[str] = mapped_column(CHAR(3))
    default_locale: Mapped[str] = mapped_column(Text)
    supported_locales: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}")
    area_unit: Mapped[str] = mapped_column(Text, server_default="m2")
    listing_kinds: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}")
    status: Mapped[str] = mapped_column(Text, server_default="planned")
    config: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))

    __table_args__ = (
        CheckConstraint("status IN ('planned', 'beta', 'live')", name="status"),
        CheckConstraint("area_unit IN ('m2', 'sqft')", name="area_unit"),
        CheckConstraint("country_code = upper(country_code)", name="country_upper"),
    )


class Currency(Base):
    """ISO 4217 reference data, loaded by an import job rather than written in code."""

    __tablename__ = "currencies"

    code: Mapped[str] = mapped_column(CHAR(3), primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    minor_unit: Mapped[int] = mapped_column(SmallInteger)

    __table_args__ = (
        CheckConstraint("code = upper(code)", name="code_upper"),
        CheckConstraint("minor_unit BETWEEN 0 AND 4", name="minor_unit_range"),
    )


class FxRate(Base):
    __tablename__ = "fx_rates"

    currency: Mapped[str] = mapped_column(ForeignKey("currencies.code"), primary_key=True)
    as_of: Mapped[date] = mapped_column(Date, primary_key=True)
    usd_per_unit: Mapped[Decimal] = mapped_column(Numeric(18, 8))

    __table_args__ = (CheckConstraint("usd_per_unit > 0", name="positive_rate"),)


class Place(Base):
    """Hierarchy: country > region > city > district > neighborhood."""

    __tablename__ = "places"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("places.id"))
    country_code: Mapped[str] = mapped_column(ForeignKey("markets.country_code"))
    kind: Mapped[str] = mapped_column(Text)
    slug: Mapped[str] = mapped_column(Text)
    names: Mapped[dict[str, str]] = mapped_column(JSONB)
    lat: Mapped[float | None] = mapped_column(Float)
    lng: Mapped[float | None] = mapped_column(Float)
    centroid = mapped_column(
        Geography("POINT", srid=4326, spatial_index=True),
        Computed("ST_SetSRID(ST_MakePoint(lng, lat), 4326)::geography", persisted=True),
    )
    external_ids: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("country_code", "parent_id", "slug", postgresql_nulls_not_distinct=True),
        CheckConstraint("lat BETWEEN -90 AND 90", name="lat_range"),
        CheckConstraint("lng BETWEEN -180 AND 180", name="lng_range"),
    )
