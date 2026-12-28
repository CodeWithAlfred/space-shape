import uuid
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.config import get_settings
from space_shape_api.errors import AppError
from space_shape_api.modules.listings.lifecycle import EDITABLE, Status
from space_shape_api.modules.listings.models import Listing
from space_shape_api.modules.media.models import ListingMedia
from space_shape_api.modules.media.schemas import (
    Hotspot,
    MediaOut,
    MediaUpdate,
    MediaVariantOut,
    UploadFile,
)
from space_shape_api.modules.media.storage import ObjectStorage, PresignedUpload
from space_shape_api.outbox import emit


def _not_found() -> AppError:
    return AppError(404, "media_not_found", "File not found.")


def _clean_filename(name: str) -> str:
    return "".join(ch for ch in Path(name).name if ch.isprintable())[:200] or "file"


async def get_media(session: AsyncSession, listing: Listing, media_id: uuid.UUID) -> ListingMedia:
    media = await session.get(ListingMedia, media_id)
    if media is None or media.listing_id != listing.id:
        raise _not_found()
    return media


async def request_uploads(
    session: AsyncSession, listing: Listing, files: list[UploadFile], storage: ObjectStorage
) -> list[tuple[ListingMedia, PresignedUpload]]:
    settings = get_settings()
    if Status(listing.status) not in EDITABLE:
        raise AppError(409, "listing_not_editable", "Files cannot be added right now.")
    for item in files:
        if item.content_type not in settings.media_allowed_types.get(item.kind, []):
            raise AppError(
                422,
                "unsupported_file_type",
                f"{item.content_type} is not accepted for {item.kind}.",
            )
        if item.size_bytes > settings.media_max_bytes[item.kind]:
            raise AppError(422, "file_too_large", "That file is larger than the allowed size.")

    rows = await session.execute(
        select(ListingMedia.kind, func.count())
        .where(ListingMedia.listing_id == listing.id, ListingMedia.status != "rejected")
        .group_by(ListingMedia.kind)
    )
    counts = {kind: count for kind, count in rows.all()}
    for kind in {f.kind for f in files}:
        asked = sum(1 for f in files if f.kind == kind)
        if counts.get(kind, 0) + asked > settings.media_max_per_kind[kind]:
            raise AppError(422, "too_many_files", f"This listing has reached its {kind} limit.")
    top: int = (
        await session.scalar(
            select(func.coalesce(func.max(ListingMedia.position), -1)).where(
                ListingMedia.listing_id == listing.id
            )
        )
    ) or -1

    slots: list[tuple[ListingMedia, PresignedUpload]] = []
    for offset, item in enumerate(files, start=1):
        media_id = uuid.uuid4()
        key = f"private/originals/{listing.id}/{media_id}"  # server-chosen, never from the client
        media = ListingMedia(
            id=media_id,
            listing_id=listing.id,
            kind=item.kind,
            status="pending",
            position=top + offset,  # top is -1 when the listing has no files yet
            filename=_clean_filename(item.filename),
            original_key=key,
            content_type=item.content_type,
            size_bytes=item.size_bytes,
        )
        session.add(media)
        upload = await storage.presign_put(
            key, item.content_type, item.size_bytes, settings.upload_url_ttl_seconds
        )
        slots.append((media, upload))
    await session.flush()
    return slots


async def complete_upload(
    session: AsyncSession, listing: Listing, media_id: uuid.UUID, storage: ObjectStorage
) -> ListingMedia:
    media = await get_media(session, listing, media_id)
    if media.status != "pending":
        return media  # completing twice is harmless
    info = await storage.head(media.original_key)
    if info is None:
        raise AppError(409, "upload_missing", "The file has not been uploaded yet.")
    wrong_type = info.content_type is not None and info.content_type != media.content_type
    if info.size != media.size_bytes or wrong_type:
        await storage.delete(media.original_key)
        media.status, media.rejection_reason = "rejected", "upload_mismatch"
    else:
        media.status = "uploaded"
        emit(session, "media.uploaded", {"media_id": str(media.id)})
    await session.flush()
    return media


def media_out(
    media: ListingMedia,
    storage: ObjectStorage,
    *,
    manager: bool,
    visible_targets: set[uuid.UUID] | None = None,
) -> MediaOut:
    variants = {
        name: MediaVariantOut(
            url=storage.public_url(v["key"]),
            width=v["width"],
            height=v["height"],
            content_type=v.get("content_type"),
        )
        for name, v in (media.variants or {}).items()
    }
    hotspots = [Hotspot(**h) for h in (media.hotspots or [])]
    if visible_targets is not None:  # the public only sees links to panoramas that are ready
        hotspots = [h for h in hotspots if h.target_media_id in visible_targets]
    return MediaOut(
        id=media.id,
        kind=media.kind,
        status=media.status,
        position=media.position,
        label=media.label,
        width=media.width,
        height=media.height,
        duration_seconds=float(media.duration_seconds)
        if media.duration_seconds is not None
        else None,
        alt_text=media.alt_text or {},
        variants=variants,
        hotspots=hotspots,
        filename=media.filename if manager else None,
        flags=(media.flags or {}) if manager else None,
        rejection_reason=media.rejection_reason if manager else None,
    )


