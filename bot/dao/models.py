"""
Database models for TEZIS-SUM bot.
Defines tables for users, chats, summaries, and subscriptions.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, String, Text, Boolean, Integer, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.database import Base


class User(Base):
    """User model for bot users."""
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(255))
    first_name: Mapped[Optional[str]] = mapped_column(String(255))
    last_name: Mapped[Optional[str]] = mapped_column(String(255))

    # Subscription
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False)
    subscription_until: Mapped[Optional[datetime]]
    daily_summaries_count: Mapped[int] = mapped_column(Integer, default=0)

    # Referral
    referral_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    referral_count: Mapped[int] = mapped_column(Integer, default=0)

    def __repr__(self) -> str:
        return f"User(id={self.id}, telegram_id={self.telegram_id}, username={self.username})"


class Chat(Base):
    """Chat model for groups/channels where bot is active."""
    __tablename__ = "chats"

    chat_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    chat_type: Mapped[str] = mapped_column(String(50))  # group, supergroup, channel
    title: Mapped[Optional[str]] = mapped_column(String(255))
    username: Mapped[Optional[str]] = mapped_column(String(255))

    # Settings
    auto_summary_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    summary_time: Mapped[str] = mapped_column(String(5), default="18:00")  # HH:MM
    min_messages_for_summary: Mapped[int] = mapped_column(Integer, default=10)

    # Admin
    added_by_user_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    def __repr__(self) -> str:
        return f"Chat(id={self.id}, chat_id={self.chat_id}, title={self.title})"


class Summary(Base):
    """Summary model for storing chat summaries."""
    __tablename__ = "summaries"

    chat_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("chats.chat_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Summary content
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)
    key_points: Mapped[Optional[str]] = mapped_column(Text)
    action_items: Mapped[Optional[str]] = mapped_column(Text)
    sentiment: Mapped[Optional[str]] = mapped_column(String(50))

    # Metadata
    messages_analyzed: Mapped[int] = mapped_column(Integer)
    period_start: Mapped[datetime]
    period_end: Mapped[datetime]

    # Generation info
    model_used: Mapped[str] = mapped_column(String(50))
    tokens_used: Mapped[Optional[int]] = mapped_column(Integer)
    generation_time: Mapped[Optional[float]]  # seconds

    # Message reference
    summary_message_id: Mapped[Optional[int]] = mapped_column(BigInteger)

    # Type
    summary_type: Mapped[str] = mapped_column(
        String(20),
        default="scheduled"
    )  # scheduled, manual, on_demand

    def __repr__(self) -> str:
        return f"Summary(id={self.id}, chat_id={self.chat_id}, type={self.summary_type})"


class Message(Base):
    """Message model for tracking processed messages."""
    __tablename__ = "messages"

    message_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    chat_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("chats.chat_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    username: Mapped[Optional[str]] = mapped_column(String(255))

    # Content
    text: Mapped[Optional[str]] = mapped_column(Text)
    message_type: Mapped[str] = mapped_column(String(50), default="text")  # text, photo, video, etc.

    # Metadata
    message_date: Mapped[datetime] = mapped_column(nullable=False, index=True)
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)
    included_in_summary_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("summaries.id", ondelete="SET NULL")
    )

    def __repr__(self) -> str:
        return f"Message(id={self.id}, message_id={self.message_id}, chat_id={self.chat_id})"


class Subscription(Base):
    """Subscription plans and pricing."""
    __tablename__ = "subscriptions"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)

    # Pricing
    price: Mapped[int] = mapped_column(Integer, nullable=False)  # in rubles
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)

    # Limits
    daily_summaries_limit: Mapped[int] = mapped_column(Integer, default=10)
    features: Mapped[Optional[dict]] = mapped_column(JSON)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    def __repr__(self) -> str:
        return f"Subscription(name={self.name}, price={self.price}, days={self.duration_days})"


class Payment(Base):
    """Payment history."""
    __tablename__ = "payments"

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.telegram_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    subscription_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("subscriptions.id", ondelete="SET NULL")
    )

    # Payment details
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    payment_id: Mapped[str] = mapped_column(String(255), unique=True)
    payment_provider: Mapped[str] = mapped_column(String(50), default="yookassa")

    # Status
    status: Mapped[str] = mapped_column(String(50), default="pending")  # pending, completed, failed
    paid_at: Mapped[Optional[datetime]]

    def __repr__(self) -> str:
        return f"Payment(id={self.id}, user_id={self.user_id}, amount={self.amount}, status={self.status})"
