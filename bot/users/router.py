from aiogram import F
from aiogram.filters import CommandObject, CommandStart, Command
from loguru import logger
from aiogram.types import Message, CallbackQuery
from aiogram.dispatcher.router import Router

from bot.config import bot
from bot.database import connection
from bot.dao.dao import UserDAO, PriceDAO, PromocodesDao
from bot.users.keyboards.inline_kb import main_keyboard, back_menu, buy_kb
from bot.users.msgs import START_MESSAGE, PROFILE_TEMPLATE, REF_TEMPLATE
from bot.users.schemas import TelegramIDModel, UserModel
from bot.users.utils import get_refer_id_or_none, get_user_discount
from aiogram.fsm.context import FSMContext
from bot.users.states.UserState import UserState
import math
user_router = Router()


@user_router.message(CommandStart())
@connection()
async def cmd_start(message: Message, command: CommandObject, session, state: FSMContext, **kwargs):
    user_id = message.from_user.id
    await state.clear()

    try:
        user_info = await UserDAO.find_one_or_none(session=session, filters=TelegramIDModel(telegram_id=user_id))

        if user_info:
            welcome_msg = f"👋 Привет, {message.from_user.full_name}!\n\n" \
                          "Я готов помочь вам с преобразованием видео или аудио в текст. Вот что я могу сделать:"
        else:
            etm_info = get_refer_id_or_none(command_args=command.args, user_id=user_id)
            ref_id = None
            source = None

            if etm_info:
                if etm_info.is_integer():
                    ref_id = etm_info
                else:
                    source = etm_info

            values = UserModel(
                telegram_id=user_id,
                username=message.from_user.username,
                first_name=message.from_user.first_name,
                last_name=message.from_user.last_name,
                referral_id=ref_id,
                source=source,
                balance_min=10,
                asked_min=0
            )
            await UserDAO.add(session=session, values=values)

            if ref_id:
                await UserDAO.increase_limit(session=session, telegram_id=ref_id, increment=10)
                await bot.send_message(chat_id=ref_id,
                                       text=f'🎉 По вашей ссылке была успешная регистрация! \n'
                                            f'Спасибо, что делитесь нашим продуктом! 🙏 \n'
                                            f'В качестве благодарности на ваш баланс начислено 10 минут! ⏳✨')

            ref_message = f" Вы были успешно зарегистрированы по приглашению пользователя с ID {ref_id}." if ref_id else ""
            welcome_msg = f"🎉 Добро пожаловать, {message.from_user.full_name}!{ref_message}\n\n" \
                          "Теперь вы можете использовать мои возможности для преобразования аудио и видео в текст."

        await message.answer(welcome_msg)
        await message.answer(START_MESSAGE)

    except Exception as e:
        logger.error(f"Ошибка при выполнении команды /start для пользователя {user_id}: {e}")
        await message.answer("Произошла ошибка при обработке вашего запроса. Пожалуйста, попробуйте снова позже.")


def generate_profile_text(user_id: int, minutes: int = 10, friends: int = 0, asked_min: int = 0, discount: int = 0) -> str:
    return PROFILE_TEMPLATE.format(user_id=user_id, minutes=minutes, asked_min=asked_min, friends=friends, discount=discount)


def generate_ref_text(user_id: int) -> str:
    return REF_TEMPLATE.format(user_id=user_id)


@user_router.message(Command('menu'))
@user_router.callback_query(F.data == 'menu')
@connection()
async def cmd_menu(event, session, state, **kwargs):
    await state.clear()
    user_id = event.from_user.id
    profile_info = await UserDAO.get_user_profile(session=session, telegram_id=user_id)
    discount = await get_user_discount(user_id, session)
    profile_text = generate_profile_text(user_id=user_id,
                                         minutes=profile_info.get('balance_min'),
                                         friends=profile_info.get('referrals_count'),
                                         asked_min=profile_info.get('asked_min'),
                                         discount=discount * 100)

    if isinstance(event, Message):
        await event.delete()
        await event.answer(profile_text, reply_markup=main_keyboard(user_id))
    elif isinstance(event, CallbackQuery):
        await event.answer('Личный профиль!')
        await event.message.answer(profile_text, reply_markup=main_keyboard(user_id))
        await event.message.delete()


