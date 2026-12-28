import uuid

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.db import get_session
from space_shape_api.modules.identity.deps import current_profile
from space_shape_api.modules.identity.models import Profile
from space_shape_api.modules.listings import service as listing_service
from space_shape_api.modules.media import service
from space_shape_api.modules.media.schemas import (
    HotspotsUpdate,
    MediaOut,
    MediaUpdate,
    OrderUpdate,
    PresignedOut,
    UploadRequest,
    UploadResponse,
    UploadSlot,
)
from space_shape_api.modules.media.storage import ObjectStorage, get_storage
from space_shape_api.security import Principal, get_optional_principal

router = APIRouter(prefix="/listings/{listing_id}/media", tags=["media"])


def storage_dep() -> ObjectStorage:
    return get_storage()


@router.post("/uploads", response_model=UploadResponse, status_code=201)
async def request_uploads(
    listing_id: uuid.UUID,
    data: UploadRequest,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
    storage: ObjectStorage = Depends(storage_dep),
) -> UploadResponse:
    listing = await listing_service.load_managed(session, listing_id, profile)
    slots = await service.request_uploads(session, listing, data.files, storage)
    await session.commit()
    return UploadResponse(
        items=[
            UploadSlot(
                media_id=media.id,
                upload=PresignedOut(
                    url=up.url, method=up.method, headers=up.headers, expires_at=up.expires_at
                ),
            )
            for media, up in slots
        ]
    )


@router.post("/{media_id}/complete", response_model=MediaOut)
async def complete_upload(
    listing_id: uuid.UUID,
    media_id: uuid.UUID,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
    storage: ObjectStorage = Depends(storage_dep),
) -> MediaOut:
    listing = await listing_service.load_managed(session, listing_id, profile)
    media = await service.complete_upload(session, listing, media_id, storage)
    await session.commit()
    return service.media_out(media, storage, manager=True)


@router.get("", response_model=list[MediaOut])
async def list_media(
    listing_id: uuid.UUID,
    principal: Principal | None = Depends(get_optional_principal),
    session: AsyncSession = Depends(get_session),
    storage: ObjectStorage = Depends(storage_dep),
) -> list[MediaOut]:
    listing, manager = await listing_service.load_for_viewer(
        session, listing_id, principal.user_id if principal else None
    )
    return await service.list_media(session, listing, storage, manager=manager)


@router.put("/order", status_code=204)
async def reorder_images(
    listing_id: uuid.UUID,
    data: OrderUpdate,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> Response:
    listing = await listing_service.load_managed(session, listing_id, profile)
    await service.reorder(session, listing, data.ids)
    await session.commit()
    return Response(status_code=204)


@router.patch("/{media_id}", response_model=MediaOut)
async def update_details(
    listing_id: uuid.UUID,
    media_id: uuid.UUID,
    data: MediaUpdate,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
    storage: ObjectStorage = Depends(storage_dep),
) -> MediaOut:
    listing = await listing_service.load_managed(session, listing_id, profile)
    media = await service.update_details(session, listing, media_id, data)
    await session.commit()
    return service.media_out(media, storage, manager=True)


@router.put("/{media_id}/hotspots", response_model=MediaOut)
async def set_hotspots(
    listing_id: uuid.UUID,
    media_id: uuid.UUID,
    data: HotspotsUpdate,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
    storage: ObjectStorage = Depends(storage_dep),
) -> MediaOut:
    listing = await listing_service.load_managed(session, listing_id, profile)
    media = await service.set_hotspots(session, listing, media_id, data.hotspots)
    await session.commit()
    return service.media_out(media, storage, manager=True)


@router.delete("/{media_id}", status_code=204)
async def delete_media(
    listing_id: uuid.UUID,
    media_id: uuid.UUID,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
    storage: ObjectStorage = Depends(storage_dep),
) -> Response:
    listing = await listing_service.load_managed(session, listing_id, profile)
    await service.delete_media(session, listing, media_id, storage)
    await session.commit()
    return Response(status_code=204)
