import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Locale = Annotated[str, Field(pattern=r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")]
MediaKind = Literal["photo", "floorplan", "panorama", "video"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class UploadFile(StrictModel):
    filename: str = Field(min_length=1, max_length=200)
    content_type: str = Field(max_length=100)
    size_bytes: int = Field(ge=1)
    kind: MediaKind = "photo"


class UploadRequest(StrictModel):
    files: list[UploadFile] = Field(min_length=1, max_length=10)


class PresignedOut(BaseModel):
    url: str
    method: str
    headers: dict[str, str]
    expires_at: datetime


class UploadSlot(BaseModel):
    media_id: uuid.UUID
    upload: PresignedOut


class UploadResponse(BaseModel):
    items: list[UploadSlot]


class Hotspot(StrictModel):
    """A clickable spot in a panorama that leads to another panorama of the same listing."""

    yaw: float = Field(ge=-180, le=180)
    pitch: float = Field(ge=-90, le=90)
    target_media_id: uuid.UUID
    label: str | None = Field(default=None, max_length=60)


class HotspotsUpdate(StrictModel):
    hotspots: list[Hotspot] = Field(max_length=50)


class MediaVariantOut(BaseModel):
    url: str
    width: int
    height: int
    content_type: str | None = None


class MediaOut(BaseModel):
    id: uuid.UUID
    kind: str
    status: str
    position: int
    label: str | None
    width: int | None
    height: int | None
    duration_seconds: float | None
    alt_text: dict[str, str]
    variants: dict[str, MediaVariantOut]
    hotspots: list[Hotspot]
    # Only returned to people who manage the listing.
    filename: str | None = None
    flags: dict[str, Any] | None = None
    rejection_reason: str | None = None


class MediaUpdate(StrictModel):
    alt_text: dict[Locale, Annotated[str, Field(max_length=300)]] | None = Field(
        default=None, max_length=10
    )
    label: str | None = Field(default=None, max_length=80)  # e.g. the room name


class OrderUpdate(StrictModel):
    ids: list[uuid.UUID] = Field(min_length=1, max_length=100)
