import re
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from space_shape_api.modules.listings.models import Listing, ListingTranslation
from space_shape_api.modules.media.schemas import MediaOut
from space_shape_api.modules.tours.schemas import TourOut

Slug = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{1,39}$")]
Locale = Annotated[str, Field(pattern=r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")]
_ATTR_KEY = re.compile(r"^[a-z][a-z0-9_]{0,39}$")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class PriceIn(StrictModel):
    amount_minor: int = Field(ge=0, le=10**15)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    period: Literal["week", "month", "night", "year"] | None = None


class LocationIn(StrictModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    precision: Literal["exact", "street", "area"] = "area"


def _check_bag(value: dict[str, Any] | None, max_keys: int) -> dict[str, Any] | None:
    if value is None:
        return None
    if len(value) > max_keys:
        raise ValueError(f"at most {max_keys} entries")
    for key in value:
        if not _ATTR_KEY.match(key):
            raise ValueError(f"invalid key {key!r}")
    return value


class _ListingFields(StrictModel):
    place_id: uuid.UUID | None = None
    category: Slug | None = None
    property_type: Slug | None = None
    title: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, max_length=8000)
    price: PriceIn | None = None
    area_m2: Decimal | None = Field(default=None, gt=0, lt=10**7, decimal_places=2)
    bedrooms: int | None = Field(default=None, ge=0, le=50)
    bathrooms: Decimal | None = Field(default=None, ge=0, le=50, decimal_places=1)
    location: LocationIn | None = None
    address: dict[str, Annotated[str, Field(max_length=200)]] | None = None
    attributes: dict[str, str | int | float | bool] | None = None

    @field_validator("address")
    @classmethod
    def _address(cls, value: dict[str, str] | None) -> dict[str, str] | None:
        return _check_bag(value, 12)  # type: ignore[return-value]

    @field_validator("attributes")
    @classmethod
    def _attributes(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        return _check_bag(value, 50)


class ListingCreate(_ListingFields):
    """Owner and status are never accepted from the client: the server derives them."""

    org_id: uuid.UUID | None = None
    country_code: str = Field(pattern=r"^[A-Z]{2}$")
    listing_kind: Literal["sale", "rent", "lease", "short_stay"]
    category: Slug  # type: ignore[assignment]
    property_type: Slug  # type: ignore[assignment]
    title: str = Field(min_length=3, max_length=160)
    locale: Locale

    @field_validator("country_code", mode="before")
    @classmethod
    def _upper(cls, value: Any) -> Any:
        return value.upper() if isinstance(value, str) else value


class ListingUpdate(_ListingFields):
    pass


class StatusChange(StrictModel):
    to: Literal["under_offer", "active", "closed"]
    reason: str | None = Field(default=None, max_length=300)


class StaffDecision(StrictModel):
    decision: Literal["approve", "request_changes", "remove"]
    reason: str | None = Field(default=None, max_length=500)


class PriceOut(BaseModel):
    amount_minor: int
    currency: str
    period: str | None
    usd_minor: int | None


class LocationOut(BaseModel):
    lat: float
    lng: float
    precision: Literal["exact", "street", "area"]


class ListingSummary(BaseModel):
    id: uuid.UUID
    slug: str
    status: str
    country_code: str
    place_id: uuid.UUID | None
    listing_kind: str
    category: str
    property_type: str
    title: str
    price: PriceOut | None
    area_m2: float | None
    bedrooms: int | None
    bathrooms: float | None
    location: LocationOut | None
    published_at: datetime | None
    cover_url: str | None = None

    @classmethod
    def build(
        cls,
        listing: Listing,
        translation: ListingTranslation | None,
        *,
        exact: bool = False,
        cover_url: str | None = None,
    ) -> "ListingSummary":
        return cls(**_common(listing, translation, exact), cover_url=cover_url)


class ListingOut(ListingSummary):
    org_id: uuid.UUID | None
    owner_id: uuid.UUID | None  # only returned to people who manage the listing
    description: str | None
    locale: str
    original_locale: str
    address: dict[str, Any] | None  # only returned to people who manage the listing
    attributes: dict[str, Any]
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime
    can_manage: bool
    media: list[MediaOut] = []
    tours: list[TourOut] = []

    @classmethod
    def build(  # type: ignore[override]
        cls,
        listing: Listing,
        translation: ListingTranslation | None,
        *,
        exact: bool = False,
        media: list[MediaOut] | None = None,
        tours: list[TourOut] | None = None,
    ) -> "ListingOut":
        media = media or []
        return cls(
            **_common(listing, translation, exact),
            cover_url=_first_cover(media),
            media=media,
            tours=tours or [],
            org_id=listing.org_id,
            owner_id=listing.owner_id if exact else None,
            description=translation.description if translation else None,
            locale=translation.locale if translation else listing.original_locale,
            original_locale=listing.original_locale,
            address=listing.address if exact else None,
            attributes=listing.attributes or {},
            expires_at=listing.expires_at,
            created_at=listing.created_at,
            updated_at=listing.updated_at,
            can_manage=exact,
        )


def _common(
    listing: Listing, translation: ListingTranslation | None, exact: bool
) -> dict[str, Any]:
    price = None
    if listing.price_minor is not None and listing.currency is not None:
        price = PriceOut(
            amount_minor=listing.price_minor,
            currency=listing.currency,
            period=listing.price_period,
            usd_minor=listing.price_usd_minor,
        )
    lat, lng = (
        (listing.exact_lat, listing.exact_lng)
        if exact and listing.exact_lat is not None
        else (listing.public_lat, listing.public_lng)
    )
    location = None
    if lat is not None and lng is not None:
        location = LocationOut(lat=lat, lng=lng, precision=listing.location_precision)  # type: ignore[arg-type]
    return {
        "id": listing.id,
        "slug": listing.slug,
        "status": listing.status,
        "country_code": listing.country_code,
        "place_id": listing.place_id,
        "listing_kind": listing.listing_kind,
        "category": listing.category,
        "property_type": listing.property_type,
        "title": translation.title if translation else "",
        "price": price,
        "area_m2": float(listing.area_m2) if listing.area_m2 is not None else None,
        "bedrooms": listing.bedrooms,
        "bathrooms": float(listing.bathrooms) if listing.bathrooms is not None else None,
        "location": location,
        "published_at": listing.published_at,
    }


def _first_cover(media: list[MediaOut]) -> str | None:
    for item in media:
        if item.status == "ready" and item.kind == "photo" and item.variants:
            chosen = item.variants.get("medium") or next(iter(item.variants.values()))
            return chosen.url
    return None
