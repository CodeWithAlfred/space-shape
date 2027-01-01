import uuid
from datetime import UTC, datetime
from typing import Any

from geoalchemy2 import Geography
from sqlalchemy import Select, cast, exists, func, or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.modules.listings import service as listing_service
from space_shape_api.modules.listings.models import Listing, ListingTranslation
from space_shape_api.modules.listings.schemas import ListingSummary
from space_shape_api.modules.media import service as media_service
from space_shape_api.modules.media.storage import get_storage
from space_shape_api.modules.reference.models import Place
from space_shape_api.modules.search.schemas import SearchParams, SearchResults
from space_shape_api.pagination import decode_cursor, encode_cursor


def apply_filters(stmt: Select[Any], p: SearchParams) -> Select[Any]:
    now = datetime.now(UTC)
    stmt = stmt.where(
        Listing.status == "active",
        Listing.country_code == p.country.upper(),
        or_(Listing.expires_at.is_(None), Listing.expires_at > now),
    )
    for column, value in (
        (Listing.listing_kind, p.listing_kind),
        (Listing.category, p.category),
        (Listing.property_type, p.property_type),
    ):
        if value:
            stmt = stmt.where(column == value)
    if p.currency:
        stmt = stmt.where(Listing.currency == p.currency)
        if p.min_price is not None:
            stmt = stmt.where(Listing.price_minor >= p.min_price)
        if p.max_price is not None:
            stmt = stmt.where(Listing.price_minor <= p.max_price)
    if p.min_usd is not None:
        stmt = stmt.where(Listing.price_usd_minor >= p.min_usd)
    if p.max_usd is not None:
        stmt = stmt.where(Listing.price_usd_minor <= p.max_usd)
    if p.bedrooms_min is not None:
        stmt = stmt.where(Listing.bedrooms >= p.bedrooms_min)
    if p.place_id:
        tree = select(Place.id).where(Place.id == p.place_id).cte("place_tree", recursive=True)
        tree = tree.union_all(select(Place.id).where(Place.parent_id == tree.c.id))
        stmt = stmt.where(Listing.place_id.in_(select(tree.c.id)))
    if p.q:
        stmt = stmt.where(
            exists().where(
                ListingTranslation.listing_id == Listing.id,
                ListingTranslation.search_tsv.op("@@")(func.plainto_tsquery("simple", p.q)),
            )
        )
    # Geographic filters use the public point only, so an owner's hidden pin cannot be found.
    if p.min_lng is not None:
        envelope = func.ST_MakeEnvelope(p.min_lng, p.min_lat, p.max_lng, p.max_lat, 4326)
        stmt = stmt.where(func.ST_Intersects(Listing.public_location, cast(envelope, Geography)))
    if p.near_lat is not None:
        centre = cast(func.ST_SetSRID(func.ST_MakePoint(p.near_lng, p.near_lat), 4326), Geography)
        stmt = stmt.where(func.ST_DWithin(Listing.public_location, centre, p.radius_m))
    return stmt


def _sorted(stmt: Select[Any], p: SearchParams) -> Select[Any]:
    if p.sort == "newest":
        sort_col, descending = Listing.published_at, True
    else:
        sort_col, descending = Listing.price_usd_minor, p.sort == "price_usd_desc"
        stmt = stmt.where(Listing.price_usd_minor.is_not(None))
    stmt = stmt.where(sort_col.is_not(None))
    if p.cursor:
        raw_value, raw_id = decode_cursor(p.cursor, 2)
        value: Any = datetime.fromisoformat(raw_value) if p.sort == "newest" else int(raw_value)
        key = tuple_(sort_col, Listing.id)
        after = tuple_(value, uuid.UUID(raw_id))
        stmt = stmt.where(key < after if descending else key > after)
    order = (
        (sort_col.desc(), Listing.id.desc()) if descending else (sort_col.asc(), Listing.id.asc())
    )
    return stmt.order_by(*order)


async def search_listings(session: AsyncSession, p: SearchParams) -> SearchResults:
    stmt = _sorted(apply_filters(select(Listing), p), p).limit(p.limit + 1)
    rows = list(await session.scalars(stmt))
    has_more = len(rows) > p.limit
    page = rows[: p.limit]
    covers = await media_service.cover_urls(session, get_storage(), [x.id for x in page])
    items = [
        ListingSummary.build(
            listing,
            await listing_service.get_translation(session, listing, p.locale),
            cover_url=covers.get(listing.id),
        )
        for listing in page
    ]
    next_cursor = None
    if has_more and page:
        last = page[-1]
        value = last.published_at.isoformat() if p.sort == "newest" else last.price_usd_minor
        next_cursor = encode_cursor([value, str(last.id)])
    return SearchResults(items=items, next_cursor=next_cursor)
