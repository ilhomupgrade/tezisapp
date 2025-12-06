import os
import asyncio
from pathlib import Path
from typing import Optional
from loguru import logger
from moviepy.editor import VideoFileClip
from pydub import AudioSegment
from openai import AsyncOpenAI
import concurrent.futures

from pydub.utils import mediainfo

from bot.bot_utils.pdf_creator import generate_pdf
from bot.bot_utils.tezis import meeting_minutes
from bot.config import settings, bot
from bot.dao.dao import UserDAO
from bot.users.keyboards.inline_kb import main_keyboard

from bot.users.schemas import TelegramIDModel
import aiofiles


# Настройка логгера с ротацией и хранением
logger.add(
    "logs/transcriber_{time}.log",
    rotation="1 day",
    retention="30 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
    backtrace=True,
    diagnose=True
)


class AudioTranscriber:
    def __init__(self, api_key: str, duration_limit: int):
        """Инициализация AudioTranscriber с API-ключом и оптимальным количеством потоков."""
        self.duration_limit = duration_limit
        self.client = AsyncOpenAI(api_key=api_key)
        self.video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv'}
        self.executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=min(os.cpu_count() * 2, 8)
        )
        self.processing_semaphore = asyncio.Semaphore(4)
        logger.info("AudioTranscriber инициализирован: {workers} рабочих потоков",
                    workers=self.executor._max_workers)

    async def extract_audio(self, video_path: str, user_id: int) -> str:
        """Извлечение аудио из видеофайла."""
        temp_audio_path = Path(f"temp_audio_{hash(video_path)}.mp3")
        logger.debug("Начало извлечения аудио из {video}", video=video_path)

        try:
            await asyncio.get_event_loop().run_in_executor(
                self.executor,
                self._extract_audio_sync,
                video_path,
                str(temp_audio_path)
            )
            logger.info("Успешно извлечено аудио: {source} → {target}",
                        source=video_path, target=temp_audio_path)
    
            await bot.send_message(chat_id=user_id, text="Аудио успешно извлечено 🥳")
            return str(temp_audio_path)
        except Exception as e:
            logger.error("Ошибка извлечения аудио: {error}", error=str(e))
            raise

    @staticmethod
    def _extract_audio_sync(video_path: str, temp_audio_path: str):
        """Синхронное извлечение аудио из видео."""
        with VideoFileClip(video_path, audio_buffersize=200000) as video:
            if not video.audio:
                raise ValueError("В видеофайле отсутствует аудиопоток")
            video.audio.write_audiofile(temp_audio_path, verbose=False, logger=None)

    @staticmethod
    async def get_audio_duration(file_path: str) -> int:
        """Получает длительность аудио/видео файла в минутах.

        Args:
            file_path (str): Путь к файлу аудио или видео

        Returns:
            int: Длительность в минутах, округленная до ближайшей минуты

        Raises:
            ValueError: Если не удалось определить длительность файла
        """
        try:
            # Сначала пробуем через moviepy для видео
            file_ext = Path(file_path).suffix.lower()
            if file_ext in {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv'}:
                with VideoFileClip(file_path) as video:
                    duration_seconds = video.duration
            else:
                # Для аудио используем mediainfo
                audio_info = mediainfo(file_path)
                if 'duration' not in audio_info:
                    # Запасной вариант через pydub если mediainfo не сработал
                    audio = AudioSegment.from_file(file_path)
                    duration_seconds = len(audio) / 1000.0
                else:
                    duration_seconds = float(audio_info['duration'])

            # Преобразование в минуты, округление вверх
            duration_minutes = int(round(duration_seconds / 60 + 0.5))
            logger.debug(
                "Определена длительность файла {file}: {minutes} минут",
                file=file_path,
                minutes=duration_minutes
            )
            return duration_minutes

        except Exception as e:
            logger.error(
                "Ошибка определения длительности файла {file}: {error}",
                file=file_path,
                error=str(e)
            )
            raise ValueError(f"Не удалось определить длительность файла: {str(e)}")

    def is_video_file(self, file_path: str) -> bool:
        """Проверка, является ли файл видеофайлом."""
        return Path(file_path).suffix.lower() in self.video_extensions

    async def transcribe_audio(self, file_path: str, user_id: int, duration_limit: int, withMessages: bool = True) -> str:
        """Транскрибация аудио файла."""
        async with self.processing_semaphore:
            try:
                # Определение длины аудио
                duration = await self.get_audio_duration(file_path)
                logger.info('Audio duration: %s' % duration)
                if duration > duration_limit:
                    text = (
                        f"У вас недостаточно минут для транскрибации этого файла. Сейчас на вашем балансе "
                        f"{duration_limit} минут, в то время как для обработки этого файла требуется минимум "
                        f"{duration} минут.\n\nПожалуйста, пополните свой баланс и вернитесь, когда будут доступны "
                        f"необходимые минуты.")

                    await bot.send_message(chat_id=user_id, text=text, reply_markup=main_keyboard(user_id))
                    logger.warning("Файл {file} превышает допустимую длину.", file=file_path)
                    return f"Файл {file_path} превышает допустимую длину."

                logger.debug("Начало транскрибации файла {file}", file=file_path)

                async with aiofiles.open(file_path, "rb") as audio_file:
                    audio_data = await audio_file.read()

                # Попробуем несколько раз получить аудио и произвести транскрибацию, если возникнет ошибка таймаута
                retries = 5
                for attempt in range(retries):
                    try:
                        result = await self.client.audio.transcriptions.create(
                            file=("audio.mp3", audio_data),
                            model="whisper-1",
                            response_format="text",
                            language="ru",
                            temperature=0.1
                        )
                        break  # Если успешно, выходим из цикла
                    except Exception as e:
                        if attempt < retries - 1:
                            logger.warning(f"Попытка {attempt + 1} не удалась, повторяем... Ошибка: {e}")
                            continue
                        else:
                            raise  # Если все попытки не удались, выбрасываем исключение

                # Отдаём результат
                logger.info("Транскрибация завершена для файла {file}", file=file_path)
                if withMessages:
                    await bot.send_message(chat_id=user_id, text="Файл успешно транскрибирован! 🥳")
                return result
            except Exception as e:
                logger.error("Ошибка транскрибации файла {file}: {error}", file=file_path, error=str(e))

                if withMessages:
                    await bot.send_message(chat_id=user_id, text=f"Ошибка транскрибации файла: {e}")
                raise

    async def refine_transcription(self, raw_text: str, user_id: int, withMessages: bool = True) -> str:
        """Улучшение транскрипции текста."""
        async with self.processing_semaphore:
            try:
                logger.debug("Начало улучшения текста транскрипции")
                response = await self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": self._get_system_prompt()},
                        {"role": "user", "content": self._get_user_prompt(raw_text)}
                    ],
                    temperature=0.1
                )

                if withMessages:
                    await bot.send_message(chat_id=user_id, text="Текст успешно улучшен! 🥳")
                return response.choices[0].message.content.strip()
            except Exception as e:
                logger.error("Ошибка улучшения текста: {error}", error=str(e))
                await bot.send_message(chat_id=user_id, text=f"Ошибка улучшения текста: {e}")
                raise

    @staticmethod
    def _get_system_prompt() -> str:
        """Системный промпт для улучшения текста."""
        return (
            "Вы — профессиональный редактор текста. "
            "Исправьте текст, сделайте его стилистически корректным и удобным для чтения. Ничего не додумывай "
            "и не воображай даже если текст маленький. Следуй задаче!"
        )

    @staticmethod
    def _get_user_prompt(raw_text: str) -> str:
        """Пользовательский промпт для улучшения текста."""
        return (
            f"Исправьте текст:\n\n{raw_text}\n\n"
            "Требования:\n"
            "- Исправьте ошибки;\n"
            "- Разбейте на логичные абзацы;\n"
            "- Диалоги оформляйте с новой строки;\n"
            "- Разделяйте реплики участников на отдельные строки."
        )

    async def process_audio_chunk(self, chunk: AudioSegment, chunk_index: int, user_id: int, session) -> Optional[str]:
        """Обработка одного аудиофрагмента."""
        chunk_path = Path(f"temp_chunk_{chunk_index}_{hash(chunk)}.mp3")
        logger.debug("Обработка аудиофрагмента {index}", index=chunk_index)
        await bot.send_message(chat_id=user_id, text=f"Обработка фрагмента {chunk_index} 🛠")

        try:
            chunk.export(chunk_path, format="mp3")
            user_info = await UserDAO.find_one_or_none(session=session, filters=TelegramIDModel(telegram_id=user_id))
            raw_text = await self.transcribe_audio(str(chunk_path), user_id=user_id, duration_limit=user_info.balance_min, withMessages=False)
            return await self.refine_transcription(raw_text, user_id=user_id, withMessages=False)
        except Exception as e:
            logger.error("Ошибка обработки фрагмента {index}: {error}", index=chunk_index, error=str(e))
            await bot.send_message(chat_id=user_id, text=f"Ошибка обработки фрагмента {chunk_index}: {e}")
            return None
        finally:
            chunk_path.unlink(missing_ok=True)

    async def process_large_audio(self, file_path: str, user_id: int, session, chunk_duration_ms: int = 60000) -> str:
        """Обработка больших аудиофайлов по частям."""
        logger.info("Обработка большого аудиофайла {file}", file=file_path)
        audio = AudioSegment.from_file(file_path)
        chunks = [audio[i:i + chunk_duration_ms] for i in range(0, len(audio), chunk_duration_ms)]

        tasks = [self.process_audio_chunk(chunk, i, user_id, session) for i, chunk in enumerate(chunks)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        valid_results = [r for r in results if isinstance(r, str) and r.strip()]
        if not valid_results:
            raise ValueError("Обработка фрагментов завершилась без результатов.")

        logger.info("Обработка завершена: обработано {chunks} фрагментов", chunks=len(valid_results))
        await bot.send_message(chat_id=user_id,
                               text=f"Обработка завершена. Обработано {len(valid_results)} фрагментов.")
        return "\n".join(valid_results)

    async def process_file(self, input_file: str, user_id: int, session, max_file_size_mb: int = 25,
                           chunk_duration_ms: int = 60000) -> str:
        """Обработка аудио/видео файла."""
        logger.info("Начало обработки файла {file}", file=input_file)
        start_time = asyncio.get_event_loop().time()

        duration = await self.get_audio_duration(input_file)

        if duration > self.duration_limit:
            text = (
                f"У вас недостаточно минут для транскрибации этого файла. Сейчас на вашем балансе "
                f"{self.duration_limit} минут, в то время как для обработки этого файла требуется минимум "
                f"{duration} минут.\n\nПожалуйста, пополните свой баланс и вернитесь, когда будут доступны "
                f"необходимые минуты."
            )
            await bot.send_message(chat_id=user_id, text=text, reply_markup=main_keyboard(user_id))
            logger.warning("Файл {file} превышает допустимую длину.", file=input_file)
            return settings.BOT_TOKEN

        try:
            audio_file = await self.extract_audio(input_file, user_id) if self.is_video_file(input_file) else input_file
            
            file_size_mb = Path(audio_file).stat().st_size / (1024 * 1024)

            logger.info(f"File size: {file_size_mb} MB")
            logger.info(f"Max file size: {max_file_size_mb} MB")
            logger.info(f"Будет использоваться процесс обработки больших файлов: {file_size_mb > max_file_size_mb}")

            if file_size_mb > max_file_size_mb:
                result = await self.process_large_audio(audio_file, user_id, session, chunk_duration_ms)
            else:
                user_info = await UserDAO.find_one_or_none(session=session, filters=TelegramIDModel(telegram_id=user_id))
                raw_text = await self.transcribe_audio(audio_file, user_id, duration_limit=user_info.balance_min)
                result = await self.refine_transcription(raw_text, user_id)

            logger.info("Обработка файла завершена за {time:.2f} секунд",
                        time=asyncio.get_event_loop().time() - start_time)
            await bot.send_message(chat_id=user_id, text="Файл успешно обработан!")

            if result:
                await UserDAO.update_limit(session=session, telegram_id=user_id, decrement=duration)
                await UserDAO.increase_asked_min(session=session, telegram_id=user_id, increment=duration)
            return result
        finally:
            if audio_file != input_file:
                Path(audio_file).unlink(missing_ok=True)


async def main_extract_text(input_file: str, author_name: str, user_id: int, duration_limit: int, session) -> dict | None:
    """Главная функция с улучшенной обработкой ошибок, логированием и удалением файла."""
    logger.info("Начало процесса извлечения текста для пользователя {user}", user=user_id)
    start_time = asyncio.get_event_loop().time()
    try:
        # Создание экземпляра обработчика аудио
        transcriber = AudioTranscriber(api_key=settings.OPENAI_TOKEN, duration_limit=duration_limit)

        # Процесс извлечения текста из аудиофайла
        result = await transcriber.process_file(
            input_file=input_file,
            max_file_size_mb=settings.MAX_FILE_SIZE_MB,
            chunk_duration_ms=settings.CHUNK_DURATION_MS,
            user_id=user_id,
            session=session
        )

        if result == settings.BOT_TOKEN:
            return None

        # Генерация информации для PDF
        pdf_info = await meeting_minutes(result)

        # Генерация PDF
        pdf_path = generate_pdf(data=pdf_info, author_name=author_name, user_id=user_id)

        # Логирование времени выполнения
        process_time = asyncio.get_event_loop().time() - start_time
        logger.info("Извлечение текста завершено за {time:.2f} секунд",
                    time=process_time)

        return pdf_path

    except Exception as e:
        logger.error("Ошибка извлечения текста для пользователя {user}: {error}",
                     user=user_id, error=str(e))
        raise

    finally:
        # Удаление входного файла после завершения всех операций
        try:
            if os.path.exists(input_file):
                os.remove(input_file)
                logger.info("Файл {file} успешно удален.", file=input_file)
            else:
                logger.warning("Файл {file} не найден для удаления.", file=input_file)
        except Exception as e:
            logger.error("Не удалось удалить файл {file}: {error}",
                         file=input_file, error=str(e))
