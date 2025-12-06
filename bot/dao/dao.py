"""
Specific DAO implementations for each model.
Extends BaseDAO with model-specific methods.
"""
from datetime import datetime, timedelta
from typing import Optional, Sequence

from sqlalchemy import select, and_, update as sql_update
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from bot.dao.base import BaseDAO
from bot.dao.models import User, Chat, Summary, Message, Subscription, Payment


class UserDAO(BaseDAO):
    """Data Access Object for User model."""
    model = User

    @classmethod
    async def get_or_create_user(
        cls,
        session: AsyncSession,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        referral_id: Optional[int] = None
    ) -> tuple[User, bool]:
        """
        Get existing user or create new one.

        Returns:
            Tuple of (user, created) where created is True if user was just created
        """
        user = await cls.find_one_or_none(session, telegram_id=telegram_id)

        if user:
            return user, False

        user = await cls.add(
            session,
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            referral_id=referral_id
        )

        # Increment referrer's count
        if referral_id:
            await cls.increment_referral_count(session, referral_id)

        return user, True

    @classmethod
    async def increment_referral_count(
        cls,
        session: AsyncSession,
        telegram_id: int
    ) -> None:
        """Increment referral count for a user."""
        await cls.update(
            session,
            filter_by={"telegram_id": telegram_id},
            values={"referral_count": User.referral_count + 1}
        )

    @classmethod
    async def is_premium(
        cls,
        session: AsyncSession,
        telegram_id: int
    ) -> bool:
        """Check if user has active premium subscription."""
        user = await cls.find_one_or_none(session, telegram_id=telegram_id)
        if not user or not user.is_premium:
            return False

        if user.subscription_until and user.subscription_until > datetime.now():
            return True

        # Subscription expired, update user
        await cls.update(
            session,
            filter_by={"telegram_id": telegram_id},
            values={"is_premium": False}
        )
        return False

    @classmethod
    async def grant_premium(
        cls,
        session: AsyncSession,
        telegram_id: int,
        duration_days: int
    ) -> datetime:
        """Activate premium status for a user."""
        until = datetime.now() + timedelta(days=duration_days)
        await cls.update(
            session,
            filter_by={"telegram_id": telegram_id},
            values={
                "is_premium": True,
                "subscription_until": until
            }
        )
        return until


class ChatDAO(BaseDAO):
    """Data Access Object for Chat model."""
    model = Chat

    @classmethod
    async def get_or_create_chat(
        cls,
        session: AsyncSession,
        chat_id: int,
        chat_type: str,
        title: Optional[str] = None,
        username: Optional[str] = None,
        added_by_user_id: Optional[int] = None
    ) -> tuple[Chat, bool]:
        """
        Get existing chat or create new one.

        Returns:
            Tuple of (chat, created)
        """
        chat = await cls.find_one_or_none(session, chat_id=chat_id)

        if chat:
            # Update title if changed
            if title and title != chat.title:
                await cls.update(
                    session,
                    filter_by={"chat_id": chat_id},
                    values={"title": title}
                )
                chat.title = title
            return chat, False

        chat = await cls.add(
            session,
            chat_id=chat_id,
            chat_type=chat_type,
            title=title,
            username=username,
            added_by_user_id=added_by_user_id
        )
        return chat, True

    @classmethod
    async def get_active_chats_for_summary(
        cls,
        session: AsyncSession,
        target_time: str
    ) -> Sequence[Chat]:
        """Get all active chats that need summary at specific time."""
        query = select(cls.model).where(
            and_(
                cls.model.is_active == True,
                cls.model.auto_summary_enabled == True,
                cls.model.summary_time == target_time
            )
        )
        result = await session.execute(query)
        return result.scalars().all()


