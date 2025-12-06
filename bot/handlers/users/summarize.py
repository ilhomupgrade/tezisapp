"""Handlers for summary commands and chat configuration."""
import re
from datetime import datetime

from aiogram import Router, F
from aiogram.enums import ChatMemberStatus
from aiogram.filters import Command
from aiogram.types import Message
from loguru import logger

from bot.config import bot
from bot.database import connection
from bot.dao.dao import ChatDAO
from bot.services.chat_analyzer import ChatAnalyzer

router = Router(name="summarize")


async def _user_is_admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        return member.status in {
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER
        }
    except Exception as exc:
        logger.warning(f"Failed to fetch chat member: {exc}")
        return False


@router.message(Command("summarize", "sum"))
@connection
async def cmd_summarize(message: Message, session, **kwargs):
    """
    Handle /summarize and /sum commands.
    Creates summary of recent chat messages.
    """
    chat_id = message.chat.id
    user_id = message.from_user.id

    # Check if command is used in group
    if message.chat.type == "private":
        await message.answer(
            "❌ Эта команда работает только в групповых чатах.\n\n"
            "Добавьте меня в группу и используйте команду там."
        )
        return

    try:
        # Send "processing" message
        processing_msg = await message.answer(
            "⏳ Анализирую сообщения и создаю сводку...\n"
            "Это может занять несколько секунд."
        )

        # Get or create chat record
        chat, created = await ChatDAO.get_or_create_chat(
            session=session,
            chat_id=chat_id,
            chat_type=message.chat.type,
            title=message.chat.title,
            username=message.chat.username,
            added_by_user_id=user_id
        )

        if created:
            logger.info(f"New chat registered: {chat_id} ({message.chat.title})")

        # Create and send summary
        analyzer = ChatAnalyzer()
        result = await analyzer.create_and_send_summary(
            session=session,
            chat_id=chat_id,
            hours_back=24,
            summary_type="manual"
        )

        # Delete processing message
        await processing_msg.delete()

        if result:
            logger.success(f"Manual summary created for chat {chat_id} by user {user_id}")
        else:
            # Не показываем сообщение об ошибке, просто логируем
            logger.info(f"Not enough messages for summary in chat {chat_id}")

    except Exception as e:
        logger.error(f"Error creating manual summary: {e}")
        await message.answer(
            "❌ Произошла ошибка при создании сводки.\n"
            "Убедитесь, что у бота есть права администратора в чате."
        )


@router.message(Command("settings"))
@connection
async def cmd_settings(message: Message, session, **kwargs):
    """Show chat settings."""
    chat_id = message.chat.id

    if message.chat.type == "private":
        await message.answer(
            "❌ Эта команда работает только в групповых чатах."
        )
        return

    try:
        chat = await ChatDAO.find_one_or_none(session, chat_id=chat_id)

        if not chat:
            await message.answer("❌ Чат не найден в базе данных.")
            return

        settings_text = (
            f"<b>⚙️ Настройки сводок для чата</b>\n\n"
            f"📊 Чат: {chat.title}\n"
            f"🔔 Автоматические сводки: {'✅ Включены' if chat.auto_summary_enabled else '❌ Выключены'}\n"
            f"🕐 Время отправки: {chat.summary_time}\n"
            f"💬 Минимум сообщений: {chat.min_messages_for_summary}\n\n"
            "Для изменения настроек используйте команды:\n"
            "• /toggle_auto - включить/выключить автосводки\n"
            "• /set_time HH:MM - изменить время отправки\n"
            "• /set_min_messages N - минимум сообщений"
        )

        await message.answer(settings_text)

    except Exception as e:
        logger.error(f"Error showing settings: {e}")
        await message.answer("❌ Ошибка при загрузке настроек.")


@router.message(Command("toggle_auto"))
@connection
async def cmd_toggle_auto(message: Message, session, **kwargs):
    """Toggle automatic summaries on/off."""
    chat_id = message.chat.id

    if message.chat.type == "private":
        await message.answer("❌ Эта команда работает только в групповых чатах.")
        return

    try:
        chat = await ChatDAO.find_one_or_none(session, chat_id=chat_id)

        if not chat:
            await message.answer("❌ Чат не найден. Используйте /summarize сначала.")
            return

        # Toggle setting
        new_state = not chat.auto_summary_enabled

        await ChatDAO.update(
            session=session,
            filter_by={"chat_id": chat_id},
            values={"auto_summary_enabled": new_state}
        )

        status = "✅ включены" if new_state else "❌ выключены"
        await message.answer(
            f"<b>Автоматические сводки {status}</b>\n\n"
            f"{'Сводки будут отправляться ежедневно в ' + chat.summary_time if new_state else 'Используйте /summarize для создания сводок вручную.'}"
        )

        logger.info(f"Auto-summary toggled for chat {chat_id}: {new_state}")

    except Exception as e:
        logger.error(f"Error toggling auto-summary: {e}")
        await message.answer("❌ Ошибка при изменении настроек.")


@router.message(Command("set_time"))
@connection
async def cmd_set_time(message: Message, session, **kwargs):
    """Update scheduled summary time."""
    chat_id = message.chat.id

    if message.chat.type == "private":
        await message.answer("Эта команда доступна только в группе.")
        return

    if not await _user_is_admin(chat_id, message.from_user.id):
        await message.answer("Только администратор чата может менять расписание.")
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Используйте формат: /set_time 09:00")
        return

    new_time = parts[1].strip()
    if not re.fullmatch(r"\d{1,2}:\d{2}", new_time):
        await message.answer("Укажите время в формате HH:MM")
        return

    hour, minute = map(int, new_time.split(":"))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        await message.answer("Время должно быть в пределах 00:00–23:59")
        return

    formatted = f"{hour:02d}:{minute:02d}"
    await ChatDAO.update(
        session=session,
        filter_by={"chat_id": chat_id},
        values={"summary_time": formatted}
    )

    await message.answer(f"Время автосводок обновлено: {formatted} по расписанию бота.")


@router.message(Command("set_min_messages"))
@connection
async def cmd_set_min_messages(message: Message, session, **kwargs):
    """Update minimal number of messages required for summary."""
    chat_id = message.chat.id

    if message.chat.type == "private":
        await message.answer("Эта команда доступна только в группе.")
        return

    if not await _user_is_admin(chat_id, message.from_user.id):
        await message.answer("Только администратор чата может менять настройки.")
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().isdigit():
        await message.answer("Используйте формат: /set_min_messages 20")
        return

    min_messages = int(parts[1].strip())
    if min_messages < 5 or min_messages > 1000:
        await message.answer("Укажите значение от 5 до 1000.")
        return

    await ChatDAO.update(
        session=session,
        filter_by={"chat_id": chat_id},
        values={"min_messages_for_summary": min_messages}
    )

    await message.answer(f"Минимум сообщений для сводки: {min_messages}.")
