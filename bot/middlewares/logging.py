"""
Logging middleware for tracking bot activity.
"""
from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update
from loguru import logger


class LoggingMiddleware(BaseMiddleware):
    """Middleware for logging all incoming updates."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        """Log incoming update and handle it."""
        update: Update = data.get("event_update")

        if update.message:
            msg = update.message
            logger.info(
                f"📨 Message from {msg.from_user.id} "
                f"in chat {msg.chat.id} ({msg.chat.type}): "
                f"{msg.text[:50] if msg.text else '[media]'}"
            )
        elif update.callback_query:
            cb = update.callback_query
            logger.info(
                f"🔘 Callback from {cb.from_user.id}: {cb.data}"
            )

        return await handler(event, data)
