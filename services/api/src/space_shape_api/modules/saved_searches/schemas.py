import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from space_shape_api.modules.search.schemas import SearchParams

Frequency = Literal["instant", "daily", "weekly", "off"]


class SavedSearchCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=80)
    frequency: Frequency = "daily"
    criteria: SearchParams


class SavedSearchUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=80)
    frequency: Frequency | None = None


class SavedSearchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    frequency: str
    criteria: dict[str, Any]
    created_at: datetime
    last_digest_at: datetime | None
