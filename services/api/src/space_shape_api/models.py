"""Imports every model so Alembic and the app see one metadata object."""

from space_shape_api.modules.identity.models import Organization, OrgMember, Profile
from space_shape_api.modules.listings.models import (
    Listing,
    ListingPriceHistory,
    ListingStatusHistory,
    ListingTranslation,
)
from space_shape_api.modules.reference.models import Currency, FxRate, Market, Place
from space_shape_api.outbox import OutboxEvent

__all__ = [
    "Currency",
    "FxRate",
    "Listing",
    "ListingPriceHistory",
    "ListingStatusHistory",
    "ListingTranslation",
    "Market",
    "OrgMember",
    "Organization",
    "OutboxEvent",
    "Place",
    "Profile",
]
