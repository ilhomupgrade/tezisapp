import os
import re
from aiogram import F, Router
from aiogram.types import Message, Document
from loguru import logger
from bot.bot_utils.download_google import download_google_drive_main
from bot.bot_utils.download_yandex import download_file_from_yandex_disk
from bot.config import settings
from bot.database import connection
from bot.dao.dao import UserDAO
from bot.users.utils import process_audio_file

download_router = Router()


@download_router.message(F.text)
@connection()
async def check_link(message: Message, session, **kwargs):
    link = message.text.strip()
    pattern = r"^https://(?:drive\.google\.com|yadi\.sk|disk\.yandex\.ru)/.*$"
    duration_limit = await UserDAO.find_now_limit(session=session, telegram_id=message.from_user.id)
    if re.match(pattern, link):
        await message.answer(f"✅ Ссылка принята: {link}. Начинаю анализ и загрузку файла.")
        try:
            if 'yandex' in link or 'yadi' in link:
                data = await download_file_from_yandex_disk(public_key=link)
            elif 'google' in link:
                data = await download_google_drive_main(link)
            else:
                await message.answer(
                    "🚫 Некорректная ссылка. Пожалуйста, убедитесь, что она начинается с 'https://' и ведет на "
                    "Google Диск или Яндекс Диск."
                )
                return

            if data.get('status') == 'success':
                file_path = os.path.normpath(os.path.join(settings.DOWNLOAD_DIR, data.get('file_path')))
                await process_audio_file(file_path=file_path, message=message, duration_limit=duration_limit, session=session)
            else:
                await message.answer("🚫 Не удалось загрузить файл по предоставленной ссылке.")
        except Exception as e:
            logger.error(f"Ошибка при загрузке файла по ссылке: {e}")
            await message.answer("Произошла ошибка при загрузке файла. Пожалуйста, попробуйте снова позже.")
    else:
        await message.answer(
            "🚫 Некорректная ссылка. Пожалуйста, убедитесь, что она начинается с 'https://' и ведет на "
            "Google Диск или Яндекс Диск."
        )


@download_router.message(F.voice)
@connection()
async def handle_voice_message(message: Message, session, **kwargs):
    voice = message.voice
    file_info = await message.bot.get_file(voice.file_id)
    file_path = os.path.normpath(file_info.file_path)  # Это будет абсолютный путь к файлу
    duration_limit = await UserDAO.find_now_limit(session=session, telegram_id=message.from_user.id)

    try:
        await message.answer("🎙️ Голосовое сообщение успешно получено. Начинаю обработку...")
        await process_audio_file(file_path=file_path, message=message, duration_limit=duration_limit, session=session)
    except Exception as e:
        logger.error(f"Ошибка при обработке голосового сообщения: {e}")
        await message.answer("Произошла ошибка при обработке голосового сообщения. Пожалуйста, попробуйте снова позже.")


@download_router.message(F.video)
@connection()
async def handle_video_message(message: Message, session, **kwargs):
    video = message.video
    file_info = await message.bot.get_file(video.file_id)
    file_path = os.path.normpath(file_info.file_path)  # Это будет абсолютный путь к файлу
    duration_limit = await UserDAO.find_now_limit(session=session, telegram_id=message.from_user.id)

    try:
        await message.answer("🎥 Видео успешно получено. Начинаю обработку...")
        await process_audio_file(file_path=file_path, message=message, duration_limit=duration_limit, session=session)
    except Exception as e:
        logger.error(f"Ошибка при обработке видеофайла: {e}")
        await message.answer("Произошла ошибка при обработке видеофайла. Пожалуйста, попробуйте снова позже.")


@download_router.message(F.audio)
@connection()
async def handle_voice_message(message: Message, session, **kwargs):
    audio = message.audio
    file_info = await message.bot.get_file(audio.file_id)
    file_path = os.path.normpath(file_info.file_path)  # Это будет абсолютный путь к файлу
    duration_limit = await UserDAO.find_now_limit(session=session, telegram_id=message.from_user.id)
    try:
        await message.answer("🎙️ Аудио-сообщение успешно получено. Начинаю обработку...")
        await process_audio_file(file_path=file_path, message=message, duration_limit=duration_limit, session=session)
    except Exception as e:
        logger.error(f"Ошибка при обработке аудио сообщения: {e}")
        await message.answer("Произошла ошибка при обработке аудио сообщения. Пожалуйста, попробуйте снова позже.")


@download_router.message(F.document)
@connection()
async def handle_audio_document(message: Message, session, **kwargs):
    document: Document = message.document
    duration_limit = await UserDAO.find_now_limit(session=session, telegram_id=message.from_user.id)

    # Проверяем MIME-тип и расширение файла
    mime_type = str(document.mime_type).lower()
    logger.info(f'Формат файла: {mime_type}')
    # file_extension = os.path.splitext(document.file_name)[1].lower()

    if mime_type.startswith("video") or mime_type.startswith("audio"):
        await message.answer("🎵 Аудиофайл обнаружен. Начинаю обработку...")
        
        try:
            # Попробуем несколько раз получить файл, если возникнет ошибка таймаута
            retries = 5
            for attempt in range(retries):
                try:
                    file_info = await message.bot.get_file(document.file_id, request_timeout=180)  # Увеличиваем время ожидания
                    break  # Если успешно, выходим из цикла
                except Exception as e:
                    if attempt < retries - 1:
                        logger.warning(f"Попытка {attempt + 1} не удалась, повторяем... Ошибка: {e}")
                        continue
                    else:
                        raise  # Если все попытки не удались, выбрасываем исключение

            file_path = os.path.normpath(file_info.file_path)
            await process_audio_file(file_path=file_path, message=message, duration_limit=duration_limit,
                                        session=session)
            await message.answer("🎵 Аудиофайл успешно получен и обработан.")
        except Exception as e:
            logger.error(f"Ошибка при обработке аудиофайла: {e}")
            await message.answer("Произошла ошибка при обработке аудиофайла. Пожалуйста, попробуйте снова позже.")
    else:
        await message.answer("🚫 Пожалуйста, отправьте поддерживаемый аудиофайл (MP3, M4A и т.д.) для обработки.")
