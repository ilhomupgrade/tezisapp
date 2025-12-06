from aiogram.utils.keyboard import InlineKeyboardBuilder, InlineKeyboardButton


def generate_text_ink_kb():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="Создать ссылку", callback_data="create_link"))
    builder.add(InlineKeyboardButton(text="Смотреть приход", callback_data="view_income"))
    builder.adjust(1)
    return builder.as_markup()


def edit_price_kb():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="Изменить стоимость минуты", callback_data="edit_price_minute"))
    builder.add(InlineKeyboardButton(text="🚫 Выход", callback_data="menu"))
    builder.adjust(1)
    return builder.as_markup()


def link_kb():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="Создать ссылку", callback_data="create_link"))
    builder.add(InlineKeyboardButton(text="Смотреть приход", callback_data="view_income"))
    builder.add(InlineKeyboardButton(text="🚫 Выход", callback_data="menu"))
    builder.adjust(1)
    return builder.as_markup()


def create_admin_keyboard():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="📊 Статистика", callback_data="sadmin_statistics"))
    builder.add(InlineKeyboardButton(text="✉️ Рассылка", callback_data="sadmin_broadcast"))
    builder.add(InlineKeyboardButton(text="💲 Изменить цены", callback_data="sadmin_edit_subscription_prices"))
    builder.add(InlineKeyboardButton(text="🔗 Ссылки", callback_data="sadmin_links"))
    builder.add(InlineKeyboardButton(text="🎟 Добавить промокод", callback_data="sadmin_addPromocode"))
    builder.add(InlineKeyboardButton(text="🚫 Выход", callback_data="menu"))
    builder.adjust(1)
    return builder.as_markup()
