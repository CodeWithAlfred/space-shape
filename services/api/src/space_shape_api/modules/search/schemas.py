import uuid
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from space_shape_api.modules.listings.schemas import ListingSummary, Locale


class SearchParams(BaseModel):
    """Every filter is validated; unknown parameters are rejected."""

    model_config = ConfigDict(extra="forbid")

    country: str = Field(pattern=r"^[A-Za-z]{2}$")  # a hard filter: search is always per market
    q: str | None = Field(default=None, min_length=1, max_length=120)
    listing_kind: Literal["sale", "rent", "lease", "short_stay"] | None = None
    category: str | None = Field(default=None, max_length=40)
    property_type: str | None = Field(default=None, max_length=40)
    place_id: uuid.UUID | None = None
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    min_price: int | None = Field(default=None, ge=0)
    max_price: int | None = Field(default=None, ge=0)
    min_usd: int | None = Field(default=None, ge=0)
    max_usd: int | None = Field(default=None, ge=0)
    bedrooms_min: int | None = Field(default=None, ge=0, le=50)
    min_lng: float | None = Field(default=None, ge=-180, le=180)
    min_lat: float | None = Field(default=None, ge=-90, le=90)
    max_lng: float | None = Field(default=None, ge=-180, le=180)
    max_lat: float | None = Field(default=None, ge=-90, le=90)
    near_lat: float | None = Field(default=None, ge=-90, le=90)
    near_lng: float | None = Field(default=None, ge=-180, le=180)
    radius_m: int | None = Field(default=None, gt=0, le=200_000)
    sort: Literal["newest", "price_usd_asc", "price_usd_desc"] = "newest"
    limit: int = Field(default=20, ge=1, le=50)
    cursor: str | None = Field(default=None, max_length=300)
    locale: Locale | None = None

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        bbox = [self.min_lng, self.min_lat, self.max_lng, self.max_lat]
        if any(v is not None for v in bbox) and any(v is None for v in bbox):
            raise ValueError("send all four bounding box values together")
        if self.min_lng is not None and self.max_lng is not None and self.min_lng > self.max_lng:
            raise ValueError("bounding boxes that cross the antimeridian are not supported yet")
        if self.min_lat is not None and self.max_lat is not None and self.min_lat > self.max_lat:
            raise ValueError("min_lat must not exceed max_lat")
        near = [self.near_lat, self.near_lng, self.radius_m]
        if any(v is not None for v in near) and any(v is None for v in near):
            raise ValueError("send near_lat, near_lng and radius_m together")
        if (self.min_price is not None or self.max_price is not None) and not self.currency:
            raise ValueError("min_price and max_price need a currency")
        return self


class SearchResults(BaseModel):
    items: list[ListingSummary]
    next_cursor: str | None
