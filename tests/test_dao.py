"""
Tests for DAO layer.
"""
import pytest
from datetime import datetime

from bot.dao.dao import UserDAO, ChatDAO, MessageDAO


@pytest.mark.asyncio
async def test_user_creation(test_session):
    """Test user creation."""
    user, created = await UserDAO.get_or_create_user(
        session=test_session,
        telegram_id=123456789,
        username="testuser",
        first_name="Test",
        last_name="User"
    )

    assert created is True
    assert user.telegram_id == 123456789
    assert user.username == "testuser"


@pytest.mark.asyncio
async def test_user_get_existing(test_session):
    """Test getting existing user."""
    # Create user
    await UserDAO.get_or_create_user(
        session=test_session,
        telegram_id=123456789,
        username="testuser"
    )

    # Get same user
    user, created = await UserDAO.get_or_create_user(
        session=test_session,
        telegram_id=123456789,
        username="testuser"
    )

    assert created is False
    assert user.telegram_id == 123456789


@pytest.mark.asyncio
async def test_chat_creation(test_session):
    """Test chat creation."""
    chat, created = await ChatDAO.get_or_create_chat(
        session=test_session,
        chat_id=-100123456789,
        chat_type="supergroup",
        title="Test Group"
    )

    assert created is True
    assert chat.chat_id == -100123456789
    assert chat.title == "Test Group"
    assert chat.auto_summary_enabled is True


@pytest.mark.asyncio
async def test_message_save(test_session):
    """Test message saving."""
    # Create chat first
    await ChatDAO.get_or_create_chat(
        session=test_session,
        chat_id=-100123456789,
        chat_type="supergroup",
        title="Test Group"
    )

    # Save message
    message = await MessageDAO.save_message(
        session=test_session,
        message_id=12345,
        chat_id=-100123456789,
        user_id=123456789,
        username="testuser",
        text="Test message",
        message_type="text",
        message_date=datetime.now()
    )

    assert message.message_id == 12345
    assert message.text == "Test message"


@pytest.mark.asyncio
async def test_premium_check(test_session):
    """Test premium status check."""
    # Create user without premium
    user, _ = await UserDAO.get_or_create_user(
        session=test_session,
        telegram_id=123456789,
        username="testuser"
    )

    is_premium = await UserDAO.is_premium(
        session=test_session,
        telegram_id=123456789
    )

    assert is_premium is False
