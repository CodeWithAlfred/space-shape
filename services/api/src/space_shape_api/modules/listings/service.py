import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.config import get_settings
from space_shape_api.errors import AppError
from space_shape_api.modules.identity.models import Organization, OrgMember, Profile
from space_shape_api.modules.listings.lifecycle import (
    EDITABLE,
    LIVE,
    Actor,
    InvalidTransition,
    Status,
    assert_transition,
)
from space_shape_api.modules.listings.models import (
    PUBLIC_STATUSES,
    Listing,
    ListingPriceHistory,
    ListingStatusHistory,
    ListingTranslation,
)
from space_shape_api.modules.listings.schemas import (
    ListingCreate,
    ListingUpdate,
    LocationIn,
    PriceIn,
)
from space_shape_api.modules.media.models import ListingMedia
from space_shape_api.modules.reference.models import Currency, FxRate, Market, Place
from space_shape_api.outbox import emit
from space_shape_api.slugs import slugify

DEFAULT_REQUIRED_FIELDS = ("title", "price", "place")
ORG_PUBLISHER_ROLES = ("owner", "admin", "agent")


def _not_found() -> AppError:
    return AppError(404, "listing_not_found", "Listing not found.")


# ---------------------------------------------------------------- reference checks


async def _market_for(session: AsyncSession, country_code: str, listing_kind: str) -> Market:
    market = await session.get(Market, country_code)
    if market is None or market.status == "planned":
        raise AppError(422, "unknown_market", "That country is not open for listings yet.")
    if listing_kind not in market.listing_kinds:
        raise AppError(422, "listing_kind_not_allowed", "That listing type is not offered here.")
    return market


async def _place_for(
    session: AsyncSession, place_id: uuid.UUID | None, country_code: str
) -> Place | None:
    if place_id is None:
        return None
    place = await session.get(Place, place_id)
    if place is None or place.country_code != country_code:
        raise AppError(422, "unknown_place", "That place does not exist in this country.")
    return place


async def _org_for(
    session: AsyncSession, profile: Profile, org_id: uuid.UUID | None
) -> uuid.UUID | None:
    if org_id is None:
        return None
    allowed = await session.scalar(
        select(
            exists().where(
                OrgMember.org_id == org_id,
                OrgMember.user_id == profile.id,
                OrgMember.role.in_(ORG_PUBLISHER_ROLES),
            )
        )
    )
    if not allowed:
        raise AppError(403, "forbidden", "You cannot publish for that organization.")
    return org_id


# ---------------------------------------------------------------- money and location


async def usd_minor(session: AsyncSession, amount_minor: int, currency: str) -> int | None:
    """Convert to US dollars (minor units) with the latest stored rate, or None if unknown."""
    source = await session.get(Currency, currency)
    usd = await session.get(Currency, "USD")
    if source is None or usd is None:
        return None
    if currency == "USD":
        return amount_minor
    rate = await session.scalar(
        select(FxRate.usd_per_unit)
        .where(FxRate.currency == currency, FxRate.as_of <= date.today())
        .order_by(FxRate.as_of.desc())
        .limit(1)
    )
    if rate is None:
        return None
    major = Decimal(amount_minor) / (Decimal(10) ** source.minor_unit)
    return int((major * rate * (Decimal(10) ** usd.minor_unit)).quantize(Decimal(1), ROUND_HALF_UP))


async def _apply_price(session: AsyncSession, listing: Listing, price: PriceIn | None) -> None:
    if price is None:
        listing.price_minor = listing.currency = listing.price_period = None
        listing.price_usd_minor = None
        return
    if await session.get(Currency, price.currency) is None:
        raise AppError(422, "unknown_currency", "That currency is not supported.")
    changed = (listing.price_minor, listing.currency) != (price.amount_minor, price.currency)
    listing.price_minor = price.amount_minor
    listing.currency = price.currency
    listing.price_period = price.period
    listing.price_usd_minor = await usd_minor(session, price.amount_minor, price.currency)
    if changed:
        session.add(
            ListingPriceHistory(
                listing_id=listing.id, price_minor=price.amount_minor, currency=price.currency
            )
        )


def apply_location(listing: Listing, location: LocationIn | None, place: Place | None) -> None:
    """Store the private point, and derive the only point public queries may use."""
    if location is None:
        listing.exact_lat = listing.exact_lng = None
        precision = "area"
    else:
        listing.exact_lat, listing.exact_lng = location.lat, location.lng
        precision = location.precision
    if precision in ("exact", "street") and listing.exact_lat is not None:
        assert listing.exact_lng is not None
        digits = 6 if precision == "exact" else 3
        listing.public_lat = round(listing.exact_lat, digits)
        listing.public_lng = round(listing.exact_lng, digits)
    else:
        precision = "area"
        listing.public_lat = place.lat if place else None
        listing.public_lng = place.lng if place else None
    listing.location_precision = precision


