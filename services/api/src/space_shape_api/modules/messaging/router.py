import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.db import get_session
from space_shape_api.modules.identity.deps import current_profile
from space_shape_api.modules.identity.models import Profile
from space_shape_api.modules.messaging import service
from space_shape_api.modules.messaging.schemas import (
    BlockIn,
    BlockOut,
    ConversationPage,
    InquiryOut,
    MessageIn,
    MessageOut,
    MessagePage,
    PersonOut,
)

router = APIRouter(tags=["messaging"])


@router.post("/listings/{listing_id}/inquiries", response_model=InquiryOut, status_code=201)
async def start_inquiry(
    listing_id: uuid.UUID,
    data: MessageIn,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> InquiryOut:
    conversation, message = await service.start_inquiry(session, profile, listing_id, data.body)
    await session.commit()
    return InquiryOut(
        conversation_id=conversation.id, message=service.message_out(message, profile.id)
    )


@router.get("/conversations", response_model=ConversationPage)
async def list_conversations(
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    cursor: Annotated[str | None, Query(max_length=200)] = None,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> ConversationPage:
    return await service.list_conversations(session, profile.id, limit, cursor)


@router.get("/conversations/{conversation_id}/messages", response_model=MessagePage)
async def list_messages(
    conversation_id: uuid.UUID,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    cursor: Annotated[str | None, Query(max_length=100)] = None,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> MessagePage:
    return await service.list_messages(session, profile.id, conversation_id, limit, cursor)


@router.post(
    "/conversations/{conversation_id}/messages", response_model=MessageOut, status_code=201
)
async def send_message(
    conversation_id: uuid.UUID,
    data: MessageIn,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> MessageOut:
    message = await service.send_message(session, profile, conversation_id, data.body)
    await session.commit()
    return service.message_out(message, profile.id)


@router.post("/conversations/{conversation_id}/read", status_code=204)
async def mark_read(
    conversation_id: uuid.UUID,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> Response:
    await service.mark_read(session, profile.id, conversation_id)
    await session.commit()
    return Response(status_code=204)


@router.get("/blocks", response_model=list[BlockOut])
async def list_blocks(
    profile: Profile = Depends(current_profile), session: AsyncSession = Depends(get_session)
) -> list[BlockOut]:
    return [
        BlockOut(user=PersonOut.model_validate(user), created_at=created)
        for user, created in await service.list_blocks(session, profile.id)
    ]


@router.post("/blocks", response_model=BlockOut, status_code=201)
async def block_user(
    data: BlockIn,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> BlockOut:
    target = await service.block_user(session, profile.id, data.user_id)
    await session.commit()
    blocks = await service.list_blocks(session, profile.id)
    created = next(created for user, created in blocks if user.id == target.id)
    return BlockOut(user=PersonOut.model_validate(target), created_at=created)


@router.delete("/blocks/{user_id}", status_code=204)
async def unblock_user(
    user_id: uuid.UUID,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> Response:
    await service.unblock_user(session, profile.id, user_id)
    await session.commit()
    return Response(status_code=204)
