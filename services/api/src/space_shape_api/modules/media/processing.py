"""Turns an uploaded original into safe public files. Runs in the worker, not the API."""

import asyncio
import hashlib
import tempfile
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import cast, func, select
from sqlalchemy.dialects.postgresql import BIT
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.config import Settings, get_settings
from space_shape_api.modules.media import imaging, video
from space_shape_api.modules.media.models import ListingMedia
from space_shape_api.modules.media.storage import ObjectStorage, get_storage
from space_shape_api.outbox import emit


def _reject(session: AsyncSession, media: ListingMedia, reason: str) -> None:
    media.status = "rejected"
    media.rejection_reason = reason
    emit(
        session,
        "media.rejected",
        {"media_id": str(media.id), "listing_id": str(media.listing_id), "reason": reason},
    )


async def _already_in_listing(session: AsyncSession, media: ListingMedia, sha256: str) -> bool:
    count = await session.scalar(
        select(func.count())
        .select_from(ListingMedia)
        .where(
            ListingMedia.listing_id == media.listing_id,
            ListingMedia.kind == media.kind,
            ListingMedia.id != media.id,
            ListingMedia.sha256 == sha256,
            ListingMedia.status == "ready",
        )
    )
    return bool(count)


async def _similar_elsewhere(
    session: AsyncSession, media: ListingMedia, phash: int, settings: Settings
) -> list[str]:
    distance = func.bit_count(cast(ListingMedia.phash.op("#")(phash), BIT(64)))
    rows = await session.execute(
        select(ListingMedia.listing_id)
        .where(
            ListingMedia.listing_id != media.listing_id,
            ListingMedia.kind == media.kind,
            ListingMedia.status == "ready",
            ListingMedia.phash.is_not(None),
            distance <= settings.phash_max_distance,
        )
        .distinct()
        .limit(5)
    )
    return [str(listing_id) for listing_id in rows.scalars()]


def _variant_key(media: ListingMedia, name: str, extension: str) -> str:
    return f"public/listings/{media.listing_id}/{media.id}/{name}.{extension}"


async def _process_image(
    session: AsyncSession, media: ListingMedia, settings: Settings, storage: ObjectStorage
) -> None:
    original = await storage.get(media.original_key)
    try:
        if media.kind == "panorama":
            result = await asyncio.to_thread(
                imaging.process_panorama,
                original,
                media.content_type,
                max_pixels=settings.panorama_max_pixels,
                variants=settings.panorama_variants,
                aspect_tolerance=settings.panorama_aspect_tolerance,
            )
        else:
            result = await asyncio.to_thread(
                imaging.process,
                original,
                media.content_type,
                max_pixels=settings.media_max_pixels,
                variants=settings.media_variants,
            )
    except imaging.ImageRejected as rejected:
        _reject(session, media, rejected.reason)
        return

    if await _already_in_listing(session, media, result.sha256):
        _reject(session, media, "duplicate_in_listing")
        return

    stored: dict[str, Any] = {}
    for variant in result.variants:
        key = _variant_key(media, variant.name, "webp")
        await storage.put(key, variant.data, "image/webp")
        stored[variant.name] = {
            "key": key,
            "width": variant.width,
            "height": variant.height,
            "content_type": "image/webp",
        }

    # Near-duplicates on other listings are flagged for review, never rejected automatically.
    similar = await _similar_elsewhere(session, media, result.phash, settings)
    media.variants = stored
    media.width, media.height = result.width, result.height
    media.sha256, media.phash = result.sha256, result.phash
    if similar:
        media.flags = {**(media.flags or {}), "duplicate_of_listings": similar}
        emit(
            session,
            "media.duplicate_suspected",
            {"media_id": str(media.id), "listing_ids": similar},
        )


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


async def _process_video(
    session: AsyncSession, media: ListingMedia, settings: Settings, storage: ObjectStorage
) -> None:
    with tempfile.TemporaryDirectory(prefix="space-video-") as scratch:
        work = Path(scratch)
        source = work / "source"
        await storage.download_to(media.original_key, source)
        try:
            result = await asyncio.to_thread(
                video.process_video,
                source,
                work,
                max_seconds=settings.video_max_seconds,
                max_dimension=settings.video_max_dimension,
                heights=settings.video_renditions,
                timeout=settings.video_timeout_seconds,
            )
            poster = await asyncio.to_thread(
                imaging.process,
                result.poster_jpeg,
                "image/jpeg",
                max_pixels=settings.media_max_pixels,
                variants=settings.media_variants,
            )
        except (video.VideoRejected, imaging.ImageRejected) as rejected:
            _reject(session, media, rejected.reason)
            return

        sha256 = await asyncio.to_thread(_sha256_file, source)
        if await _already_in_listing(session, media, sha256):
            _reject(session, media, "duplicate_in_listing")
            return

        stored: dict[str, Any] = {}
        for rendition in result.renditions:
            key = _variant_key(media, rendition.name, "mp4")
            await storage.put_file(key, rendition.path, "video/mp4")
            stored[rendition.name] = {
                "key": key,
                "width": rendition.width,
                "height": rendition.height,
                "content_type": "video/mp4",
            }
        for image in poster.variants:
            key = _variant_key(media, f"poster_{image.name}", "webp")
            await storage.put(key, image.data, "image/webp")
            stored[f"poster_{image.name}"] = {
                "key": key,
                "width": image.width,
                "height": image.height,
                "content_type": "image/webp",
            }

    media.variants = stored
    media.width, media.height = result.width, result.height
    media.duration_seconds = Decimal(str(round(result.duration, 2)))
    media.sha256 = sha256


async def handle_media_uploaded(session: AsyncSession, payload: dict[str, Any]) -> None:
    media = await session.get(ListingMedia, uuid.UUID(payload["media_id"]), with_for_update=True)
    if media is None or media.status not in ("uploaded", "processing"):
        return  # deleted, rejected or already done: nothing to do, which makes retries safe
    settings, storage = get_settings(), get_storage()
    media.status = "processing"
    if media.kind == "video":
        await _process_video(session, media, settings, storage)
    else:
        await _process_image(session, media, settings, storage)
    if media.status == "rejected":
        return
    media.rejection_reason = None
    media.status = "ready"
    emit(
        session,
        "media.ready",
        {"media_id": str(media.id), "listing_id": str(media.listing_id), "kind": media.kind},
    )