# ---------------------------------------------------------------- reads


async def get_translation(
    session: AsyncSession, listing: Listing, locale: str | None = None
) -> ListingTranslation | None:
    for wanted in (locale, listing.original_locale):
        if wanted:
            found = await session.get(ListingTranslation, (listing.id, wanted))
            if found:
                return found
    return await session.scalar(
        select(ListingTranslation).where(ListingTranslation.listing_id == listing.id).limit(1)
    )


async def can_manage(session: AsyncSession, profile_id: uuid.UUID | None, listing: Listing) -> bool:
    if profile_id is None:
        return False
    if listing.owner_id == profile_id:
        return True
    if listing.org_id is None:
        return False
    return bool(
        await session.scalar(
            select(
                exists().where(
                    OrgMember.org_id == listing.org_id,
                    OrgMember.user_id == profile_id,
                    OrgMember.role.in_(ORG_PUBLISHER_ROLES),
                )
            )
        )
    )


async def load_for_viewer(
    session: AsyncSession, listing_id: uuid.UUID, viewer_id: uuid.UUID | None
) -> tuple[Listing, bool]:
    """Return the listing and whether the viewer manages it. Hidden listings look missing."""
    listing = await session.get(Listing, listing_id)
    if listing is None:
        raise _not_found()
    manager = await can_manage(session, viewer_id, listing)
    if not manager:
        expired = listing.expires_at is not None and listing.expires_at <= datetime.now(UTC)
        if listing.status not in PUBLIC_STATUSES or expired:
            raise _not_found()
    return listing, manager


async def load_managed(session: AsyncSession, listing_id: uuid.UUID, profile: Profile) -> Listing:
    listing = await session.get(Listing, listing_id)
    if listing is None or not await can_manage(session, profile.id, listing):
        raise _not_found()  # do not reveal that someone else's listing exists
    return listing


# ---------------------------------------------------------------- writes


async def create_listing(session: AsyncSession, owner: Profile, data: ListingCreate) -> Listing:
    await _market_for(session, data.country_code, data.listing_kind)
    place = await _place_for(session, data.place_id, data.country_code)
    org_id = await _org_for(session, owner, data.org_id)
    listing_id = uuid.uuid4()
    listing = Listing(
        id=listing_id,
        slug=f"{slugify(data.title, 'listing')}-{listing_id.hex[:8]}",
        org_id=org_id,
        owner_id=owner.id,
        country_code=data.country_code,
        place_id=data.place_id,
        listing_kind=data.listing_kind,
        category=data.category,
        property_type=data.property_type,
        status=Status.DRAFT.value,
        source="manual",
        area_m2=data.area_m2,
        bedrooms=data.bedrooms,
        bathrooms=data.bathrooms,
        address=data.address,
        original_locale=data.locale,
        attributes=data.attributes or {},
    )
    session.add(listing)
    await session.flush()
    await _apply_price(session, listing, data.price)
    apply_location(listing, data.location, place)
    session.add(
        ListingTranslation(
            listing_id=listing.id,
            locale=data.locale,
            title=data.title,
            description=data.description,
            origin="human",
            reviewed=True,
        )
    )
    session.add(
        ListingStatusHistory(listing_id=listing.id, to_status=Status.DRAFT.value, actor_id=owner.id)
    )
    await session.flush()
    return listing


async def update_listing(session: AsyncSession, listing: Listing, data: ListingUpdate) -> Listing:
    if Status(listing.status) not in EDITABLE:
        raise AppError(409, "listing_not_editable", "This listing cannot be edited right now.")
    sent = data.model_fields_set
    for required in ("category", "property_type", "title"):
        if required in sent and getattr(data, required) is None:
            raise AppError(422, "validation_error", f"{required} cannot be empty.")

    place: Place | None = None
    if "place_id" in sent:
        place = await _place_for(session, data.place_id, listing.country_code)
        listing.place_id = data.place_id
    elif listing.place_id:
        place = await session.get(Place, listing.place_id)

    for field in ("category", "property_type", "area_m2", "bedrooms", "bathrooms", "address"):
        if field in sent:
            setattr(listing, field, getattr(data, field))
    if "attributes" in sent:
        listing.attributes = data.attributes or {}
    if "price" in sent:
        await _apply_price(session, listing, data.price)
    if "location" in sent:
        apply_location(listing, data.location, place)
    elif "place_id" in sent:
        current = (
            LocationIn(
                lat=listing.exact_lat,
                lng=listing.exact_lng,
                precision=listing.location_precision,  # type: ignore[arg-type]
            )
            if listing.exact_lat is not None and listing.exact_lng is not None
            else None
        )
        apply_location(listing, current, place)

    if "title" in sent or "description" in sent:
        translation = await session.get(ListingTranslation, (listing.id, listing.original_locale))
        assert translation is not None
        if "title" in sent:
            translation.title = data.title  # type: ignore[assignment]
        if "description" in sent:
            translation.description = data.description
        translation.origin, translation.reviewed = "human", True

    if Status(listing.status) in LIVE:
        emit(session, "listing.updated", {"listing_id": str(listing.id)})
    await session.flush()
    await session.refresh(listing)
    return listing


