import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.db import get_session
from space_shape_api.modules.identity.deps import current_profile
from space_shape_api.modules.identity.models import Profile
from space_shape_api.modules.listings import service
from space_shape_api.modules.listings.models import Listing
from space_shape_api.modules.listings.schemas import (
    ListingCreate,
    ListingOut,
    ListingSummary,
    ListingUpdate,
    Locale,
    StatusChange,
)
from space_shape_api.modules.media import service as media_service
from space_shape_api.modules.media.storage import get_storage
from space_shape_api.modules.tours import service as tour_service
from space_shape_api.security import Principal, get_optional_principal

router = APIRouter(prefix="/listings", tags=["listings"])


async def _out(
    session: AsyncSession, listing: Listing, *, manager: bool, locale: str | None = None
) -> ListingOut:
    translation = await service.get_translation(session, listing, locale)
    media = await media_service.list_media(session, listing, get_storage(), manager=manager)
    tours = await tour_service.list_tours(session, listing.id)
    return ListingOut.build(listing, translation, exact=manager, media=media, tours=tours)


@router.post("", response_model=ListingOut, status_code=201)
async def create_listing(
    data: ListingCreate,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> ListingOut:
    listing = await service.create_listing(session, profile, data)
    await session.commit()
    return await _out(session, listing, manager=True)


@router.get("/mine", response_model=list[ListingSummary])
async def my_listings(
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> list[ListingSummary]:
    rows = await session.scalars(
        select(Listing)
        .where(Listing.owner_id == profile.id)
        .order_by(Listing.updated_at.desc(), Listing.id)
        .limit(limit)
    )
    listings = list(rows)
    covers = await media_service.cover_urls(session, get_storage(), [x.id for x in listings])
    result = []
    for listing in listings:
        translation = await service.get_translation(session, listing)
        result.append(
            ListingSummary.build(listing, translation, exact=True, cover_url=covers.get(listing.id))
        )
    return result


@router.get("/{listing_id}", response_model=ListingOut)
async def get_listing(
    listing_id: uuid.UUID,
    locale: Locale | None = None,
    principal: Principal | None = Depends(get_optional_principal),
    session: AsyncSession = Depends(get_session),
) -> ListingOut:
    listing, manager = await service.load_for_viewer(
        session, listing_id, principal.user_id if principal else None
    )
    return await _out(session, listing, manager=manager, locale=locale)


@router.patch("/{listing_id}", response_model=ListingOut)
async def update_listing(
    listing_id: uuid.UUID,
    data: ListingUpdate,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> ListingOut:
    listing = await service.load_managed(session, listing_id, profile)
    await service.update_listing(session, listing, data)
    await session.commit()
    return await _out(session, listing, manager=True)


@router.delete("/{listing_id}", status_code=204)
async def delete_draft(
    listing_id: uuid.UUID,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> Response:
    listing = await service.load_managed(session, listing_id, profile)
    await service.delete_draft(session, listing)
    await session.commit()
    return Response(status_code=204)


@router.post("/{listing_id}/submit", response_model=ListingOut)
async def submit_listing(
    listing_id: uuid.UUID,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> ListingOut:
    listing = await service.load_managed(session, listing_id, profile)
    await service.submit_listing(session, profile, listing)
    await session.commit()
    return await _out(session, listing, manager=True)


@router.post("/{listing_id}/status", response_model=ListingOut)
async def change_status(
    listing_id: uuid.UUID,
    data: StatusChange,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> ListingOut:
    listing = await service.load_managed(session, listing_id, profile)
    await service.owner_change_status(session, profile, listing, data.to, data.reason)
    await session.commit()
    return await _out(session, listing, manager=True)
