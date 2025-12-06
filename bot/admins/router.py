from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from bot.admins.keyboards.inline_kb import yes_no_admin, post_kb
from bot.admins.keyboards.new_inline_kb import create_admin_keyboard, edit_price_kb
from bot.admins.utils import logic_statisctic, send_messages
from bot.config import bot, settings
from bot.database import connection
from bot.dao.dao import PriceDAO, UserDAO, PromocodesDao
from bot.users.schemas import TelegramIDModel
from loguru import logger

admin_router = Router()


class Admin(StatesGroup):
    final = State()
    add_link = State()
    add_link_question = State()
    start = State()
    message = State()
    buttons = State()
    mailing = State()
    links = State()
    links_check = State()
    links_create = State()
    links_name = State()
    prices = State()
    prices_set = State()
    confirmation = State()
    
    promocode_name = State()
    promocode_size = State()
    promocode_amount = State()


@admin_router.callback_query(F.data == "admin")
async def send_admin(call: CallbackQuery, state: FSMContext):
    await call.answer("Вам разрешен доступ в админ-панель!")
    await state.clear()
    await bot.send_message(call.message.chat.id, "Выбери, что нужно сделать.", reply_markup=create_admin_keyboard())


@admin_router.callback_query(F.data.startswith("sadmin_"))
@connection()
async def process_post(call: CallbackQuery, state: FSMContext, session, **kwargs):
    await call.answer("")

    admin_cmd = call.data.replace("sadmin_", '')

    if admin_cmd == "statistics":
        await call.answer("Подготавливаю статистику...Ждите!",
                          show_alert=True)
        await logic_statisctic(session=session, message=call)
    elif admin_cmd == "broadcast":
        await call.message.answer("Пришли пост, который нужно разослать.", reply_markup=ReplyKeyboardRemove())
        await state.set_state(Admin.message)
    elif admin_cmd == "edit_subscription_prices":
        price_info = await PriceDAO.find_one_or_none_by_id(session=session, data_id=1)
        await call.message.answer(f"<b>Текущая стоимость 1 минуты: {price_info.price}</b>\n\n",
                                  reply_markup=edit_price_kb())
        await state.set_state(Admin.prices)
    elif admin_cmd == "links":
        rez = await UserDAO.get_all_etm_count(session=session)
        text = "Статистика по приходам пользователей:\n\n" + rez
        await call.message.answer(text, reply_markup=create_admin_keyboard())
        await state.clear()
    elif admin_cmd == "addPromocode":
        await call.message.answer("Напишите название промокода:")
        await state.set_state(Admin.promocode_name)
    else:
        await call.message.answer("Введи команду.")


@admin_router.message(F.text, Admin.message)
async def receive_message(message: Message, state: FSMContext):
    user_message = message.text
    await state.update_data(post_text=user_message)  # Сохраняем сообщение в состоянии
    await message.answer(f"Все ли верно?\n{user_message}", reply_markup=yes_no_admin())
    await state.set_state(Admin.confirmation)


