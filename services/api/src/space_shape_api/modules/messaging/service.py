import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, exists, func, or_, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.config import get_settings
from space_shape_api.errors import AppError
from space_shape_api.modules.identity.models import Profile
from space_shape_api.modules.listings import service as listing_service
from space_shape_api.modules.listings.models import Listing
from space_shape_api.modules.messaging.models import (
    Block,
    Conversation,
    ConversationParticipant,
    Message,
)
from space_shape_api.modules.messaging.schemas import (
    ConversationOut,
    ConversationPage,
    LastMessageOut,
    ListingRef,
    MessageOut,
    MessagePage,
    PersonOut,
)
from space_shape_api.outbox import emit
from space_shape_api.pagination import decode_cursor, encode_cursor


def _cannot_message() -> AppError:
    # The same answer whoever blocked whom, so a block cannot be detected by probing.
    return AppError(403, "cannot_message", "You cannot message this person.")


async def is_blocked(session: AsyncSession, a: uuid.UUID, b: uuid.UUID) -> bool:
    return bool(
        await session.scalar(
            select(
                exists().where(
                    or_(
                        and_(Block.blocker_id == a, Block.blocked_id == b),
                        and_(Block.blocker_id == b, Block.blocked_id == a),
                    )
                )
            )
        )
    )


def _message_out(message: Message, viewer_id: uuid.UUID) -> MessageOut:
    return MessageOut(
        id=message.id,
        conversation_id=message.conversation_id,
        sender_id=message.sender_id,
        body=message.body,
        created_at=message.created_at,
        mine=message.sender_id == viewer_id,
    )


async def _check_message_rate(session: AsyncSession, sender_id: uuid.UUID) -> None:
    recent = await session.scalar(
        select(func.count())
        .select_from(Message)
        .where(
            Message.sender_id == sender_id, Message.created_at > func.now() - timedelta(minutes=1)
        )
    )
    if (recent or 0) >= get_settings().messaging_messages_per_minute:
        raise AppError(429, "rate_limited", "You are sending messages too fast. Try again shortly.")


async def _add_message(
    session: AsyncSession, conversation: Conversation, sender: Profile, body: str
) -> Message:
    settings = get_settings()
    if len(body) > settings.message_max_length:
        raise AppError(422, "message_too_long", "That message is too long.")
    await _check_message_rate(session, sender.id)
    message = Message(conversation_id=conversation.id, sender_id=sender.id, body=body)
    session.add(message)
    await session.flush()
    conversation.last_message_at = message.created_at
    await session.execute(
        ConversationParticipant.__table__.update()
        .where(
            ConversationParticipant.conversation_id == conversation.id,
            ConversationParticipant.user_id == sender.id,
        )
        .values(last_read_at=message.created_at)
    )
    emit(session, "message.created", {"message_id": message.id})
    return message


async def start_inquiry(
    session: AsyncSession, sender: Profile, listing_id: uuid.UUID, body: str
) -> tuple[Conversation, Message]:
    listing, manager = await listing_service.load_for_viewer(session, listing_id, sender.id)
    if manager:
        raise AppError(422, "own_listing", "You cannot send an inquiry about your own listing.")
    recipient_id = listing.owner_id
    if await is_blocked(session, sender.id, recipient_id):
        raise _cannot_message()

    conversation = await session.scalar(
        select(Conversation).where(
            Conversation.listing_id == listing.id, Conversation.created_by == sender.id
        )
    )
    if conversation is None:
        started = await session.scalar(
            select(func.count())
            .select_from(Conversation)
            .where(
                Conversation.created_by == sender.id,
                Conversation.created_at > func.now() - timedelta(days=1),
            )
        )
        if (started or 0) >= get_settings().messaging_new_conversations_per_day:
            raise AppError(429, "rate_limited", "You have started too many conversations today.")
        conversation = Conversation(listing_id=listing.id, created_by=sender.id)
        session.add(conversation)
        await session.flush()
        session.add_all(
            [
                ConversationParticipant(conversation_id=conversation.id, user_id=sender.id),
                ConversationParticipant(conversation_id=conversation.id, user_id=recipient_id),
            ]
        )
    message = await _add_message(session, conversation, sender, body)
    return conversation, message


async def _participant_conversation(
    session: AsyncSession, user_id: uuid.UUID, conversation_id: uuid.UUID
) -> Conversation:
    conversation = await session.scalar(
        select(Conversation)
        .join(ConversationParticipant, ConversationParticipant.conversation_id == Conversation.id)
        .where(Conversation.id == conversation_id, ConversationParticipant.user_id == user_id)
    )
    if conversation is None:
        raise AppError(404, "conversation_not_found", "Conversation not found.")
    return conversation


async def send_message(
    session: AsyncSession, sender: Profile, conversation_id: uuid.UUID, body: str
) -> Message:
    conversation = await _participant_conversation(session, sender.id, conversation_id)
    others = await session.scalars(
        select(ConversationParticipant.user_id).where(
            ConversationParticipant.conversation_id == conversation.id,
            ConversationParticipant.user_id != sender.id,
        )
    )
    for other_id in others:
        if await is_blocked(session, sender.id, other_id):
            raise _cannot_message()
    return await _add_message(session, conversation, sender, body)


