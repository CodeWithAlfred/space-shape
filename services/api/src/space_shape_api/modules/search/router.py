from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.db import get_session
from space_shape_api.modules.search import service
from space_shape_api.modules.search.schemas import SearchParams, SearchResults

router = APIRouter(prefix="/search", tags=["search"])


@router.get("/listings", response_model=SearchResults)
async def search_listings(
    params: Annotated[SearchParams, Query()], session: AsyncSession = Depends(get_session)
) -> SearchResults:
    return await service.search_listings(session, params)
