from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message, FSInputFile
import os
from loguru import logger

from bot.bot_utils.extract_audio import main_extract_text
from bot.config import bot
from bot.dao.dao import UserDAO, PromocodesDao
from bot.users.keyboards.inline_kb import main_keyboard


async def process_audio_file(message: Message, file_path: str, duration_limit: int, session):
    try:
        # Шаг 1: Получение пути к PDF через main_extract_text
        file_path_pdf = await main_extract_text(
            input_file=file_path,
            author_name=message.from_user.full_name,
            user_id=message.from_user.id,
            duration_limit=duration_limit,
            session=session
        )
        if file_path_pdf is None:
            return
        file_path_pdf = str(file_path_pdf)
        if file_path_pdf:
            # Шаг 2: Отправка PDF файла
            balance_now = await UserDAO.find_now_limit(session=session, telegram_id=message.from_user.id)

            await message.answer("Ваш PDF файл готов. Отправляю...")

            # Проверяем существование файла перед отправкой
            if os.path.exists(file_path_pdf):
                try:
                    # Отправляем PDF файл пользователю, используя FSInputFile
                    pdf_file = FSInputFile(path=file_path_pdf)
                    text = (
                        f'В рамках транскрипции с вашего баланса было списано <b>{duration_limit - balance_now}</b> '
                        f'минут. \nТекущий баланс минут: {balance_now}. \n'
                        f'Спасибо, что выбрали наш сервис! Мы ценим ваше доверие!')

                    await bot.send_document(chat_id=message.chat.id,
                                            document=pdf_file,
                                            caption=text,
                                            reply_markup=main_keyboard(message.from_user.id))
                    logger.success("PDF файл был успешно отправлен.")
                except TelegramBadRequest as e:
                    await message.answer(f"Ошибка при отправке файла: {str(e)}")
                    logger.error(f"Ошибка при отправке файла: {str(e)}")

                # Шаг 3: Удаление файла после отправки
                try:
                    os.remove(file_path_pdf)
                    logger.success("PDF файл был успешно удален.")
                except Exception as e:
                    logger.error(f"Не удалось удалить файл: {str(e)}")
            else:
                await message.answer("Файл не найден.")
                logger.error(f"Файл не найден: {file_path_pdf}")
        else:
            await message.answer("Не удалось извлечь текст из аудио/видео файла.")

    except Exception as e:
        await message.answer("Произошла ошибка при обработке аудиофайла. Пожалуйста, попробуйте снова позже.")
        logger.error(f"Ошибка при обработке аудиофайла: {str(e)}")


def get_refer_id_or_none(command_args, user_id):
    if command_args:
        try:
            ref_id = int(command_args)
            if ref_id > 0 and ref_id != user_id:
                return ref_id
            else:
                return None
        except Exception as e:
            print(f'Error while parsing command_args: {e}')
            return command_args
    return None

        
# Функция для получения скидки пользователя
async def get_user_discount(user_id: int, session):
    # Получаем промокоды, которые применил пользователь
    user_promocodes = await PromocodesDao.get_user_activated_promocodes(session=session, user_id=user_id)

    # Получаем суммарную скидку, которую получил пользователь
    total_discount = sum(promocode.discount for promocode in user_promocodes) / 100

    if total_discount > 1:
        total_discount = 1

    return total_discount