async def list_conversations(
    session: AsyncSession, me: uuid.UUID, limit: int, cursor: str | None
) -> ConversationPage:
    stmt = (
        select(Conversation)
        .join(ConversationParticipant, ConversationParticipant.conversation_id == Conversation.id)
        .where(ConversationParticipant.user_id == me)
    )
    if cursor:
        raw_time, raw_id = decode_cursor(cursor, 2)
        stmt = stmt.where(
            tuple_(Conversation.last_message_at, Conversation.id)
            < tuple_(datetime.fromisoformat(raw_time), uuid.UUID(raw_id))
        )
    rows = list(
        await session.scalars(
            stmt.order_by(Conversation.last_message_at.desc(), Conversation.id.desc()).limit(
                limit + 1
            )
        )
    )
    page = rows[:limit]
    ids = [c.id for c in page]

    newest = (
        select(func.max(Message.id))
        .where(Message.conversation_id.in_(ids))
        .group_by(Message.conversation_id)
    )
    last = {
        m.conversation_id: m
        for m in await session.scalars(select(Message).where(Message.id.in_(newest)))
    }
    unread = dict(
        (
            await session.execute(
                select(Message.conversation_id, func.count())
                .join(
                    ConversationParticipant,
                    and_(
                        ConversationParticipant.conversation_id == Message.conversation_id,
                        ConversationParticipant.user_id == me,
                    ),
                )
                .where(
                    Message.conversation_id.in_(ids),
                    Message.sender_id != me,
                    or_(
                        ConversationParticipant.last_read_at.is_(None),
                        Message.created_at > ConversationParticipant.last_read_at,
                    ),
                )
                .group_by(Message.conversation_id)
            )
        ).all()
    )
    others = {
        cid: profile
        for cid, profile in (
            await session.execute(
                select(ConversationParticipant.conversation_id, Profile)
                .join(Profile, Profile.id == ConversationParticipant.user_id)
                .where(
                    ConversationParticipant.conversation_id.in_(ids),
                    ConversationParticipant.user_id != me,
                )
            )
        ).all()
    }
    listing_ids = [c.listing_id for c in page if c.listing_id]
    listings = {
        x.id: x for x in await session.scalars(select(Listing).where(Listing.id.in_(listing_ids)))
    }

    items: list[ConversationOut] = []
    for conversation in page:
        listing_ref = None
        listing = listings.get(conversation.listing_id) if conversation.listing_id else None
        if listing is not None:
            translation = await listing_service.get_translation(session, listing)
            listing_ref = ListingRef(
                id=listing.id, slug=listing.slug, title=translation.title if translation else ""
            )
        message = last.get(conversation.id)
        items.append(
            ConversationOut(
                id=conversation.id,
                listing=listing_ref,
                other=PersonOut.model_validate(others[conversation.id])
                if conversation.id in others
                else None,
                last_message=LastMessageOut(
                    id=message.id,
                    sender_id=message.sender_id,
                    preview=message.body[:120],
                    created_at=message.created_at,
                    mine=message.sender_id == me,
                )
                if message
                else None,
                unread_count=unread.get(conversation.id, 0),
                last_message_at=conversation.last_message_at,
            )
        )
    next_cursor = None
    if len(rows) > limit:
        tail = page[-1]
        next_cursor = encode_cursor([tail.last_message_at.isoformat(), str(tail.id)])
    return ConversationPage(items=items, next_cursor=next_cursor)


async def list_messages(
    session: AsyncSession, me: uuid.UUID, conversation_id: uuid.UUID, limit: int, cursor: str | None
) -> MessagePage:
    await _participant_conversation(session, me, conversation_id)
    stmt = select(Message).where(Message.conversation_id == conversation_id)
    if cursor:
        (before,) = decode_cursor(cursor, 1)
        stmt = stmt.where(Message.id < int(before))
    rows = list(await session.scalars(stmt.order_by(Message.id.desc()).limit(limit + 1)))
    page = rows[:limit]
    return MessagePage(
        items=[_message_out(m, me) for m in page],
        next_cursor=encode_cursor([page[-1].id]) if len(rows) > limit else None,
    )


def message_out(message: Message, viewer_id: uuid.UUID) -> MessageOut:
    return _message_out(message, viewer_id)


async def mark_read(session: AsyncSession, me: uuid.UUID, conversation_id: uuid.UUID) -> None:
    await _participant_conversation(session, me, conversation_id)
    await session.execute(
        ConversationParticipant.__table__.update()
        .where(
            ConversationParticipant.conversation_id == conversation_id,
            ConversationParticipant.user_id == me,
        )
        .values(last_read_at=datetime.now(UTC))
    )


async def block_user(session: AsyncSession, me: uuid.UUID, target_id: uuid.UUID) -> Profile:
    if target_id == me:
        raise AppError(422, "cannot_block_self", "You cannot block yourself.")
    target = await session.get(Profile, target_id)
    if target is None:
        raise AppError(404, "user_not_found", "User not found.")
    await session.execute(
        insert(Block).values(blocker_id=me, blocked_id=target_id).on_conflict_do_nothing()
    )
    return target


async def unblock_user(session: AsyncSession, me: uuid.UUID, target_id: uuid.UUID) -> None:
    await session.execute(
        Block.__table__.delete().where(Block.blocker_id == me, Block.blocked_id == target_id)
    )


async def list_blocks(session: AsyncSession, me: uuid.UUID) -> list[tuple[Profile, datetime]]:
    rows = await session.execute(
        select(Profile, Block.created_at)
        .join(Block, Block.blocked_id == Profile.id)
        .where(Block.blocker_id == me)
        .order_by(Block.created_at.desc())
    )
    return [(profile, created) for profile, created in rows.all()]
