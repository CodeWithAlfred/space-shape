import uuid
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.modules.notifications.models import Notification


async def add(
    session: AsyncSession, user_id: uuid.UUID, kind: str, payload: dict[str, Any]
) -> None:
    session.add(Notification(user_id=user_id, kind=kind, payload=payload))


async def notify_new_message(
    session: AsyncSession,
    user_id: uuid.UUID,
    *,
    conversation_id: uuid.UUID,
    message_id: int,
    sender_id: uuid.UUID,
    sender_name: str | None,
    body: str,
) -> None:
    """One notification per conversation: later messages replace it and raise the count."""
    existing = await session.scalar(
        select(Notification).where(
            Notification.user_id == user_id,
            Notification.kind == "message.new",
            Notification.read_at.is_(None),
            Notification.payload["conversation_id"].astext == str(conversation_id),
        )
    )
    count = 1
    if existing is not None:
        count = int(existing.payload.get("count", 1)) + 1
        await session.delete(existing)
    await add(
        session,
        user_id,
        "message.new",
        {
            "conversation_id": str(conversation_id),
            "message_id": message_id,
            "sender_id": str(sender_id),
            "sender_name": sender_name,
            "preview": body[:120],
            "count": count,
        },
    )


async def unread_count(session: AsyncSession, user_id: uuid.UUID) -> int:
    return (
        await session.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user_id, Notification.read_at.is_(None))
        )
    ) or 0


async def mark_read(
    session: AsyncSession, user_id: uuid.UUID, *, ids: list[int] | None, everything: bool
) -> None:
    stmt = (
        update(Notification)
        .where(Notification.user_id == user_id, Notification.read_at.is_(None))
        .values(read_at=func.now())
    )
    if not everything:
        stmt = stmt.where(Notification.id.in_(ids or []))
    await session.execute(stmt)
