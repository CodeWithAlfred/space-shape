import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.db import get_session
from space_shape_api.errors import AppError
from space_shape_api.modules.identity.deps import staff_profile
from space_shape_api.modules.identity.models import Profile
from space_shape_api.modules.listings import service
from space_shape_api.modules.listings.models import Listing
from space_shape_api.modules.listings.schemas import ListingOut, ListingSummary, StaffDecision

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/listings", response_model=list[ListingSummary])
async def review_queue(
    status: Annotated[str, Query(pattern="^(in_review|draft|active|removed)$")] = "in_review",
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    _: Profile = Depends(staff_profile),
    session: AsyncSession = Depends(get_session),
) -> list[ListingSummary]:
    rows = await session.scalars(
        select(Listing)
        .where(Listing.status == status)
        .order_by(Listing.updated_at, Listing.id)
        .limit(limit)
    )
    result = []
    for listing in rows:
        translation = await service.get_translation(session, listing)
        result.append(ListingSummary.build(listing, translation, exact=False))
    return result


@router.post("/listings/{listing_id}/decision", response_model=ListingOut)
async def decide(
    listing_id: uuid.UUID,
    data: StaffDecision,
    staff: Profile = Depends(staff_profile),
    session: AsyncSession = Depends(get_session),
) -> ListingOut:
    listing = await session.get(Listing, listing_id)
    if listing is None:
        raise AppError(404, "listing_not_found", "Listing not found.")
    await service.staff_decide(session, staff, listing, data.decision, data.reason)
    await session.commit()
    translation = await service.get_translation(session, listing)
    return ListingOut.build(listing, translation, exact=False)
