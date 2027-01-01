"""Turning new listings into notifications for people with saved searches."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import exists, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.config import get_settings
from space_shape_api.modules.listings import service as listing_service
from space_shape_api.modules.listings.models import Listing
from space_shape_api.modules.notifications import service as notifications
from space_shape_api.modules.saved_searches.models import SavedSearch, SavedSearchMatch
from space_shape_api.modules.search.schemas import SearchParams
from space_shape_api.modules.search.service import apply_filters

PERIODS = {"daily": timedelta(days=1), "weekly": timedelta(days=7)}


def params_for(search: SavedSearch) -> SearchParams:
    return SearchParams(**search.criteria)


async def _already_announced(
    session: AsyncSession, search_id: uuid.UUID, listing_id: uuid.UUID
) -> bool:
    return bool(
        await session.scalar(
            select(
                exists().where(
                    SavedSearchMatch.saved_search_id == search_id,
                    SavedSearchMatch.listing_id == listing_id,
                )
            )
        )
    )


async def handle_listing_published(session: AsyncSession, payload: dict[str, Any]) -> None:
    """Instant alerts: check the new listing against every instant search in its country."""
    listing = await session.get(Listing, uuid.UUID(payload["listing_id"]))
    if listing is None or listing.status != "active":
        return
    searches = await session.scalars(
        select(SavedSearch).where(
            SavedSearch.frequency == "instant",
            func.lower(SavedSearch.criteria["country"].astext) == listing.country_code.lower(),
            SavedSearch.user_id != listing.owner_id,
        )
    )
    translation = await listing_service.get_translation(session, listing)
    for search in list(searches):
        if await _already_announced(session, search.id, listing.id):
            continue
        matched = await session.scalar(
            apply_filters(select(Listing.id).where(Listing.id == listing.id), params_for(search))
        )
        if matched is None:
            continue
        session.add(SavedSearchMatch(saved_search_id=search.id, listing_id=listing.id))
        await notifications.add(
            session,
            search.user_id,
            "saved_search.match",
            {
                "saved_search_id": str(search.id),
                "saved_search_name": search.name,
                "listing_id": str(listing.id),
                "title": translation.title if translation else "",
            },
        )


async def run_digests(session: AsyncSession, frequency: str, now: datetime | None = None) -> int:
    """Daily and weekly digests, meant to be started by a scheduler. Returns how many were sent."""
    now = now or datetime.now(UTC)
    due = await session.scalars(
        select(SavedSearch).where(
            SavedSearch.frequency == frequency,
            (SavedSearch.last_digest_at.is_(None))
            | (SavedSearch.last_digest_at <= now - PERIODS[frequency]),
        )
    )
    sent = 0
    for search in list(due):
        since = search.last_digest_at or search.created_at
        announced = exists().where(
            SavedSearchMatch.saved_search_id == search.id,
            SavedSearchMatch.listing_id == Listing.id,
        )
        stmt = (
            apply_filters(select(Listing), params_for(search))
            .where(Listing.published_at > since, Listing.owner_id != search.user_id, ~announced)
            .order_by(Listing.published_at.desc(), Listing.id.desc())
            .limit(get_settings().alert_digest_max_listings)
        )
        listings = list(await session.scalars(stmt))
        search.last_digest_at = now
        if not listings:
            continue
        await session.execute(
            insert(SavedSearchMatch)
            .values([{"saved_search_id": search.id, "listing_id": x.id} for x in listings])
            .on_conflict_do_nothing()
        )
        await notifications.add(
            session,
            search.user_id,
            "saved_search.digest",
            {
                "saved_search_id": str(search.id),
                "saved_search_name": search.name,
                "count": len(listings),
                "listing_ids": [str(x.id) for x in listings[:5]],
            },
        )
        sent += 1
    return sent
