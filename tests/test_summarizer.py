"""
Tests for summarizer service.
"""
import pytest
from unittest.mock import AsyncMock, patch
from datetime import datetime
from types import SimpleNamespace

from bot.services.summarizer import SummarizationService


@pytest.fixture
def summarizer():
    """Create summarizer instance."""
    return SummarizationService()


@pytest.mark.asyncio
async def test_format_summary_message(summarizer):
    """Test summary message formatting."""
    message = summarizer.format_summary_message(
        summary="Обсуждение релиза (5 сообщений)",
        key_points="- Решение согласовано",
        action_items="- Подготовить отчёт",
        sentiment="Конструктивный",
        messages_count=100,
        period_start=datetime(2024, 1, 1, 9, 0),
        period_end=datetime(2024, 1, 1, 18, 0),
        chat_id=-100123,
        messages=[],
        topic_messages={}
    )

    assert "Что обсуждали" in message
    assert "Обсуждение релиза" in message
    assert "Конструктивный" not in message


@pytest.mark.asyncio
@patch('bot.services.summarizer.AsyncOpenAI')
async def test_create_summary_success(mock_openai, summarizer):
    """Test successful summary creation."""
    # Mock OpenAI response
    mock_response = AsyncMock()
    mock_response.choices = [
        AsyncMock(message=AsyncMock(content="Test summary"))
    ]

    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
    mock_openai.return_value = mock_client

    summarizer.client = mock_client

    # Test
    result = await summarizer.create_summary(
        messages_text="User1: Hello\nUser2: Hi there",
        chat_title="Test Chat"
    )

    assert "summary" in result
    assert "key_points" in result
    assert "action_items" in result
    assert "sentiment" in result


def test_messages_formatting(summarizer):
    """Test message list formatting."""
    from bot.dao.models import Message

    # Create mock messages
    messages = [
        Message(
            id=1,
            message_id=1,
            chat_id=-100123,
            user_id=123,
            username="user1",
            text="Hello world",
            message_type="text",
            message_date=datetime(2024, 1, 1, 12, 0)
        ),
        Message(
            id=2,
            message_id=2,
            chat_id=-100123,
            user_id=456,
            username="user2",
            text="Hi there",
            message_type="text",
            message_date=datetime(2024, 1, 1, 12, 5)
        )
    ]

    from bot.services.chat_analyzer import ChatAnalyzer
    analyzer = ChatAnalyzer()

    formatted = analyzer._format_messages_for_analysis(messages)

    assert "user1" in formatted
    assert "user2" in formatted
    assert "Hello world" in formatted
    assert "Hi there" in formatted


def test_topic_mapping_prefers_keyword_match(summarizer):
    """Ensure topics link to messages containing matching keywords."""
    messages = [
        SimpleNamespace(message_id=1, text="Привет всем, доброе утро"),
        SimpleNamespace(message_id=2, text="Обсуждаем еду и напитки"),
        SimpleNamespace(message_id=3, text="Спор про курение на балконе")
    ]

    summary = (
        "Приветствия и обращения (9 сообщений)\n"
        "Обсуждение курения (9 сообщений)"
    )

    mapping = summarizer._map_topics_to_messages(summary, messages)

    assert mapping["Приветствия и обращения (9 сообщений)"] == 1
    assert mapping["Обсуждение курения (9 сообщений)"] == 3
