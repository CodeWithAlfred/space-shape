from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.modules.identity.models import Profile
from space_shape_api.modules.messaging.models import ConversationParticipant, Message
from space_shape_api.modules.messaging.service import is_blocked
from space_shape_api.modules.notifications import service as notifications


async def handle_message_created(session: AsyncSession, payload: dict[str, Any]) -> None:
    """Tell the other people in the conversation, unless they have blocked the sender."""
    message = await session.get(Message, int(payload["message_id"]))
    if message is None:
        return
    sender = await session.get(Profile, message.sender_id)
    recipients = await session.scalars(
        select(ConversationParticipant.user_id).where(
            ConversationParticipant.conversation_id == message.conversation_id,
            ConversationParticipant.user_id != message.sender_id,
        )
    )
    for recipient_id in list(recipients):
        if await is_blocked(session, recipient_id, message.sender_id):
            continue
        await notifications.notify_new_message(
            session,
            recipient_id,
            conversation_id=message.conversation_id,
            message_id=message.id,
            sender_id=message.sender_id,
            sender_name=(sender.display_name or sender.username) if sender else None,
            body=message.body,
        )