class SummaryDAO(BaseDAO):
    """Data Access Object for Summary model."""
    model = Summary

    @classmethod
    async def create_summary(
        cls,
        session: AsyncSession,
        chat_id: int,
        summary_text: str,
        key_points: Optional[str],
        action_items: Optional[str],
        sentiment: Optional[str],
        messages_analyzed: int,
        period_start: datetime,
        period_end: datetime,
        model_used: str,
        tokens_used: Optional[int] = None,
        generation_time: Optional[float] = None,
        summary_type: str = "scheduled",
        summary_message_id: Optional[int] = None
    ) -> Summary:
        """Create a new summary record."""
        return await cls.add(
            session,
            chat_id=chat_id,
            summary_text=summary_text,
            key_points=key_points,
            action_items=action_items,
            sentiment=sentiment,
            messages_analyzed=messages_analyzed,
            period_start=period_start,
            period_end=period_end,
            model_used=model_used,
            tokens_used=tokens_used,
            generation_time=generation_time,
            summary_type=summary_type,
            summary_message_id=summary_message_id
        )

    @classmethod
    async def get_recent_summaries(
        cls,
        session: AsyncSession,
        chat_id: int,
        limit: int = 10
    ) -> Sequence[Summary]:
        """Get recent summaries for a chat."""
        query = (
            select(cls.model)
            .where(cls.model.chat_id == chat_id)
            .order_by(cls.model.created_at.desc())
            .limit(limit)
        )
        result = await session.execute(query)
        return result.scalars().all()


class MessageDAO(BaseDAO):
    """Data Access Object for Message model."""
    model = Message

    @classmethod
    async def save_message(
        cls,
        session: AsyncSession,
        message_id: int,
        chat_id: int,
        user_id: int,
        username: Optional[str],
        text: Optional[str],
        message_type: str,
        message_date: datetime
    ) -> Message:
        """Save a message to the database."""
        return await cls.add(
            session,
            message_id=message_id,
            chat_id=chat_id,
            user_id=user_id,
            username=username,
            text=text,
            message_type=message_type,
            message_date=message_date
        )

    @classmethod
    async def get_messages_for_period(
        cls,
        session: AsyncSession,
        chat_id: int,
        start_date: datetime,
        end_date: datetime,
        limit: Optional[int] = None
    ) -> Sequence[Message]:
        """Get messages for a specific time period."""
        query = (
            select(cls.model)
            .where(
                and_(
                    cls.model.chat_id == chat_id,
                    cls.model.message_date >= start_date,
                    cls.model.message_date <= end_date,
                    cls.model.is_processed == False
                )
            )
            .order_by(cls.model.message_date.asc())
        )

        if limit:
            query = query.limit(limit)

        result = await session.execute(query)
        return result.scalars().all()

    @classmethod
    async def mark_as_processed(
        cls,
        session: AsyncSession,
        message_ids: list[int],
        summary_id: int
    ) -> None:
        """Mark messages as processed and link to summary."""
        query = (
            sql_update(cls.model)
            .where(cls.model.id.in_(message_ids))
            .values(
                is_processed=True,
                included_in_summary_id=summary_id
            )
        )
        await session.execute(query)
        await session.flush()


class SubscriptionDAO(BaseDAO):
    """Data Access Object for Subscription model."""
    model = Subscription

    @classmethod
    async def get_active_subscriptions(
        cls,
        session: AsyncSession
    ) -> Sequence[Subscription]:
        """Get all active subscription plans."""
        return await cls.find_all(session, is_active=True)


class PaymentDAO(BaseDAO):
    """Data Access Object for Payment model."""
    model = Payment

    @classmethod
    async def create_payment(
        cls,
        session: AsyncSession,
        user_id: int,
        subscription_id: int,
        amount: int,
        payment_id: str
    ) -> Payment:
        """Create a new payment record."""
        return await cls.add(
            session,
            user_id=user_id,
            subscription_id=subscription_id,
            amount=amount,
            payment_id=payment_id
        )

    @classmethod
    async def complete_payment(
        cls,
        session: AsyncSession,
        payment_id: str
    ) -> Optional[Payment]:
        """Mark payment as completed."""
        payment = await cls.find_one_or_none(session, payment_id=payment_id)
        if not payment:
            return None

        await cls.update(
            session,
            filter_by={"payment_id": payment_id},
            values={
                "status": "completed",
                "paid_at": datetime.now()
            }
        )

        return payment
