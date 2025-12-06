"""
Handle bot joining/leaving group chats.
"""
from aiogram import Router
from aiogram.filters import ChatMemberUpdatedFilter, IS_NOT_MEMBER, IS_MEMBER
from aiogram.types import ChatMemberUpdated
from loguru import logger

from bot.database import connection
from bot.dao.dao import ChatDAO

router = Router(name="member_events")


@router.my_chat_member(
    ChatMemberUpdatedFilter(IS_NOT_MEMBER >> IS_MEMBER)
)
@connection
async def bot_added_to_chat(event: ChatMemberUpdated, session, **kwargs):
    """
    Handle bot being added to a chat.
    """
    chat_id = event.chat.id

    try:
        # Register chat in database
        chat, created = await ChatDAO.get_or_create_chat(
            session=session,
            chat_id=chat_id,
            chat_type=event.chat.type,
            title=event.chat.title,
            username=event.chat.username,
            added_by_user_id=event.from_user.id
        )

        logger.info(
            f"🆕 Bot added to chat: {event.chat.title} ({chat_id}) "
            f"by user {event.from_user.id}"
        )

        # Send welcome message
        welcome_text = (
            f"👋 <b>Привет! Я - TEZIS-SUM</b>\n\n"
            "Я помогу вам не пропустить важное в групповых обсуждениях.\n\n"
            "<b>Что я умею:</b>\n"
            "📊 Анализировать сообщения в чате\n"
            "✨ Создавать краткие резюме обсуждений\n"
            "🎯 Выделять ключевые моменты и задачи\n"
            "📅 Отправлять сводки по расписанию\n\n"
            "<b>Как использовать:</b>\n"
            "• /summarize - создать сводку вручную\n"
            "• /settings - настроить автоматические сводки\n"
            "• /help - подробная справка\n\n"
            "⚠️ <b>Важно:</b> Дайте мне права администратора, чтобы я мог читать историю сообщений.\n\n"
            f"По умолчанию я буду отправлять ежедневные сводки в {chat.summary_time}. "
            "Это можно изменить в настройках."
        )

        await event.answer(welcome_text)

    except Exception as e:
        logger.error(f"Error handling bot added to chat: {e}")


@router.my_chat_member(
    ChatMemberUpdatedFilter(IS_MEMBER >> IS_NOT_MEMBER)
)
@connection
async def bot_removed_from_chat(event: ChatMemberUpdated, session, **kwargs):
    """
    Handle bot being removed from a chat.
    """
    chat_id = event.chat.id

    try:
        # Deactivate chat in database
        await ChatDAO.update(
            session=session,
            filter_by={"chat_id": chat_id},
            values={"is_active": False}
        )

        logger.info(
            f"👋 Bot removed from chat: {event.chat.title} ({chat_id})"
        )

    except Exception as e:
        logger.error(f"Error handling bot removed from chat: {e}")
