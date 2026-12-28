import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from space_shape_api.db import Base


class ListingMedia(Base):
    """A photo, floor plan, 360 panorama or short video. Originals stay private; only processed
    variants are public."""

    __tablename__ = "listing_media"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    listing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("listings.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(Text, server_default="photo")
    status: Mapped[str] = mapped_column(Text, server_default="pending")
    position: Mapped[int] = mapped_column(Integer, server_default="0")
    filename: Mapped[str | None] = mapped_column(Text)
    original_key: Mapped[str] = mapped_column(Text)
    content_type: Mapped[str] = mapped_column(Text)
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    duration_seconds: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    label: Mapped[str | None] = mapped_column(Text)
    hotspots: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, server_default=text("'[]'::jsonb")
    )
    sha256: Mapped[str | None] = mapped_column(Text)
    phash: Mapped[int | None] = mapped_column(BigInteger)
    variants: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    alt_text: Mapped[dict[str, str]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    flags: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        CheckConstraint("kind IN ('photo', 'floorplan', 'panorama', 'video')", name="kind"),
        CheckConstraint(
            "status IN ('pending', 'uploaded', 'processing', 'ready', 'rejected')", name="status"
        ),
        CheckConstraint("size_bytes > 0", name="size_positive"),
        Index("ix_listing_media_listing_position", "listing_id", "position"),
        Index("ix_listing_media_phash", "phash", postgresql_where=text("phash IS NOT NULL")),
    )
