import uuid

from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.config import get_settings
from space_shape_api.db import get_session
from space_shape_api.errors import AppError
from space_shape_api.modules.identity.deps import current_profile
from space_shape_api.modules.identity.models import Profile
from space_shape_api.modules.reference.models import Market
from space_shape_api.modules.saved_searches.models import SavedSearch
from space_shape_api.modules.saved_searches.schemas import (
    SavedSearchCreate,
    SavedSearchOut,
    SavedSearchUpdate,
)

router = APIRouter(prefix="/saved-searches", tags=["saved searches"])
_NOT_SEARCH_FIELDS = {"cursor", "limit", "sort", "locale"}


async def _mine(session: AsyncSession, profile: Profile, search_id: uuid.UUID) -> SavedSearch:
    search = await session.get(SavedSearch, search_id)
    if search is None or search.user_id != profile.id:
        raise AppError(404, "saved_search_not_found", "Saved search not found.")
    return search


@router.get("", response_model=list[SavedSearchOut])
async def list_saved_searches(
    profile: Profile = Depends(current_profile), session: AsyncSession = Depends(get_session)
) -> list[SavedSearch]:
    rows = await session.scalars(
        select(SavedSearch)
        .where(SavedSearch.user_id == profile.id)
        .order_by(SavedSearch.created_at.desc(), SavedSearch.id)
    )
    return list(rows)


@router.post("", response_model=SavedSearchOut, status_code=201)
async def create_saved_search(
    data: SavedSearchCreate,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> SavedSearch:
    count = await session.scalar(
        select(func.count()).select_from(SavedSearch).where(SavedSearch.user_id == profile.id)
    )
    if (count or 0) >= get_settings().saved_searches_per_user:
        raise AppError(422, "too_many_saved_searches", "You have reached your saved search limit.")
    market = await session.get(Market, data.criteria.country.upper())
    if market is None or market.status == "planned":
        raise AppError(422, "unknown_market", "That country is not open yet.")
    criteria = data.criteria.model_dump(mode="json", exclude_none=True, exclude=_NOT_SEARCH_FIELDS)
    criteria["country"] = criteria["country"].upper()
    search = SavedSearch(
        user_id=profile.id, name=data.name, frequency=data.frequency, criteria=criteria
    )
    session.add(search)
    await session.commit()
    await session.refresh(search)
    return search


@router.patch("/{search_id}", response_model=SavedSearchOut)
async def update_saved_search(
    search_id: uuid.UUID,
    data: SavedSearchUpdate,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> SavedSearch:
    search = await _mine(session, profile, search_id)
    for field, value in data.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(search, field, value)
    await session.commit()
    return search


@router.delete("/{search_id}", status_code=204)
async def delete_saved_search(
    search_id: uuid.UUID,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> Response:
    await session.delete(await _mine(session, profile, search_id))
    await session.commit()
    return Response(status_code=204)
