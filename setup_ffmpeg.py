#!/usr/bin/env python3
"""
Настройка FFmpeg для всего приложения
Этот файл должен быть импортирован первым
"""

import os
import subprocess
import sys
from loguru import logger

def setup_ffmpeg_early():
    """Настраивает FFmpeg в самом начале запуска приложения"""
    # Проверяем доступность FFmpeg и ffprobe
    ffmpeg_paths = ['/usr/bin/ffmpeg', '/usr/local/bin/ffmpeg', 'ffmpeg']
    ffprobe_paths = ['/usr/bin/ffprobe', '/usr/local/bin/ffprobe', 'ffprobe']
    
    ffmpeg_found = None
    ffprobe_found = None
    
    for path in ffmpeg_paths:
        try:
            subprocess.run([path, '-version'], capture_output=True, check=True)
            ffmpeg_found = path
            break
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue
            
    for path in ffprobe_paths:
        try:
            subprocess.run([path, '-version'], capture_output=True, check=True)
            ffprobe_found = path
            break
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue
    
    # Устанавливаем переменные окружения для pydub и moviepy
    if ffmpeg_found:
        os.environ['FFMPEG_BINARY'] = ffmpeg_found
    if ffprobe_found:
        os.environ['FFPROBE_BINARY'] = ffprobe_found
    
    # Проверяем доступность
    try:
        if ffmpeg_found and ffprobe_found:
            logger.info(f"FFmpeg переменные окружения установлены: {ffmpeg_found}, {ffprobe_found}")
            return True
        else:
            logger.warning("FFmpeg или ffprobe не найдены")
            return False
    except Exception as e:
        logger.warning(f"Ошибка при настройке FFmpeg: {e}")
        return False

# Выполняем настройку при импорте
if __name__ != "__main__":
    setup_ffmpeg_early() 