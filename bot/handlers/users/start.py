"""
Start command handler for user registration.
"""
from aiogram import Router
from aiogram.filters import CommandStart, CommandObject, Command
from aiogram.types import Message
from loguru import logger

from bot.database import connection
from bot.dao.dao import UserDAO

router = Router(name="start")


@router.message(CommandStart())
@connection
async def cmd_start(message: Message, command: CommandObject, session, **kwargs):
    """
    Handle /start command.
    Registers new users and handles referral links.
    """
    user_id = message.from_user.id

    try:
        # Parse referral ID if present
        referral_id = None
        if command.args:
            try:
                referral_id = int(command.args)
                if referral_id == user_id:
                    referral_id = None  # Can't refer yourself
            except ValueError:
                pass

        # Get or create user
        user, created = await UserDAO.get_or_create_user(
            session=session,
            telegram_id=user_id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
            last_name=message.from_user.last_name,
            referral_id=referral_id
        )

        if created:
            welcome_text = (
                f"<b>Добро пожаловать, {message.from_user.first_name}</b>\n\n"
                "Tezis — бот для автоматического создания сводок рабочих чатов.\n\n"
                "<b>Возможности:</b>\n"
                "• Анализ сообщений в групповых чатах\n"
                "• Краткие резюме обсуждений\n"
                "• Выделение ключевых моментов и задач\n"
                "• Автоматические сводки по расписанию\n\n"
                "<b>Начало работы:</b>\n"
                "1. Добавьте бота в групповой чат\n"
                "2. Предоставьте права администратора\n"
                "3. Используйте /sum для создания сводки\n\n"
                "Справка: /help"
            )

            if referral_id:
                welcome_text += (
                    f"\n\n<b>Регистрация по реферальной ссылке выполнена.</b>"
                )

            logger.info(f"New user registered: {user_id} ({message.from_user.username})")
        else:
            welcome_text = (
                f"<b>С возвращением, {message.from_user.first_name}</b>\n\n"
                "Доступные команды: /help"
            )

        await message.answer(welcome_text)

    except Exception as e:
        logger.error(f"Error in start command for user {user_id}: {e}")
        await message.answer(
            "<b>Ошибка при обработке команды.</b>\n\n"
            "Попробуйте позже или обратитесь в поддержку."
        )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """
    Handle /help command.
    Shows bot usage instructions.
    """
    help_text = (
        "<b>Tezis — помощник для рабочих чатов</b>\n\n"
        "<b>Возможности:</b>\n"
        "• Анализ сообщений в групповых чатах\n"
        "• Краткие резюме обсуждений с помощью AI\n"
        "• Выделение ключевых моментов и задач\n"
        "• Автоматические сводки каждое утро\n\n"
        "<b>Команды в личных сообщениях:</b>\n"
        "/start — регистрация\n"
        "/help — справка\n\n"
        "<b>Команды в группе:</b>\n"
        "/sum — создать сводку\n"
        "/set — настройки чата\n"
        "/auto — вкл/выкл автосводки\n\n"
        "<b>Настройка:</b>\n"
        "1. Добавьте бота в групповой чат\n"
        "2. Предоставьте права администратора\n"
        "3. Бот начнёт собирать сообщения\n"
        "4. Ежедневная сводка: 09:00 МСК\n\n"
        "Для немедленной сводки используйте /sum в группе.\n\n"
        "Поддержка: @ilhom_upgrade"
    )

    await message.answer(help_text)
