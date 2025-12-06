"""
Main bot file - entry point for TEZIS-SUM bot.
Initializes all components and starts the bot.
"""
import asyncio

from aiogram.types import BotCommand, BotCommandScopeDefault, BotCommandScopeAllGroupChats
from aiogram.exceptions import TelegramConflictError
from loguru import logger

from bot.config import bot, dp, settings
from bot.database import init_db, close_db

# Import handlers
from bot.handlers.users import start, summarize, subscription
from bot.handlers.groups import message_collector, member_events

# Import middlewares
from bot.middlewares.logging import LoggingMiddleware
from bot.middlewares.rate_limit import RateLimitMiddleware

# Import scheduler
from bot.core.scheduler import scheduler
from bot.services.subscription import ensure_default_subscriptions


async def set_commands():
    """Set bot commands for different scopes."""
    try:
        # Commands for private chats
        private_commands = [
            BotCommand(command="start", description="Начать работу с ботом"),
            BotCommand(command="help", description="Справка по использованию"),
        ]
        await bot.set_my_commands(private_commands, BotCommandScopeDefault())

        # Commands for group chats
        group_commands = [
            BotCommand(command="sum", description="Создать сводку"),
            BotCommand(command="help", description="Помощь"),
        ]
        await bot.set_my_commands(group_commands, BotCommandScopeAllGroupChats())

        logger.info("✅ Bot commands set successfully")
    except Exception as e:
        logger.error(f"❌ Failed to set commands: {e}")


async def on_startup():
    """
    Actions to perform on bot startup.
    """
    logger.info("🚀 Starting TEZIS-SUM bot...")

    # Initialize database
    await init_db()

    # Ensure default subscription plans exist
    await ensure_default_subscriptions()

    # Set commands
    await set_commands()

    # Start scheduler
    scheduler.start()
    next_run = scheduler.get_next_run_time()
    logger.info(f"📅 Next scheduled summary: {next_run}")

    # Notify admins
    for admin_id in settings.ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                "<b>Tezis запущен</b>\n\n"
                f"Следующая автоматическая сводка: {settings.SUMMARY_SCHEDULE_TIME} МСК\n\n"
                "Справка: /help"
            )
        except Exception as e:
            logger.warning(f"Failed to notify admin {admin_id}: {e}")

    logger.success("✅ Bot started successfully!")


async def on_shutdown():
    """
    Actions to perform on bot shutdown.
    """
    logger.info("⏹️  Shutting down TEZIS-SUM bot...")

    # Stop scheduler
    scheduler.stop()

    # Close database
    await close_db()

    # Notify admins
    for admin_id in settings.ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                "<b>Tezis остановлен</b>"
            )
        except Exception as e:
            logger.warning(f"Failed to notify admin {admin_id}: {e}")

    # Close bot session
    await bot.session.close()

    logger.info("✅ Bot shutdown complete")


async def main():
    """Main bot function."""
    try:
        # Register middlewares
        rate_limiter = RateLimitMiddleware(
            limit=settings.RATE_LIMIT_REQUESTS,
            period=settings.RATE_LIMIT_PERIOD
        )
        dp.message.middleware(rate_limiter)
        dp.callback_query.middleware(rate_limiter)
        dp.message.middleware(LoggingMiddleware())

        # Register routers
        # User handlers
        dp.include_router(start.router)
        dp.include_router(summarize.router)
        dp.include_router(subscription.router)

        # Group handlers
        dp.include_router(member_events.router)
        dp.include_router(message_collector.router)  # Should be last

        # Register startup/shutdown hooks
        dp.startup.register(on_startup)
        dp.shutdown.register(on_shutdown)

        # Start polling
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types()
        )

    except TelegramConflictError as conflict:
        logger.error(
            "❌ Запуск остановлен: обнаружен другой экземпляр бота. "
            "Остановите предыдущий процесс или отключите polling."
        )
        logger.debug(f"Conflict details: {conflict}")
    except Exception as e:
        logger.error(f"❌ Fatal error in main: {e}")
        raise
    finally:
        await on_shutdown()


if __name__ == "__main__":
    asyncio.run(main())
