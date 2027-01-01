"""Background worker: consumes outbox events and runs the matching handler.

Each event is claimed with FOR UPDATE SKIP LOCKED, so several workers can run side by side.
A handler's changes and the event's `processed_at` commit together; a failure rolls the handler
back and records the attempt. After `outbox_max_attempts` the event is parked as failed."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import space_shape_api.models  # noqa: F401  (a standalone worker must load every table definition)
from space_shape_api.config import get_settings
from space_shape_api.db import get_sessionmaker
from space_shape_api.modules.media.processing import handle_media_uploaded
from space_shape_api.modules.messaging.handlers import handle_message_created
from space_shape_api.modules.saved_searches.alerts import handle_listing_published
from space_shape_api.outbox import OutboxEvent

log = logging.getLogger(__name__)

Handler = Callable[[AsyncSession, dict[str, Any]], Awaitable[None]]

HANDLERS: dict[str, Handler] = {
    "media.uploaded": handle_media_uploaded,
    "message.created": handle_message_created,
    "listing.published": handle_listing_published,
}


async def _record_failure(event_id: int, error: Exception) -> None:
    settings = get_settings()
    async with get_sessionmaker()() as session:
        event = await session.get(OutboxEvent, event_id, with_for_update=True)
        if event is None:
            return
        event.attempts += 1
        event.last_error = repr(error)[:500]
        if event.attempts >= settings.outbox_max_attempts:
            event.failed_at = datetime.now(UTC)
        await session.commit()


async def run_once(handlers: dict[str, Handler] | None = None, batch_size: int = 20) -> int:
    handlers = HANDLERS if handlers is None else handlers
    seen: set[int] = set()
    handled = 0
    while handled < batch_size:
        async with get_sessionmaker()() as session:
            event = await session.scalar(
                select(OutboxEvent)
                .where(
                    OutboxEvent.processed_at.is_(None),
                    OutboxEvent.failed_at.is_(None),
                    OutboxEvent.topic.in_(list(handlers)),
                    OutboxEvent.id.not_in(seen or {0}),
                )
                .order_by(OutboxEvent.id)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            if event is None:
                break
            event_id, topic, payload = event.id, event.topic, dict(event.payload)
            seen.add(event_id)
            try:
                await handlers[topic](session, payload)
                event.processed_at = datetime.now(UTC)
                await session.commit()
            except Exception as error:  # noqa: BLE001 - any handler failure is recorded and retried
                await session.rollback()
                log.warning("outbox event %s (%s) failed: %r", event_id, topic, error)
                await _record_failure(event_id, error)
        handled += 1
    return handled


async def run_forever(interval_seconds: float = 2.0) -> None:
    log.info("worker started")
    while True:
        if await run_once() == 0:
            await asyncio.sleep(interval_seconds)
