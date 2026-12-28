import uuid

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.db import get_session
from space_shape_api.modules.identity.deps import current_profile
from space_shape_api.modules.identity.models import Profile
from space_shape_api.modules.listings import service as listing_service
from space_shape_api.modules.tours import service
from space_shape_api.modules.tours.models import TourProvider
from space_shape_api.modules.tours.schemas import ProviderOut, TourCreate, TourOut
from space_shape_api.security import Principal, get_optional_principal

router = APIRouter(tags=["tours"])


@router.get("/tour-providers", response_model=list[ProviderOut])
async def list_providers(session: AsyncSession = Depends(get_session)) -> list[TourProvider]:
    """Web and mobile apps build their embed allowlist (CSP frame-src) from this list."""
    return await service.enabled_providers(session)


@router.get("/listings/{listing_id}/tours", response_model=list[TourOut])
async def list_tours(
    listing_id: uuid.UUID,
    principal: Principal | None = Depends(get_optional_principal),
    session: AsyncSession = Depends(get_session),
) -> list[TourOut]:
    listing, _ = await listing_service.load_for_viewer(
        session, listing_id, principal.user_id if principal else None
    )
    return await service.list_tours(session, listing.id)


@router.post("/listings/{listing_id}/tours", response_model=TourOut, status_code=201)
async def add_tour(
    listing_id: uuid.UUID,
    data: TourCreate,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> TourOut:
    listing = await listing_service.load_managed(session, listing_id, profile)
    tour = await service.add_tour(session, listing, profile.id, data)
    await session.commit()
    return service.tour_out(tour)


@router.delete("/listings/{listing_id}/tours/{tour_id}", status_code=204)
async def remove_tour(
    listing_id: uuid.UUID,
    tour_id: uuid.UUID,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> Response:
    listing = await listing_service.load_managed(session, listing_id, profile)
    await service.remove_tour(session, listing, tour_id)
    await session.commit()
    return Response(status_code=204)
