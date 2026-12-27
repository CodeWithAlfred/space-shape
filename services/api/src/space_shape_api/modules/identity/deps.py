from fastapi import Depends
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.db import get_session
from space_shape_api.errors import AppError
from space_shape_api.modules.identity.models import Profile
from space_shape_api.security import Principal, get_principal


async def current_profile(
    principal: Principal = Depends(get_principal),
    session: AsyncSession = Depends(get_session),
) -> Profile:
    """The signed-in person's profile, created on first use."""
    profile = await session.get(Profile, principal.user_id)
    if profile is None:
        await session.execute(insert(Profile).values(id=principal.user_id).on_conflict_do_nothing())
        await session.commit()
        profile = await session.get(Profile, principal.user_id)
    assert profile is not None
    return profile


async def staff_profile(profile: Profile = Depends(current_profile)) -> Profile:
    if not profile.is_staff:
        raise AppError(403, "forbidden", "You do not have access to this.")
    return profile
