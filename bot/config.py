import os
from typing import List

from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from loguru import logger
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    BASE_DIR: str = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    MAX_FILE_SIZE_MB: int = 25
    CHUNK_DURATION_MS: int = 5 * 60 * 1000  # 5 минут в миллисекундах
    TEXT_MODEL: str = 'gpt-4o'
    DOWNLOAD_DIR: str = f"{BASE_DIR}/bot/download"
    DOWNLOAD_PDF_DIR: str = f"{BASE_DIR}/bot/download_pdf"
    FONTS_DIR: str = f"{BASE_DIR}/bot/bot_utils/fonts"
    TELEGRAM_API_BASE: str = "https://api.telegram.org"
    BOT_TOKEN: str  # Требуется задать в .env
    PROVIDER_TOKEN: str  # Требуется задать в .env
    ADMIN_IDS: List[int] = []
    OPENAI_TOKEN: str  # Требуется задать в .env
    FORMAT_LOG: str = "{time:YYYY-MM-DD at HH:mm:ss} | {level} | {message}"
    LOG_ROTATION: str = "10 MB"
    DB_URL: str = f"sqlite+aiosqlite:///{BASE_DIR}/data/db.sqlite3"
    model_config = SettingsConfigDict(env_file=f"{BASE_DIR}/.env")


# Получаем параметры для загрузки переменных среды
settings = Settings()

# Инициализируем бота и диспетчер
session = AiohttpSession(
    api=TelegramAPIServer.from_base(settings.TELEGRAM_API_BASE)
)
bot = Bot(token=settings.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML),
          session=session)
dp = Dispatcher(storage=MemoryStorage())
admins = settings.ADMIN_IDS

log_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "log.txt")
logger.add(log_file_path, format=settings.FORMAT_LOG, level="INFO", rotation=settings.LOG_ROTATION)
database_url = settings.DB_URL
