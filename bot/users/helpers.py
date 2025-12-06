from bot.config import settings, bot
from bot.dao.dao import PromocodesDao, PaymentDAO, UserDAO
from bot.users.schemas import PaymentData
from bot.users.keyboards.inline_kb import back_menu

# Функция для отправки премиума юзеру
async def sendPremium(user_id: int, minutes: int, session, username, total_amount, price, message, payment_id=False) -> bool:
    payment_data = {
        'telegram_id': user_id,
        'payment_id': payment_id,
        'amount': total_amount,  # Конвертируем копейки в рубли
        'minutes': int(minutes),
    }
    promocodes = await PromocodesDao.get_user_activated_promocodes(session=session, user_id=user_id)

    promocodes_string = ", ".join([promocode.name for promocode in promocodes])

    if payment_id:
        await PaymentDAO.add(session=session, values=PaymentData(**payment_data))

    await UserDAO.increase_limit(session=session, telegram_id=user_id, increment=int(minutes))
    text = f"🎉 Вы успешно купили {minutes} минут!" + \
        f"{f'Были использованы и теперь обнулены промокоды: {promocodes_string}' if len(promocodes) > 0 else ''}"
    try:
        await message.edit_text(
            text=text,
            reply_markup=back_menu())
    except Exception as e:
        await message.answer(
            text=text,
            reply_markup=back_menu())  
        
    # Обнуляем все промокоды, которые применил пользователь
    await PromocodesDao.reset_user_promocodes(session=session, user_id=user_id)
    for admin in settings.ADMIN_IDS:
        try:
            await bot.send_message(chat_id=admin,
                                   text=f"💲 Пользователь @{username} ({user_id}) "
                                        f"купили {minutes} минут за {price} рублей!")
        except Exception as e:
            print(f"Ошибка при отправке уведомления администраторам: {e}")
