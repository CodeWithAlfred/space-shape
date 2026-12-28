import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TourCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    url: str = Field(min_length=10, max_length=500)
    kind: Literal["tour_3d", "video"] = "tour_3d"
    title: str | None = Field(default=None, max_length=120)


class TourOut(BaseModel):
    id: uuid.UUID
    provider: str
    kind: str
    title: str | None
    embed_url: str
    source_url: str


class ProviderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    name: str
    hosts: list[str]
    kinds: list[str]
