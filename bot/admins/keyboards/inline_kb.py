from aiogram.utils.keyboard import InlineKeyboardBuilder


def yes_no_admin():
    kb = InlineKeyboardBuilder()
    kb.button(text="Да", callback_data="confirm_yes")
    kb.button(text="Нет", callback_data="confirm_no")
    return kb.as_markup()


def post_kb(label: str, url: str):
    kb = InlineKeyboardBuilder()
    kb.button(text=label, url=url)
    return kb.as_markup()