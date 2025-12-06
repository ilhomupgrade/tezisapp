"""Subscription helpers."""
import secrets
from typing import Sequence

from loguru import logger

from bot.dao.dao import SubscriptionDAO, PaymentDAO, UserDAO
from bot.database import async_session_maker

DEFAULT_SUBSCRIPTIONS = [
    {
        "name": "Team Basic",
        "description": "До 1 ручной сводки в день, автоматические отчёты",
        "price": 0,
        "duration_days": 0,
        "daily_summaries_limit": 1,
        "features": {"manual_limit": 1}
    },
    {
        "name": "Team Pro",
        "description": "Неограниченные отчёты и поддержка",
        "price": 4900,
        "duration_days": 30,
        "daily_summaries_limit": 50,
        "features": {"priority": True}
    }
]


async def ensure_default_subscriptions() -> None:
    """Populate default plans if table is empty."""
    async with async_session_maker() as session:
        plans = await SubscriptionDAO.find_all(session)
        if plans:
            return

        for plan in DEFAULT_SUBSCRIPTIONS:
            await SubscriptionDAO.add(session, **plan)
        await session.commit()
        logger.info("Default subscription plans created")


async def list_active_plans(session) -> Sequence:
    """List active subscription plans."""
    return await SubscriptionDAO.get_active_subscriptions(session)


async def create_payment_request(session, user_id: int, subscription) -> None:
    payment_id = secrets.token_hex(8)
    return await PaymentDAO.create_payment(
        session=session,
        user_id=user_id,
        subscription_id=subscription.id,
        amount=subscription.price,
        payment_id=payment_id
    )
