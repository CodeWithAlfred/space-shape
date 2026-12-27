import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict


class MarketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    country_code: str
    name: str
    default_currency: str
    default_locale: str
    supported_locales: list[str]
    area_unit: str
    listing_kinds: list[str]
    status: str


class PlaceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    parent_id: uuid.UUID | None
    country_code: str
    kind: str
    slug: str
    names: dict[str, Any]
    lat: float | None
    lng: float | None
