import asyncio
from datetime import datetime
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message, CallbackQuery
from dateutil.relativedelta import relativedelta
from bot.admins.keyboards.new_inline_kb import edit_price_kb, create_admin_keyboard
from bot.config import bot
from bot.dao.dao import UserDAO, PriceDAO


async def logic_statisctic(session, message: CallbackQuery):
    users = await UserDAO.find_all(session=session)
    users_alive = 0

    for user in users:
        try:
            chat = await bot.get_chat(chat_id=user.telegram_id)
            users_alive += 1
        except TelegramBadRequest as e:
            # Пользователь заблокировал бота или чат недоступен
            print(f"Error checking user {user.telegram_id}: {e}")
        except Exception as e:
            # Обработка других непредвиденных ошибок
            print(f"Unexpected error for user {user.telegram_id}: {e}")

    users_dead = len(users) - users_alive
    day, week, month = 0, 0, 0
    current_time = datetime.now()
    for i in users:
        join_date = datetime.fromisoformat(str(i.created_at))
        delta = relativedelta(join_date, current_time)
        if delta.months == 0:
            month += 1
        if delta.days == 0 and delta.months == 0:
            day += 1
        if join_date.isocalendar()[1] == current_time.isocalendar()[1] and delta.months == 0:
            week += 1

    await message.message.answer(
        f"<b>Статистика</b>\n\n"
        f"👤 Всего юзеров: <b>{len(users)}</b>\n"
        f"✅ Активных юзеров: <b>{users_alive}</b>\n"
        f"⛔️ Неактивных юзеров: <b>{users_dead}</b>\n"
        f"📅 Пользователей за день: <b>{day}</b>\n"
        f"📅 Пользователей за неделю: <b>{week}</b>\n"
        f"📅 Пользователей за месяц: <b>{month}</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=create_admin_keyboard()
    )
    return True


async def return_edit_price_logic(session, message: Message):
    price_info = await PriceDAO.find_one_or_none_by_id(session=session, data_id=1)
    text = f"<b>Текущая стоимость 1 минуты: {price_info.price}</b>\n\n"
    await message.answer(text, reply_markup=edit_price_kb(), parse_mode=ParseMode.HTML)


async def send_messages(session, post_text, admin_id, kb=None):
    users_all = await UserDAO.find_all(session=session)
    users_ids = [i.telegram_id for i in users_all]
    count_good = 0
    count_bad = 0
    await bot.send_message(admin_id,
                           f"Запускаю рассылку сообщений на {len(users_ids)} пользователей. "
                           f"Дождитесь отчета по рассылке.")
    for user in users_ids:
        try:
            await bot.send_message(user, post_text, reply_markup=kb)
            count_good += 1
        except Exception as e:
            print(e)
            count_bad += 1
        finally:
            await asyncio.sleep(1)
    await bot.send_message(admin_id,
                           f"Рассылка завершена! Сообщение получило: {count_good}, "
                           f"не получило {count_bad} пользователей")
