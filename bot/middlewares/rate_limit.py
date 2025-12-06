"""Rate limit middleware to prevent command abuse."""
from collections import defaultdict, deque
from datetime import datetime
from typing import Callable, Awaitable, Dict, Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from loguru import logger


class RateLimitMiddleware(BaseMiddleware):
    """Simple in-memory rate limiter based on user identifier."""

    def __init__(self, limit: int, period: int):
        self.limit = limit
        self.period = period
        self._buckets: Dict[int, deque[float]] = defaultdict(deque)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        user_id = self._extract_user_id(event)
        if not user_id or self.limit <= 0:
            return await handler(event, data)

        now = datetime.now().timestamp()
        bucket = self._buckets[user_id]

        while bucket and now - bucket[0] > self.period:
            bucket.popleft()

        if len(bucket) >= self.limit:
            logger.warning(f"Rate limit hit for user {user_id}")
            await self._notify(event)
            return None

        bucket.append(now)
        return await handler(event, data)

    @staticmethod
    def _extract_user_id(event: TelegramObject) -> int | None:
        if isinstance(event, Message) and event.from_user:
            return event.from_user.id
        if isinstance(event, CallbackQuery) and event.from_user:
            return event.from_user.id
        return None

    @staticmethod
    async def _notify(event: TelegramObject) -> None:
        text = (
            "Запросы выполняются слишком часто. "
            "Повторите попытку через минуту."
        )
        if isinstance(event, Message):
            await event.answer(text)
        elif isinstance(event, CallbackQuery):
            await event.answer(text, show_alert=True)
