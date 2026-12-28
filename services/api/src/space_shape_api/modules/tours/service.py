import re
import uuid
from urllib.parse import urlsplit

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.config import get_settings
from space_shape_api.errors import AppError
from space_shape_api.modules.listings.lifecycle import EDITABLE, Status
from space_shape_api.modules.listings.models import Listing
from space_shape_api.modules.tours.models import ListingTour, TourProvider
from space_shape_api.modules.tours.schemas import TourCreate, TourOut

_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{3,64}$")


def parse_tour_url(providers: list[TourProvider], url: str, kind: str) -> tuple[TourProvider, str]:
    """Accept only https links on an approved host, and rebuild the embed address from our own
    template, so nothing the agent typed ever reaches an iframe unchecked."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise AppError(422, "invalid_tour_url", "That link is not valid.") from None
    host = (parts.hostname or "").lower()
    if (
        parts.scheme != "https"
        or not host
        or parts.username
        or parts.password
        or port not in (None, 443)
    ):
        raise AppError(422, "invalid_tour_url", "Use a plain https link.")
    for provider in providers:
        if not provider.enabled or kind not in provider.kinds:
            continue
        if any(host == h or host.endswith("." + h) for h in provider.hosts):
            found = re.search(provider.id_pattern, url)
            if not found or not _SAFE_ID.match(found.group(1)):
                raise AppError(422, "invalid_tour_url", f"That is not a {provider.name} tour link.")
            return provider, found.group(1)
    raise AppError(422, "unsupported_tour_provider", "Links from that site are not accepted.")


async def enabled_providers(session: AsyncSession) -> list[TourProvider]:
    return list(
        await session.scalars(
            select(TourProvider).where(TourProvider.enabled.is_(True)).order_by(TourProvider.key)
        )
    )


def tour_out(tour: ListingTour) -> TourOut:
    return TourOut(
        id=tour.id,
        provider=tour.provider_key,
        kind=tour.kind,
        title=tour.title,
        embed_url=tour.embed_url,
        source_url=tour.source_url,
    )


async def list_tours(session: AsyncSession, listing_id: uuid.UUID) -> list[TourOut]:
    rows = await session.scalars(
        select(ListingTour)
        .where(ListingTour.listing_id == listing_id)
        .order_by(ListingTour.position, ListingTour.created_at)
    )
    return [tour_out(t) for t in rows]


async def add_tour(
    session: AsyncSession, listing: Listing, author: uuid.UUID, data: TourCreate
) -> ListingTour:
    if Status(listing.status) not in EDITABLE:
        raise AppError(409, "listing_not_editable", "Tours cannot be added right now.")
    count = await session.scalar(
        select(func.count()).select_from(ListingTour).where(ListingTour.listing_id == listing.id)
    )
    if (count or 0) >= get_settings().tour_max_per_listing:
        raise AppError(422, "too_many_tours", "This listing has reached its tour limit.")
    provider, external_id = parse_tour_url(await enabled_providers(session), data.url, data.kind)
    tour = ListingTour(
        listing_id=listing.id,
        provider_key=provider.key,
        kind=data.kind,
        title=data.title or None,
        source_url=data.url,
        external_id=external_id,
        embed_url=provider.embed_template.format(id=external_id),
        position=count or 0,
        created_by=author,
    )
    session.add(tour)
    await session.flush()
    await session.refresh(tour)
    return tour


async def remove_tour(session: AsyncSession, listing: Listing, tour_id: uuid.UUID) -> None:
    tour = await session.get(ListingTour, tour_id)
    if tour is None or tour.listing_id != listing.id:
        raise AppError(404, "tour_not_found", "Tour not found.")
    await session.delete(tour)
