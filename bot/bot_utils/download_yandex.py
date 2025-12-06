import asyncio
import os
import yadisk
import aiofiles
from bot.config import settings


async def download_file_from_yandex_disk(public_key):
    result = {
        "status": "error",
        "message": "",
        "file_path": None
    }

    try:
        # Создаем асинхронный клиент Яндекс.Диска
        async with yadisk.AsyncClient() as y:
            # Получаем информацию о публичном ресурсе
            resource = await y.get_public_meta(public_key)

            # Проверяем тип файла
            if resource.mime_type.startswith('audio/') or resource.mime_type.startswith('video/'):
                # Проверяем размер файла (меньше 2 ГБ)
                if resource.size < 2 * 1024 * 1024 * 1024:
                    # Создаем папку для загрузки, если не существует
                    os.makedirs(settings.DOWNLOAD_DIR, exist_ok=True)

                    # Полный путь для сохранения файла
                    output_path = os.path.join(settings.DOWNLOAD_DIR, resource.name)

                    # Скачиваем файл
                    async with aiofiles.open(output_path, 'wb') as f:
                        await y.download_public(public_key, f)

                    result["status"] = "success"
                    result["message"] = (f"Файл '{resource.name}' успешно загружен и он соответствует нужному формату."
                                         f"Приступаю к извлечению из него текста.")
                    result["file_path"] = resource.name
                else:
                    result["message"] = "Размер файла превышает 2 ГБ. Загрузка отменена."
            else:
                result["message"] = "Файл не является аудио или видео. Загрузка отменена."
    except yadisk.exceptions.PathNotFoundError:
        result["message"] = "Файл не найден. Проверьте правильность публичной ссылки."
    except yadisk.exceptions.ForbiddenError:
        result["message"] = "Доступ к файлу запрещен. Возможно, он больше не является публичным."
    except Exception as e:
        result["message"] = f"Произошла ошибка при скачивании файла: {str(e)}"

    return result