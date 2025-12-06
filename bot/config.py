"""
Configuration module for TEZIS-SUM bot.
Uses Pydantic for settings validation and environment variable management.
"""
import os
from typing import List
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from loguru import logger


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Paths
    BASE_DIR: Path = Field(default_factory=lambda: Path(__file__).parent.parent)
    DATA_DIR: Path = Field(default_factory=lambda: Path(__file__).parent.parent / "data")
    LOGS_DIR: Path = Field(default_factory=lambda: Path(__file__).parent.parent / "logs")

    # Telegram Bot
    BOT_TOKEN: SecretStr = Field(..., description="Telegram Bot API token")
    ADMIN_IDS: List[int] = Field(default_factory=list, description="List of admin user IDs")

    # OpenAI
    OPENAI_API_KEY: SecretStr = Field(..., description="OpenAI API key")
    OPENAI_MODEL: str = Field(default="gpt-4o-mini", description="OpenAI model to use")
    OPENAI_MAX_RETRIES: int = Field(default=3, description="Max retries for OpenAI requests")
    OPENAI_RETRY_DELAY: float = Field(default=1.5, description="Base delay between retries (seconds)")

    # Database
    DB_URL: str = Field(
        default="sqlite+aiosqlite:///data/db.sqlite3",
        description="Database connection URL"
    )

    # Summarization Settings
    MAX_MESSAGES_PER_DAY: int = Field(
        default=1000,
        description="Maximum messages to analyze per day"
    )
    SUMMARY_SCHEDULE_TIME: str = Field(
        default="18:00",
        description="Time to send daily summaries (HH:MM format)"
    )
    TIMEZONE: str = Field(
        default="Europe/Moscow",
        description="Timezone for scheduling"
    )

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = Field(default=10, description="Max requests per period")
    RATE_LIMIT_PERIOD: int = Field(default=60, description="Period in seconds")

    # Logging
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FILE: str = Field(default="logs/bot.log", description="Log file path")
    LOG_ROTATION: str = Field(default="10 MB", description="Log rotation size")
    LOG_FORMAT: str = Field(
        default="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
        description="Log message format"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    @field_validator("BOT_TOKEN", "OPENAI_API_KEY")
    @classmethod
    def validate_secrets(cls, v: SecretStr, info) -> SecretStr:
        """Validate that critical secrets are not empty."""
        if not v or not v.get_secret_value():
            raise ValueError(f"{info.field_name} cannot be empty")
        return v

    @field_validator("ADMIN_IDS", mode="before")
    @classmethod
    def parse_admin_ids(cls, v):
        """Parse admin IDs from string or list."""
        if isinstance(v, str):
            # Remove brackets and split by comma
            v = v.strip("[]").replace(" ", "")
            if v:
                return [int(x) for x in v.split(",")]
            return []
        return v

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Create necessary directories
        self.DATA_DIR.mkdir(exist_ok=True)
        self.LOGS_DIR.mkdir(exist_ok=True)


# Initialize settings
try:
    settings = Settings()
except Exception as e:
    print(f"❌ Configuration error: {e}")
    print("💡 Make sure .env file exists with all required variables")
    raise

# Configure logger
log_path = settings.BASE_DIR / settings.LOG_FILE
logger.add(
    log_path,
    format=settings.LOG_FORMAT,
    level=settings.LOG_LEVEL,
    rotation=settings.LOG_ROTATION,
    compression="zip",
    retention="30 days"
)

# Initialize bot and dispatcher
bot = Bot(
    token=settings.BOT_TOKEN.get_secret_value(),
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)

dp = Dispatcher(storage=MemoryStorage())

# Database URL for SQLAlchemy
database_url = settings.DB_URL.replace(
    "data/db.sqlite3",
    str(settings.DATA_DIR / "db.sqlite3")
)

logger.info("✅ Configuration loaded successfully")
logger.info(f"📁 Base directory: {settings.BASE_DIR}")
logger.info(f"🤖 Bot mode: {'Admin' if settings.ADMIN_IDS else 'Public'}")
logger.info(f"🧠 AI Model: {settings.OPENAI_MODEL}")
