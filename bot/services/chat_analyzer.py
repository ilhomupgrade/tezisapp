"""
Chat analyzer service.
Fetches and processes messages from Telegram chats.
"""
from datetime import datetime, timedelta
from typing import Optional

from aiogram.types import Chat as TelegramChat
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from bot.config import bot, settings
from bot.dao.dao import MessageDAO, ChatDAO
from bot.services.summarizer import SummarizationService


class ChatAnalyzer:
    """Service for analyzing chat messages and creating summaries."""

    def __init__(self):
        self.summarizer = SummarizationService()

    async def fetch_chat_history(
        self,
        chat_id: int,
        limit: int = 1000
    ) -> list[dict]:
        """
        Fetch recent messages from a chat.

        Args:
            chat_id: Telegram chat ID
            limit: Maximum number of messages to fetch

        Returns:
            List of message dictionaries
        """
        try:
            messages = []
            last_message_id = None

            # Fetch messages in batches (Telegram API limitation)
            while len(messages) < limit:
                batch_size = min(100, limit - len(messages))

                # Note: This requires bot to be admin in the chat
                # We'll implement proper message collection in handlers
                logger.info(f"Would fetch {batch_size} messages from chat {chat_id}")
                break  # Placeholder - actual implementation in message handlers

            return messages

        except Exception as e:
            logger.error(f"Error fetching chat history: {e}")
            return []

    async def analyze_stored_messages(
        self,
        session: AsyncSession,
        chat_id: int,
        hours_back: int = 24
    ) -> Optional[dict]:
        """
        Analyze messages stored in database for a specific period.

        Args:
            session: Database session
            chat_id: Chat ID to analyze
            hours_back: How many hours back to analyze

        Returns:
            Analysis result dictionary or None if not enough messages
        """
        try:
            # Calculate time range
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=hours_back)

            # Fetch messages from database
            messages = await MessageDAO.get_messages_for_period(
                session=session,
                chat_id=chat_id,
                start_date=start_time,
                end_date=end_time,
                limit=settings.MAX_MESSAGES_PER_DAY
            )

            if not messages:
                logger.info(f"No messages found for chat {chat_id} in last {hours_back}h")
                return None

            # Get minimum messages threshold
            chat = await ChatDAO.find_one_or_none(session, chat_id=chat_id)
            min_messages = chat.min_messages_for_summary if chat else 10

            if len(messages) < min_messages:
                logger.info(
                    f"Not enough messages for summary: {len(messages)} < {min_messages}"
                )
                return None

            # Format messages for analysis
            messages_text = self._format_messages_for_analysis(messages)

            # Get chat info
            chat_title = chat.title if chat else None

            # Generate summary
            summary_data = await self.summarizer.create_summary(
                messages_text=messages_text,
                chat_title=chat_title,
                messages=messages
            )

            return {
                "summary": summary_data["summary"],
                "key_points": summary_data["key_points"],
                "action_items": summary_data["action_items"],
                "sentiment": summary_data["sentiment"],
                "topic_messages": summary_data.get("topic_messages", {}),
                "messages_count": len(messages),
                "message_ids": [msg.id for msg in messages],
                "messages": messages,  # Pass messages for link generation
                "period_start": start_time,
                "period_end": end_time,
                "generation_time": summary_data["generation_time"]
            }

        except Exception as e:
            logger.error(f"Error analyzing stored messages: {e}")
            return None

    def _format_messages_for_analysis(self, messages: list) -> str:
        """
        Format messages for AI analysis.

        Args:
            messages: List of Message objects

        Returns:
            Formatted text string
        """
        formatted = []

        for msg in messages:
            # Format timestamp
            time_str = msg.message_date.strftime("%H:%M")

            # Format username
            username = msg.username or f"User_{msg.user_id}"

            # Format message text
            text = msg.text or f"[{msg.message_type}]"

            formatted.append(f"[{time_str}] {username}: {text}")

        return "\n".join(formatted)

    async def create_and_send_summary(
        self,
        session: AsyncSession,
        chat_id: int,
        hours_back: int = 24,
        summary_type: str = "scheduled"
    ) -> Optional[int]:
        """
        Analyze chat, create summary, and send it to the chat.

        Args:
            session: Database session
            chat_id: Chat ID
            hours_back: Hours to analyze
            summary_type: Type of summary (scheduled/manual/on_demand)

        Returns:
            Message ID of sent summary or None
        """
        try:
            # Analyze messages
            analysis = await self.analyze_stored_messages(
                session=session,
                chat_id=chat_id,
                hours_back=hours_back
            )

            if not analysis:
                return None

            # Get chat info for title
            chat = await ChatDAO.find_one_or_none(session, chat_id=chat_id)

            # Format summary message
            message_text = self.summarizer.format_summary_message(
                summary=analysis["summary"],
                key_points=analysis["key_points"],
                action_items=analysis["action_items"],
                sentiment=analysis["sentiment"],
                messages_count=analysis["messages_count"],
                period_start=analysis["period_start"],
                period_end=analysis["period_end"],
                chat_id=chat_id,
                messages=analysis["messages"],
                topic_messages=analysis.get("topic_messages", {})
            )

            # Send summary to chat
            sent_message = await bot.send_message(
                chat_id=chat_id,
                text=message_text,
                parse_mode='HTML',
                disable_web_page_preview=True
            )

            # Save summary to database
            from bot.dao.dao import SummaryDAO

            summary = await SummaryDAO.create_summary(
                session=session,
                chat_id=chat_id,
                summary_text=analysis["summary"],
                key_points=analysis["key_points"],
                action_items=analysis["action_items"],
                sentiment=analysis["sentiment"],
                messages_analyzed=analysis["messages_count"],
                period_start=analysis["period_start"],
                period_end=analysis["period_end"],
                model_used=settings.OPENAI_MODEL,
                generation_time=analysis["generation_time"],
                summary_type=summary_type,
                summary_message_id=sent_message.message_id
            )

            # Mark messages as processed
            await MessageDAO.mark_as_processed(
                session=session,
                message_ids=analysis["message_ids"],
                summary_id=summary.id
            )

            logger.success(
                f"✅ Summary sent to chat {chat_id} "
                f"({analysis['messages_count']} messages)"
            )

            return sent_message.message_id

        except Exception as e:
            logger.error(f"❌ Error creating and sending summary: {e}")
            return None
