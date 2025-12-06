import asyncio
from aiogram.types import BotCommand, BotCommandScopeDefault
from loguru import logger

from bot.admins.router import admin_router
from bot.config import bot, admins, dp
from bot.users.buy_router import buy_router
from bot.users.router import user_router
from bot.users.download_router import download_router


# Функция, которая настроит командное меню (дефолтное для всех пользователей)
async def set_commands():
    commands = [BotCommand(command='menu', description='Ваш профиль'),
                BotCommand(command='balance', description='Ваш баланс'),
                BotCommand(command='ref', description='Пригласить друга и получить запросы'),
                BotCommand(command='pay', description='Купить премиум')]
    await bot.set_my_commands(commands, BotCommandScopeDefault())


# Функция, которая выполнится когда бот запустится
async def start_bot():
    await set_commands()
    for admin_id in admins:
        try:
            await bot.send_message(admin_id, f'Я запущен🥳.')
        except:
            pass

    bot_info = await bot.get_me()
    logger.info(f"Бот успешно запущен. {bot_info.username}")


# Функция, которая выполнится когда бот завершит свою работу
async def stop_bot():
    try:
        for admin_id in admins:
            await bot.send_message(admin_id, 'Бот остановлен. За что?😔')
    except:
        pass
    logger.error("Бот остановлен!")


async def main():
    # регистрация роутеров
    dp.include_router(admin_router)
    dp.include_router(user_router)
    dp.include_router(buy_router)
    dp.include_router(download_router)

    # регистрация функций
    dp.startup.register(start_bot)
    dp.shutdown.register(stop_bot)

    # запуск бота в режиме long polling при запуске бот очищает все обновления, которые были за его моменты бездействия
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