async def list_media(
    session: AsyncSession, listing: Listing, storage: ObjectStorage, *, manager: bool
) -> list[MediaOut]:
    stmt = select(ListingMedia).where(ListingMedia.listing_id == listing.id)
    if not manager:
        stmt = stmt.where(ListingMedia.status == "ready")
    rows = list(
        await session.scalars(stmt.order_by(ListingMedia.position, ListingMedia.created_at))
    )
    ready_panoramas = {m.id for m in rows if m.kind == "panorama" and m.status == "ready"}
    return [
        media_out(m, storage, manager=manager, visible_targets=None if manager else ready_panoramas)
        for m in rows
    ]


async def cover_urls(
    session: AsyncSession, storage: ObjectStorage, listing_ids: list[uuid.UUID]
) -> dict[uuid.UUID, str]:
    """The first ready photo of each listing, for result cards."""
    if not listing_ids:
        return {}
    rows = await session.scalars(
        select(ListingMedia)
        .where(
            ListingMedia.listing_id.in_(listing_ids),
            ListingMedia.status == "ready",
            ListingMedia.kind == "photo",
        )
        .order_by(ListingMedia.listing_id, ListingMedia.position, ListingMedia.created_at)
    )
    covers: dict[uuid.UUID, str] = {}
    for media in rows:
        if media.listing_id in covers or not media.variants:
            continue
        chosen: dict[str, Any] = (
            media.variants.get("medium")
            or media.variants.get("thumb")
            or next(iter(media.variants.values()))
        )
        covers[media.listing_id] = storage.public_url(chosen["key"])
    return covers


async def update_details(
    session: AsyncSession, listing: Listing, media_id: uuid.UUID, data: MediaUpdate
) -> ListingMedia:
    media = await get_media(session, listing, media_id)
    if "alt_text" in data.model_fields_set and data.alt_text is not None:
        media.alt_text = {k: v.strip() for k, v in data.alt_text.items() if v.strip()}
    if "label" in data.model_fields_set:
        media.label = (data.label or "").strip() or None
    await session.flush()
    return media


async def set_hotspots(
    session: AsyncSession, listing: Listing, media_id: uuid.UUID, hotspots: list[Hotspot]
) -> ListingMedia:
    media = await get_media(session, listing, media_id)
    if media.kind != "panorama":
        raise AppError(422, "not_a_panorama", "Only panoramas can have hotspots.")
    if len(hotspots) > get_settings().panorama_max_hotspots:
        raise AppError(422, "too_many_hotspots", "This panorama has too many hotspots.")
    targets = {h.target_media_id for h in hotspots}
    if media.id in targets:
        raise AppError(422, "invalid_hotspot", "A hotspot cannot lead to its own panorama.")
    if targets:
        found = set(
            await session.scalars(
                select(ListingMedia.id).where(
                    ListingMedia.id.in_(targets),
                    ListingMedia.listing_id == listing.id,
                    ListingMedia.kind == "panorama",
                    ListingMedia.status != "rejected",
                )
            )
        )
        if found != targets:
            raise AppError(
                422, "invalid_hotspot", "Hotspots must lead to other panoramas of this listing."
            )
    media.hotspots = [h.model_dump(mode="json") for h in hotspots]
    await session.flush()
    return media


async def reorder(session: AsyncSession, listing: Listing, ids: list[uuid.UUID]) -> None:
    rows = list(
        await session.scalars(
            select(ListingMedia).where(
                ListingMedia.listing_id == listing.id, ListingMedia.status != "rejected"
            )
        )
    )
    by_id = {m.id: m for m in rows}
    if len(ids) != len(set(ids)) or set(ids) != set(by_id):
        raise AppError(422, "invalid_order", "List every file of this listing exactly once.")
    for position, media_id in enumerate(ids):
        by_id[media_id].position = position
    await session.flush()


async def delete_media(
    session: AsyncSession, listing: Listing, media_id: uuid.UUID, storage: ObjectStorage
) -> None:
    media = await get_media(session, listing, media_id)
    keys = [media.original_key] + [v["key"] for v in (media.variants or {}).values()]
    # Links from other panoramas to this one would dangle, so remove them.
    if media.kind == "panorama":
        others = await session.scalars(
            select(ListingMedia).where(
                ListingMedia.listing_id == listing.id, ListingMedia.kind == "panorama"
            )
        )
        for other in others:
            kept = [h for h in (other.hotspots or []) if h["target_media_id"] != str(media.id)]
            if len(kept) != len(other.hotspots or []):
                other.hotspots = kept
    await session.delete(media)
    await session.flush()
    if media.status == "ready":
        emit(session, "media.removed", {"listing_id": str(listing.id), "media_id": str(media_id)})
    for key in keys:
        await storage.delete(key)
