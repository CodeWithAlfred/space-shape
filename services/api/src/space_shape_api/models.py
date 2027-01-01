"""Imports every model so Alembic and the app see one metadata object."""

from space_shape_api.modules.identity.models import Organization, OrgMember, Profile
from space_shape_api.modules.listings.models import (
    Listing,
    ListingPriceHistory,
    ListingStatusHistory,
    ListingTranslation,
)
from space_shape_api.modules.media.models import ListingMedia
from space_shape_api.modules.messaging.models import (
    Block,
    Conversation,
    ConversationParticipant,
    Message,
)
from space_shape_api.modules.notifications.models import Notification
from space_shape_api.modules.reference.models import Currency, FxRate, Market, Place
from space_shape_api.modules.saved_searches.models import SavedSearch, SavedSearchMatch
from space_shape_api.modules.tours.models import ListingTour, TourProvider
from space_shape_api.modules.trust.models import Report
from space_shape_api.outbox import OutboxEvent

__all__ = [
    "Block",
    "Conversation",
    "ConversationParticipant",
    "Message",
    "Notification",
    "Report",
    "SavedSearch",
    "SavedSearchMatch",
    "Currency",
    "FxRate",
    "Listing",
    "ListingMedia",
    "ListingPriceHistory",
    "ListingStatusHistory",
    "ListingTour",
    "ListingTranslation",
    "Market",
    "OrgMember",
    "Organization",
    "OutboxEvent",
    "Place",
    "Profile",
    "TourProvider",
]
