"""
Summarization service using OpenAI API.
Analyzes chat messages and generates intelligent summaries.
"""
import asyncio
import re
from datetime import datetime, timedelta
from typing import Optional, Callable, Awaitable

from openai import AsyncOpenAI
from loguru import logger

from bot.config import settings


class SummarizationService:
    """Service for generating AI-powered summaries of chat messages."""

    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value())
        self.model = settings.OPENAI_MODEL
        self.max_retries = settings.OPENAI_MAX_RETRIES
        self.retry_delay = settings.OPENAI_RETRY_DELAY

    async def _execute_with_retry(self, func: Callable[[], Awaitable[str]]) -> str:
        last_error = None
        for attempt in range(self.max_retries):
            try:
                return await func()
            except Exception as exc:
                last_error = exc
                if attempt == self.max_retries - 1:
                    logger.error(f"OpenAI request failed after {self.max_retries} attempts: {exc}")
                    raise
                delay = self.retry_delay * (attempt + 1)
                logger.warning(f"OpenAI error: {exc}. Повтор через {delay:.1f}с")
                await asyncio.sleep(delay)
        raise last_error  # pragma: no cover

    async def create_summary(
        self,
        messages_text: str,
        chat_title: Optional[str] = None,
        messages: list = None
    ) -> dict[str, str]:
        """
        Create comprehensive summary from chat messages.

        Args:
            messages_text: Combined text of all messages
            chat_title: Optional chat title for context
            messages: List of message objects for mapping

        Returns:
            Dictionary with summary components
        """
        start_time = datetime.now()

        try:
            # Run all analysis tasks in parallel
            tasks = [
                self._generate_summary(messages_text, chat_title),
                self._extract_key_points(messages_text),
                self._extract_action_items(messages_text),
                self._analyze_sentiment(messages_text)
            ]

            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Handle potential errors in individual tasks
            summary = results[0] if not isinstance(results[0], Exception) else "Не удалось создать резюме"
            key_points = results[1] if not isinstance(results[1], Exception) else None
            action_items = results[2] if not isinstance(results[2], Exception) else None
            sentiment = results[3] if not isinstance(results[3], Exception) else "Нейтральный"

            # Map topics to messages if available
            topic_messages = {}
            if messages and summary:
                topic_messages = self._map_topics_to_messages(summary, messages)

            generation_time = (datetime.now() - start_time).total_seconds()

            logger.info(f"✅ Summary generated in {generation_time:.2f}s")

            return {
                "summary": summary,
                "key_points": key_points,
                "action_items": action_items,
                "sentiment": sentiment,
                "topic_messages": topic_messages,
                "generation_time": generation_time
            }

        except Exception as e:
            logger.error(f"❌ Error creating summary: {e}")
            raise

    async def _generate_summary(
        self,
        messages_text: str,
        chat_title: Optional[str] = None
    ) -> str:
        """Generate main summary of the conversation."""
        context = f"Чат: {chat_title}\n\n" if chat_title else ""

        async def request():
            response = await self.client.chat.completions.create(
                model=self.model,
                temperature=0.6,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Вы аналитик деловой переписки. Сформулируйте основные темы "
                            "и укажите примерное количество сообщений в скобках."
                        )
                    },
                    {
                        "role": "user",
                        "content": f"{context}Сообщения:\n{messages_text}"
                    }
                ]
            )
            return response.choices[0].message.content.strip()

        return await self._execute_with_retry(request)

    def _map_topics_to_messages(self, summary: str, messages: list) -> dict:
        """Map topics to the most relevant message IDs using keyword search."""
        if not summary or not messages:
            return {}

        topic_messages: dict[str, int] = {}
        topics = [topic for topic in summary.split('\n') if topic.strip()]
        if not topics:
            return topic_messages

        normalized_messages = [
            ((msg.text or "").lower(), msg.message_id)
            for msg in messages
        ]

        def extract_keywords(topic_line: str) -> list[str]:
            # Remove counts in parentheses and split into words
            clean = re.sub(r"\([^)]*\)", "", topic_line).lower()
            words = re.findall(r"\w+", clean)
            keywords = [word for word in words if len(word) > 3]
            return keywords or words

        def keyword_forms(word: str) -> set[str]:
            forms = {word}
            if len(word) > 5:
                forms.add(word[:-1])
            if len(word) > 6:
                forms.add(word[:-2])
            return {form for form in forms if form}

        chunk_size = max(1, len(messages) // len(topics))

        for idx, topic in enumerate(topics):
            keywords = extract_keywords(topic)
            best_match_id = None
            best_score = 0

            for text, message_id in normalized_messages:
                if not text:
                    continue
                score = 0
                for word in keywords:
                    for form in keyword_forms(word):
                        if form and form in text:
                            score += 1
                            break
                if score > best_score:
                    best_match_id = message_id
                    best_score = score

            if not best_match_id:
                fallback_index = min(idx * chunk_size, len(messages) - 1)
                best_match_id = messages[fallback_index].message_id

            topic_messages[topic.strip()] = best_match_id

        return topic_messages

    async def _extract_key_points(self, messages_text: str) -> str:
        """Extract key points from the conversation."""
        async def request():
            response = await self.client.chat.completions.create(
                model=self.model,
                temperature=0.4,
                messages=[
                    {
                        "role": "system",
                        "content": "Перечислите ключевые выводы краткими фразами без эмодзи."
                    },
                    {
                        "role": "user",
                        "content": messages_text
                    }
                ]
            )
            return response.choices[0].message.content.strip()

        try:
            return await self._execute_with_retry(request)
        except Exception as e:
            logger.error(f"Error extracting key points: {e}")
            return None

    async def _extract_action_items(self, messages_text: str) -> Optional[str]:
        """Extract action items and tasks from the conversation."""
        async def request():
            response = await self.client.chat.completions.create(
                model=self.model,
                temperature=0.2,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Составьте список задач и исполнителей. Если задач нет, верните 'Нет задач'."
                        )
                    },
                    {
                        "role": "user",
                        "content": messages_text
                    }
                ]
            )
            return response.choices[0].message.content.strip()

        try:
            result = await self._execute_with_retry(request)
            return result if "нет" not in result.lower() else None
        except Exception as e:
            logger.error(f"Error extracting action items: {e}")
            return None

    async def _analyze_sentiment(self, messages_text: str) -> str:
        """Analyze the emotional tone of the conversation."""
        async def request():
            response = await self.client.chat.completions.create(
                model=self.model,
                temperature=0.2,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Определите общий тон беседы одним словом: Позитивный, Нейтральный, Негативный или Конструктивный."
                        )
                    },
                    {
                        "role": "user",
                        "content": messages_text
                    }
                ]
            )
            return response.choices[0].message.content.strip()

        try:
            return await self._execute_with_retry(request)
        except Exception as e:
            logger.error(f"Error analyzing sentiment: {e}")
            return "Нейтральный"

    def format_summary_message(
        self,
        summary: str,
        key_points: Optional[str],
        action_items: Optional[str],
        sentiment: str,
        messages_count: int,
        period_start: datetime,
        period_end: datetime,
        chat_id: int,
        messages: list,
        topic_messages: dict = None
    ) -> str:
        """
        Format summary as a beautiful Telegram message.

        Args:
            summary: Main summary text (topics with message counts)
            key_points: Key points text (not used in new format)
            action_items: Action items text (not used in new format)
            sentiment: Sentiment analysis result (not used in new format)
            messages_count: Number of messages analyzed
            period_start: Start of analyzed period
            period_end: End of analyzed period
            chat_id: Chat ID for creating message links
            messages: List of message objects
            topic_messages: Mapping of topics to message IDs

        Returns:
            Formatted HTML message
        """
        report_date = period_end.strftime('%d.%m.%Y')
        lines = [
            f"📆 <b>Что обсуждали за {report_date}</b>",
            ""
        ]

        if summary:
            lines.extend(self._format_topics(summary, messages, topic_messages, chat_id))
        else:
            lines.append("Данных для сводки недостаточно")

        lines.append("\n#\u200bdailysummary | поддержать команду")
        return "\n".join(lines)

    def _format_topics(self, summary: str, messages: list, topic_messages: dict, chat_id: int) -> list[str]:
        topics_block = []
        chat_link_id = str(chat_id).replace('-100', '')
        for topic in summary.split('\n'):
            clean_topic = topic.strip()
            if not clean_topic:
                continue
            count_match = re.search(r'\((\d+)\s+сообщени[йяе]\w*\)', clean_topic)
            message_id = topic_messages.get(clean_topic, messages[0].message_id if messages else 0)
            if count_match and message_id:
                msg_count = count_match.group(1)
                linked_topic = re.sub(
                    r'\((\d+)\s+сообщени[йяе]\w*\)',
                    f'(<a href="https://t.me/c/{chat_link_id}/{message_id}">{msg_count} сообщений</a>)',
                    clean_topic
                )
                topics_block.append(linked_topic)
            else:
                topics_block.append(clean_topic)
        return topics_block if topics_block else ["Темы не определены"]
