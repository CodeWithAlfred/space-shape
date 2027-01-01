from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.db import get_session
from space_shape_api.modules.identity.deps import current_profile
from space_shape_api.modules.identity.models import Profile
from space_shape_api.modules.notifications import service
from space_shape_api.modules.notifications.models import Notification
from space_shape_api.modules.notifications.schemas import (
    MarkRead,
    NotificationOut,
    NotificationPage,
)
from space_shape_api.pagination import decode_cursor, encode_cursor

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationPage)
async def list_notifications(
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    cursor: Annotated[str | None, Query(max_length=100)] = None,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> NotificationPage:
    stmt = select(Notification).where(Notification.user_id == profile.id)
    if cursor:
        (before,) = decode_cursor(cursor, 1)
        stmt = stmt.where(Notification.id < int(before))
    rows = list(await session.scalars(stmt.order_by(Notification.id.desc()).limit(limit + 1)))
    page = rows[:limit]
    return NotificationPage(
        items=[NotificationOut.model_validate(n) for n in page],
        next_cursor=encode_cursor([page[-1].id]) if len(rows) > limit else None,
        unread_count=await service.unread_count(session, profile.id),
    )


@router.post("/read", status_code=204)
async def mark_read(
    data: MarkRead,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> Response:
    await service.mark_read(session, profile.id, ids=data.ids, everything=data.all)
    await session.commit()
    return Response(status_code=204)
