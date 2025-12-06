import aiohttp
import os
from urllib.parse import urlparse, parse_qs
from bot.config import settings


async def fetch_redirected_url(session, url):
    """Получает финальную ссылку для загрузки."""
    async with session.get(url, allow_redirects=False) as response:
        return response.headers.get('Location', url)


async def download_google_drive_file(session, url):
    """Загружает файл с Google Drive, если он соответствует требованиям."""
    result = {"status": "error", "message": "", "file_path": None}
    file_id = parse_qs(urlparse(url).query).get('id', [url.split('/')[-2]])[0]
    download_url = await fetch_redirected_url(session, f"https://drive.google.com/uc?export=download&id={file_id}")

    async with session.head(download_url) as response:
        if response.status != 200:
            result["message"] = f"Ошибка доступа к файлу: {response.status}"
            return result

        content_length = response.headers.get('Content-Length')
        if content_length and int(content_length) > 2 * 1024 * 1024 * 1024:
            result["message"] = "Размер файла превышает 2 GB."
            return result

        content_type = response.headers.get('Content-Type')
        if not content_type or not content_type.startswith(('audio/', 'video/')):
            result["message"] = "Файл не является аудио или видео."
            return result

    async with session.get(download_url) as response:
        if response.status != 200:
            result["message"] = f"Ошибка при загрузке файла: {response.status}"
            return result

        filename = response.headers.get('Content-Disposition', f"filename={file_id}.download").split("filename=")[
            1].strip('"')
        os.makedirs(settings.DOWNLOAD_DIR, exist_ok=True)
        file_path = os.path.join(settings.DOWNLOAD_DIR, filename)

        with open(file_path, "wb") as f:
            f.write(await response.read())

        msg_text = (f"Файл '{filename}' успешно загружен и он соответствует нужному формату. Приступаю к извлечению из "
                    f"него текста.")
        result.update({"status": "success",
                       "message": msg_text,
                       "file_path": filename})
        print(result)
    return result


async def download_google_drive_main(url):
    async with aiohttp.ClientSession() as session:
        return await download_google_drive_file(session, url)
