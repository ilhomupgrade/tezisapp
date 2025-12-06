"""
Scheduler for automated summary generation.
Uses APScheduler for time-based task execution.
"""
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.database import async_session_maker
from bot.dao.dao import ChatDAO
from bot.services.chat_analyzer import ChatAnalyzer


class SummaryScheduler:
    """Scheduler for automated daily summaries."""

    def __init__(self):
        self.scheduler = AsyncIOScheduler(timezone=settings.TIMEZONE)
        self.chat_analyzer = ChatAnalyzer()

    async def process_scheduled_summaries(self, target_time: str):
        """
        Process all chats scheduled for summary at specific time.

        Args:
            target_time: Time in HH:MM format
        """
        logger.info(f"🕐 Processing scheduled summaries for {target_time}")

        async with async_session_maker() as session:
            try:
                # Get all chats that need summary at this time
                chats = await ChatDAO.get_active_chats_for_summary(
                    session=session,
                    target_time=target_time
                )

                if not chats:
                    logger.info("No chats scheduled for this time")
                    return

                logger.info(f"Found {len(chats)} chats to summarize")

                # Process each chat
                success_count = 0
                for chat in chats:
                    try:
                        result = await self.chat_analyzer.create_and_send_summary(
                            session=session,
                            chat_id=chat.chat_id,
                            hours_back=24,
                            summary_type="scheduled"
                        )

                        if result:
                            success_count += 1
                            logger.info(f"✅ Summary sent to {chat.title}")
                        else:
                            logger.info(f"⏭️  Skipped {chat.title} (not enough messages)")

                    except Exception as e:
                        logger.error(f"❌ Error processing chat {chat.chat_id}: {e}")
                        continue

                logger.success(
                    f"✅ Scheduled summaries complete: "
                    f"{success_count}/{len(chats)} successful"
                )

            except Exception as e:
                logger.error(f"❌ Error in scheduled summary processing: {e}")
            finally:
                await session.close()

    def start(self):
        """Start the scheduler."""
        try:
            # Parse summary time
            hour, minute = map(int, settings.SUMMARY_SCHEDULE_TIME.split(":"))

            # Add job for daily summaries
            self.scheduler.add_job(
                self.process_scheduled_summaries,
                trigger=CronTrigger(hour=hour, minute=minute, timezone=settings.TIMEZONE),
                args=[settings.SUMMARY_SCHEDULE_TIME],
                id="daily_summary",
                name="Daily Summary Generation",
                replace_existing=True
            )

            self.scheduler.start()
            logger.info(
                f"✅ Scheduler started. Daily summaries at {settings.SUMMARY_SCHEDULE_TIME} "
                f"({settings.TIMEZONE})"
            )

        except Exception as e:
            logger.error(f"❌ Failed to start scheduler: {e}")
            raise

    def stop(self):
        """Stop the scheduler."""
        try:
            if self.scheduler.running:
                self.scheduler.shutdown(wait=False)
                logger.info("✅ Scheduler stopped")
        except Exception as e:
            logger.error(f"❌ Error stopping scheduler: {e}")

    def get_next_run_time(self) -> datetime:
        """Get next scheduled run time."""
        job = self.scheduler.get_job("daily_summary")
        return job.next_run_time if job else None


# Global scheduler instance
scheduler = SummaryScheduler()
