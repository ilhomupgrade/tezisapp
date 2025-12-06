from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.config import settings
import math

def admin_keyboard() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="Кнопка инлайн меню", callback_data="back_home")
    kb.adjust(1)
    return kb.as_markup()


def main_keyboard(user_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🌐 Реферальная ссылка", callback_data="ref")
    kb.button(text="💳 Оплатить", callback_data="pay")
    kb.button(text="💵 Мой баланс", callback_data="balance")
    kb.button(text="🎁 Применить промокод", callback_data="promocodes")

    if user_id in settings.ADMIN_IDS:
        kb.button(text="🛠️ Админ-панель", callback_data="admin")

    kb.adjust(2)
    return kb.as_markup()


def back_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="⬅️ Вернуться в меню", callback_data="menu")
    kb.adjust(1)
    return kb.as_markup()


async def buy_kb(price: int, user_id: int, session, total_discount: float) -> InlineKeyboardMarkup:
    """Создает клавиатуру с тарифами на основе цены."""
    kb = InlineKeyboardBuilder()

    tariffs = [
        {"name": "Lite", "minutes": 60, "callback_prefix": "tarif"},
        {"name": "Pro", "minutes": 200, "callback_prefix": "tarif"},
        {"name": "Ultra", "minutes": 500, "callback_prefix": "tarif"},
    ]

    for tariff in tariffs:
        total_price = price * tariff["minutes"]
        price_with_discount = total_price * total_discount
        final_price = math.floor(total_price - price_with_discount)
        callback_data = f"{tariff['callback_prefix']}_{final_price}_{tariff['minutes']}"
        kb.button(text=f"{tariff['name']} - {final_price}₽", callback_data=callback_data)

    kb.button(text="⬅️ Вернуться в меню", callback_data="menu")
    kb.adjust(3)  # Устанавливаем количество кнопок в строке
    return kb.as_markup()

