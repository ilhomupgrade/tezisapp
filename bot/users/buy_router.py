from aiogram import Router, F
from aiogram.enums import ContentType
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice, PreCheckoutQuery, \
    Message

from bot.config import bot, settings
from bot.database import connection
from bot.dao.dao import PaymentDAO, UserDAO, PromocodesDao
from bot.users.helpers import sendPremium
from bot.users.keyboards.inline_kb import back_menu
from bot.users.schemas import PaymentData
from loguru import logger

buy_router = Router()


@buy_router.callback_query(F.data.startswith('tarif_'))
@connection()
async def process_tariff(call: CallbackQuery, session, **kwargs):
    _, price, minutes = call.data.split('_')
    user_id = call.from_user.id
    username = call.from_user.username

    if price == '0':
        await sendPremium(user_id, minutes, session, username, 0, price, call.message)
        return
    
    title = f'Оплата 👉 {price}₽'
    description = f'Пожалуйста, завершите оплату в размере {price}₽, чтобы приобрести {minutes} минут транскрибции.⏳🛒'

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f'Оплатить {price}₽', pay=True)],
        [InlineKeyboardButton(text='Отменить покупку', callback_data='menu')]
    ])

    logger.info(f"Отправка инвойса для пользователя {call.from_user.id} с суммой {price}₽ и минутами {minutes}. Provider token: {settings.PROVIDER_TOKEN}")

    await bot.send_invoice(
        chat_id=call.from_user.id,
        title=title,
        description=description,
        payload=f"{call.from_user.id}_{price}_{minutes}",
        provider_token=settings.PROVIDER_TOKEN,
        currency='rub',
        prices=[LabeledPrice(label=f'Оплата {price}', amount=int(price) * 100)],
        reply_markup=keyboard
    )
    await call.message.delete()


@buy_router.pre_checkout_query(lambda query: True)
async def pre_checkout_query(pre_checkout_q: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_q.id, ok=True)


@buy_router.message(F.content_type == ContentType.SUCCESSFUL_PAYMENT)
@connection()
async def successful_payment(message: Message, session, **kwargs):
    payment_info = message.successful_payment
    username = message.from_user.username
    payload = payment_info.invoice_payload.split('_')
    user_id, price, minutes = payload
    await sendPremium(user_id, minutes, session, username, payment_info.total_amount / 100, price, message, payment_info.telegram_payment_charge_id)