async def delete_draft(session: AsyncSession, listing: Listing) -> None:
    if listing.status != Status.DRAFT.value:
        raise AppError(409, "listing_not_editable", "Only drafts can be deleted.")
    await session.delete(listing)


async def _move(
    session: AsyncSession,
    listing: Listing,
    target: Status,
    actor: Actor,
    actor_id: uuid.UUID | None,
    reason: str | None = None,
) -> None:
    source = Status(listing.status)
    try:
        assert_transition(source, target, actor)
    except InvalidTransition:
        raise AppError(
            409, "invalid_transition", f"A listing cannot move from {source} to {target}."
        ) from None
    now = datetime.now(UTC)
    listing.status = target.value
    if target is Status.ACTIVE:
        listing.published_at = listing.published_at or now
        listing.expires_at = now + timedelta(days=get_settings().listing_ttl_days)
    session.add(
        ListingStatusHistory(
            listing_id=listing.id,
            from_status=source.value,
            to_status=target.value,
            actor_id=actor_id,
            reason=reason,
        )
    )
    if target is Status.ACTIVE:
        emit(session, "listing.published", {"listing_id": str(listing.id)})
    elif source in LIVE and target not in LIVE:
        emit(session, "listing.unpublished", {"listing_id": str(listing.id)})
    await session.flush()


async def _is_trusted(session: AsyncSession, listing: Listing) -> bool:
    """Trusted publishers go live immediately; everyone else waits for a person to review."""
    if listing.org_id is not None:
        verified = await session.scalar(
            select(
                exists().where(
                    Organization.id == listing.org_id,
                    Organization.verification_status == "verified",
                )
            )
        )
        if verified:
            return True
    return bool(
        await session.scalar(
            select(
                exists().where(
                    Listing.owner_id == listing.owner_id,
                    Listing.id != listing.id,
                    Listing.published_at.is_not(None),
                    Listing.status.in_(("active", "under_offer", "closed", "expired")),
                )
            )
        )
    )


def missing_fields(
    listing: Listing,
    translation: ListingTranslation | None,
    required: list[str] | tuple[str, ...],
    photos: int = 0,
) -> list[str]:
    present: dict[str, Any] = {
        "title": translation.title if translation else None,
        "description": translation.description if translation else None,
        "price": listing.price_minor,
        "place": listing.place_id,
        "area": listing.area_m2,
        "bedrooms": listing.bedrooms,
        "location": listing.exact_lat,
        "photo": photos,
    }
    return [name for name in required if name in present and not present[name]]


async def submit_listing(session: AsyncSession, owner: Profile, listing: Listing) -> Listing:
    if listing.status != Status.DRAFT.value:
        raise AppError(409, "invalid_transition", "Only drafts can be submitted.")
    market = await session.get(Market, listing.country_code)
    required = (market.config or {}).get("required_listing_fields") if market else None
    translation = await get_translation(session, listing)
    photos = await session.scalar(
        select(func.count())
        .select_from(ListingMedia)
        .where(
            ListingMedia.listing_id == listing.id,
            ListingMedia.status == "ready",
            ListingMedia.kind == "photo",
        )
    )
    problems = missing_fields(
        listing, translation, required or DEFAULT_REQUIRED_FIELDS, photos=photos or 0
    )
    if problems:
        raise AppError(
            422,
            "listing_incomplete",
            "Complete these fields before submitting.",
            details=problems,
        )
    await _move(session, listing, Status.IN_REVIEW, Actor.OWNER, owner.id)
    if await _is_trusted(session, listing):
        await _move(session, listing, Status.ACTIVE, Actor.SYSTEM, None, "auto_approved_trusted")
    return listing


async def owner_change_status(
    session: AsyncSession, owner: Profile, listing: Listing, target: str, reason: str | None
) -> Listing:
    await _move(session, listing, Status(target), Actor.OWNER, owner.id, reason)
    return listing


async def staff_decide(
    session: AsyncSession, staff: Profile, listing: Listing, decision: str, reason: str | None
) -> Listing:
    if decision != "approve" and not reason:
        raise AppError(422, "reason_required", "Give the owner a reason for this decision.")
    target = {
        "approve": Status.ACTIVE,
        "request_changes": Status.DRAFT,
        "remove": Status.REMOVED,
    }[decision]
    await _move(session, listing, target, Actor.STAFF, staff.id, reason)
    return listing