@admin_router.callback_query(F.data == "confirm_yes", Admin.confirmation)
async def confirm_message_yes(callback_query: CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await callback_query.message.answer("Будем добавлять ссылку?", reply_markup=yes_no_admin())
    await state.set_state(Admin.add_link_question)


@admin_router.callback_query(F.data, Admin.add_link_question)
@connection()
async def ask_add_link(call: CallbackQuery, state: FSMContext, session, **kwargs):
    await call.answer()
    if call.data == "confirm_yes":
        await call.message.answer("Добавь ссылку", reply_markup=ReplyKeyboardRemove())
        await state.set_state(Admin.add_link)
    else:
        user_data = await state.get_data()
        post_text = user_data.get("post_text")
        await send_messages(session=session, post_text=post_text, admin_id=call.from_user.id)
        await state.clear()


@admin_router.message(F.text, Admin.add_link)
async def add_link(message: Message, state: FSMContext):
    link = message.text  # Получаем ссылку
    await state.update_data(post_link=link)
    await message.answer("Теперь добавь текст для кнопки.", reply_markup=ReplyKeyboardRemove())
    await state.set_state(Admin.final)


@admin_router.message(F.text, Admin.final)
@connection()
async def add_button_text(message: Message, state: FSMContext, session, **kwargs):
    button_text = message.text
    user_data = await state.get_data()
    post_text = user_data.get("post_text")
    post_link = user_data.get("post_link")
    kb = post_kb(label=button_text, url=post_link)
    await send_messages(session=session, post_text=post_text, admin_id=message.from_user.id, kb=kb)
    await state.clear()


@admin_router.callback_query(F.data, Admin.prices)
async def admin_prices(call: CallbackQuery, state: FSMContext):
    await call.answer("Укажите цену минуты!")
    await call.message.answer('Введи новую стоимость минуты в рублях')
    await state.set_state(Admin.prices_set)


@admin_router.message(F.text, Admin.prices_set)
@connection()
async def admin_prices_set(message: Message, state: FSMContext, session, **kwargs):
    if message.text == "🚫 Выход":
        await message.answer('Отменено', reply_markup=ReplyKeyboardRemove())
        return await state.clear()
    try:
        new_price = int(message.text)
        await PriceDAO.upd_price_package(session=session, price_id=1, price=new_price)
        await message.answer('Стоимость изменена!', reply_markup=create_admin_keyboard())
        await state.clear()
    except Exception as e:
        print(e)
        return await message.answer('Введи новую стоимость подписки в рублях')


# Роутер для увеличения лимита минут пользователю
@admin_router.message(F.text.startswith("/increase"))
@connection()
async def increase_user_limit(message: Message, state: FSMContext, session, **kwargs):
    '''Пример команды: /increase 1234567890 1000'''

    user_id = message.from_user.id
    if user_id not in settings.ADMIN_IDS:
        await message.answer("У вас нет доступа к этой команде.")
        return

    try:    
        # Увеличиваем лимит минут пользователю 
        temp = message.text.split(" ")
        user_id = temp[1]
        increment = int(temp[2])
        await UserDAO.increase_limit(session=session, telegram_id=user_id, increment=increment)

        # Отправляем сообщение админу об успешной операции
        user_info = await UserDAO.find_one_or_none(session=session, filters=TelegramIDModel(telegram_id=user_id))
        await message.answer(f"Лимит пользователя {user_info.username} увеличен на {increment} минут! Теперь у него {user_info.balance_min} минут.")

    except Exception as e:
        logger.error(f"Ошибка при увеличении лимита пользователя: {e}")
        await message.answer(f"Ошибка: {e}. Проверьте правильность написания команды или обратитесь к разработчику.")

    
# Роутер для получения названия промокода и запроса на написание размера скидки
@admin_router.message(F.text, Admin.promocode_name)
@connection()
async def admin_promocode_name(message: Message, state: FSMContext, session, **kwargs):
    promocode_name = message.text

    if await PromocodesDao.get_promocode_by_name(session=session, name=promocode_name):
        return await message.answer("Промокод с таким названием уже существует! Попробуй ещё раз.")

    await state.update_data(promocode_name=promocode_name)

    await message.answer("Теперь напиши размер скидки от 10% до 100%:")

    await state.set_state(Admin.promocode_size)


# Роутер для получения размера скидки промокода и запроса на написание кол-ва активаций
@admin_router.message(F.text, Admin.promocode_size)
@connection()
async def admin_promocode_size(message: Message, state: FSMContext, session, **kwargs):
    try:
        promocode_size = int(message.text)

        if promocode_size < 10 or promocode_size > 100:
            return await message.answer("Размер промокода должен быть от 10 до 100! Попробуй ещё раз.")

        await state.update_data(promocode_size=promocode_size)

        await message.answer("Теперь укажи количество допустимых активаций:")

        await state.set_state(Admin.promocode_amount)
    except:
        await message.answer("Неправильный формат данных! Попробуй ещё раз.")
        

# Роутер для получения кол-ва активаций промокода и добавление промокода в базу данных
@admin_router.message(F.text, Admin.promocode_amount)
@connection()
async def admin_promocode_amount(message: Message, state: FSMContext, session, **kwargs):
    try:
        promocode_amount = int(message.text)
        data = await state.get_data()

        await PromocodesDao.add_promocode(session=session, name=data['promocode_name'],
        amount=promocode_amount, discount=data['promocode_size'])

        await message.answer("Промокод успешно добавлен в базу данных! ✅")

        await state.clear()
    except:
        await message.answer("Неправильный формат данных! Попробуй ещё раз.")