@user_router.message(Command('ref'))
@user_router.callback_query(F.data == 'ref')
@connection()
async def cmd_ref(event, session, state, **kwargs):
    user_id = event.from_user.id
    ref_text = generate_ref_text(user_id=user_id)
    await state.clear()

    if isinstance(event, Message):
        await event.delete()
        await event.answer(ref_text, reply_markup=back_menu())
    elif isinstance(event, CallbackQuery):
        await event.answer('Личный профиль!')
        await event.message.answer(ref_text, reply_markup=back_menu())
        await event.message.delete()


@user_router.message(Command('pay'))
@user_router.callback_query(F.data.startswith('pay'))
@connection()
async def cmd_pay(event, session, state, **kwargs):
    user_id = event.from_user.id
    await state.clear()
    price_info = await PriceDAO.find_one_or_none_by_id(session=session, data_id=1)
    price = price_info.price if price_info else 0
    total_discount = await get_user_discount(user_id, session)
    price_with_discount = price * total_discount
    total_price = math.floor(price - price_with_discount)
    text = (
        f"Выберите подходящий для вас тарифный план:\n\n"
        f"Стоимость расшифровки 1 минуты = {total_price} рубля\n\n"
        f"Lite – 60 минут, {total_price * 60} руб\n"
        f"Pro – 200 минут, {total_price * 200} руб\n"
        f"Ultra – 500 минут, {total_price * 500} руб"
    )

    if isinstance(event, Message):
        await event.answer(text, reply_markup=await buy_kb(price, user_id, session, total_discount))
    elif isinstance(event, CallbackQuery):
        await event.answer('Выберите вариант тарифа!')
        await event.message.answer(text, reply_markup=await buy_kb(price, user_id, session, total_discount))


@user_router.message(Command('balance'))
@user_router.callback_query(F.data.startswith('balance'))
@connection()
async def cmd_balance(event, session, state, **kwargs):
    await state.clear()
    duration_limit = await UserDAO.find_now_limit(session=session, telegram_id=event.from_user.id)
    text = f"Ваш текущий баланс равен {duration_limit} минутам"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=main_keyboard(event.from_user.id))
    elif isinstance(event, CallbackQuery):
        await event.answer('Запрос баланса')
        await event.message.answer(text, reply_markup=main_keyboard(event.from_user.id))



# Хендлер для обработки кнопки настроек
@user_router.callback_query(F.data == "promocodes")
@connection()
async def promocodes_handler(call: CallbackQuery, session, state: FSMContext):
    await call.message.edit_text("Введи название промокода:")
    await state.set_state(UserState.promocode_write)


@user_router.message(F.text, UserState.promocode_write)
@connection()
async def promocode_write_handler(message: Message, session, state: FSMContext):
    promocode_name = message.text
    user_id = message.from_user.id
    promocode_info = await PromocodesDao.get_promocode_by_name(session=session, name=promocode_name)

    if promocode_info:
        discount = promocode_info.discount

        try:
            await PromocodesDao.activate_promocode(session=session, name=promocode_name, user_id=user_id)
            await message.answer(f"Промокод успешно применен! ✅ \nВы получили скидку в размере {discount}% на все тарифы!")
            await state.clear()
        except ValueError as e:
            # ValueError содержит понятные пользователю сообщения об ошибках
            await message.answer(str(e))
        except Exception as e:
            # Для неожиданных ошибок отправляем общее сообщение
            await message.answer("Произошла ошибка при активации промокода. Пожалуйста, попробуйте позже.")
            # Здесь можно добавить логирование ошибки
            logger.error(f"Unexpected error in promocode activation: {e}")
    else:
        await message.answer("Промокод не найден! Попробуйте ещё раз.")