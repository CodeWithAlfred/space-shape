import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from space_shape_api.db import Base


class TourProvider(Base):
    """An approved host for embedded tours. Data, so adding a provider needs no code change."""

    __tablename__ = "tour_providers"

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    hosts: Mapped[list[str]] = mapped_column(ARRAY(Text))
    id_pattern: Mapped[str] = mapped_column(Text)  # one capture group: the id inside the URL
    embed_template: Mapped[str] = mapped_column(Text)  # contains {id}
    kinds: Mapped[list[str]] = mapped_column(ARRAY(Text))
    enabled: Mapped[bool] = mapped_column(server_default="true")

    __table_args__ = (
        CheckConstraint("embed_template LIKE 'https://%{id}%'", name="embed_template_https"),
    )


class ListingTour(Base):
    __tablename__ = "listing_tours"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    listing_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), index=True
    )
    provider_key: Mapped[str] = mapped_column(ForeignKey("tour_providers.key"))
    kind: Mapped[str] = mapped_column(Text)
    title: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text)
    external_id: Mapped[str] = mapped_column(Text)
    embed_url: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, server_default="0")
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (CheckConstraint("kind IN ('tour_3d', 'video')", name="kind"),)
