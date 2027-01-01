import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from space_shape_api.db import Base


class Report(Base):
    """A person reporting a listing, message or user. Reviewed by staff."""

    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    reporter_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"))
    target_type: Mapped[str] = mapped_column(Text)
    target_id: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text)
    details: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, server_default="open")
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("profiles.id"))
    resolution_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint("target_type IN ('listing', 'message', 'user')", name="target_type"),
        CheckConstraint(
            "reason IN ('spam', 'scam', 'harassment', 'inappropriate', 'misleading', 'other')",
            name="reason",
        ),
        CheckConstraint("status IN ('open', 'resolved', 'dismissed')", name="status"),
        UniqueConstraint("reporter_id", "target_type", "target_id"),
        Index("ix_reports_status_created", "status", "created_at"),
    )
