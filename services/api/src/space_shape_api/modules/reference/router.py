import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.db import get_session
from space_shape_api.errors import AppError
from space_shape_api.modules.reference.models import Market, Place
from space_shape_api.modules.reference.schemas import MarketOut, PlaceOut

router = APIRouter(tags=["reference"])


@router.get("/markets", response_model=list[MarketOut])
async def list_markets(session: AsyncSession = Depends(get_session)) -> list[Market]:
    rows = await session.scalars(
        select(Market).where(Market.status != "planned").order_by(Market.country_code)
    )
    return list(rows)


@router.get("/markets/{country_code}", response_model=MarketOut)
async def get_market(country_code: str, session: AsyncSession = Depends(get_session)) -> Market:
    market = await session.get(Market, country_code.upper())
    if market is None or market.status == "planned":
        raise AppError(404, "market_not_found", "This market is not available.")
    return market


@router.get("/places", response_model=list[PlaceOut])
async def list_places(
    country: Annotated[str, Query(pattern="^[A-Za-z]{2}$")],
    parent_id: uuid.UUID | None = None,
    kind: Annotated[str | None, Query(max_length=40)] = None,
    q: Annotated[str | None, Query(min_length=1, max_length=60)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    session: AsyncSession = Depends(get_session),
) -> list[Place]:
    stmt = select(Place).where(Place.country_code == country.upper())
    if parent_id is not None:
        stmt = stmt.where(Place.parent_id == parent_id)
    if kind:
        stmt = stmt.where(Place.kind == kind)
    if q:
        stmt = stmt.where(Place.slug.ilike(q.lower().replace("%", "") + "%"))
    return list(await session.scalars(stmt.order_by(Place.slug).limit(limit)))


@router.get("/places/{place_id}", response_model=PlaceOut)
async def get_place(place_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> Place:
    place = await session.get(Place, place_id)
    if place is None:
        raise AppError(404, "place_not_found", "Place not found.")
    return place
