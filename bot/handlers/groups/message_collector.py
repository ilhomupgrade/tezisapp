"""
Message collector for group chats.
Stores messages for later analysis.
"""
from aiogram import Router, F
from aiogram.types import Message
from loguru import logger

from bot.database import connection
from bot.dao.dao import MessageDAO, ChatDAO

router = Router(name="message_collector")


@router.message(
    F.chat.type.in_(["group", "supergroup"]),
    F.text  # Only text messages for now
)
@connection
async def collect_message(message: Message, session, **kwargs):
    """
    Collect messages from group chats for later analysis.
    Only stores text messages.
    """
    try:
        # Skip bot commands
        if message.text and message.text.startswith("/"):
            return

        # Skip if message is too short
        if not message.text or len(message.text) < 3:
            return

        # Ensure chat exists in database
        await ChatDAO.get_or_create_chat(
            session=session,
            chat_id=message.chat.id,
            chat_type=message.chat.type,
            title=message.chat.title,
            username=message.chat.username
        )

        # Store message
        await MessageDAO.save_message(
            session=session,
            message_id=message.message_id,
            chat_id=message.chat.id,
            user_id=message.from_user.id,
            username=message.from_user.username,
            text=message.text,
            message_type="text",
            message_date=message.date
        )

    except Exception as e:
        # Don't spam logs for collection errors
        logger.debug(f"Error collecting message: {e}")


@router.message(
    F.chat.type.in_(["group", "supergroup"]),
    F.photo | F.video | F.document | F.voice
)
@connection
async def collect_media_message(message: Message, session, **kwargs):
    """
    Collect media messages metadata.
    Stores caption if present.
    """
    try:
        # Determine message type
        if message.photo:
            msg_type = "photo"
            caption = message.caption
        elif message.video:
            msg_type = "video"
            caption = message.caption
        elif message.document:
            msg_type = "document"
            caption = message.caption
        elif message.voice:
            msg_type = "voice"
            caption = None
        else:
            return

        # Ensure chat exists
        await ChatDAO.get_or_create_chat(
            session=session,
            chat_id=message.chat.id,
            chat_type=message.chat.type,
            title=message.chat.title,
            username=message.chat.username
        )

        # Store message with caption if present
        await MessageDAO.save_message(
            session=session,
            message_id=message.message_id,
            chat_id=message.chat.id,
            user_id=message.from_user.id,
            username=message.from_user.username,
            text=caption,
            message_type=msg_type,
            message_date=message.date
        )

    except Exception as e:
        logger.debug(f"Error collecting media message: {e}")
