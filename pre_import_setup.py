#!/usr/bin/env python3
"""
Настройка FFmpeg до всех импортов
Этот файл должен быть импортирован самым первым
"""

import os
import warnings
import sys

def setup_before_imports():
    """Настраивает FFmpeg до всех импортов"""
    import subprocess
    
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
    
    # Устанавливаем переменные окружения
    if ffmpeg_found:
        os.environ['FFMPEG_BINARY'] = ffmpeg_found
    if ffprobe_found:
        os.environ['FFPROBE_BINARY'] = ffprobe_found
    
    # Отключаем предупреждения pydub
    warnings.filterwarnings("ignore", category=RuntimeWarning, module="pydub.utils")
    warnings.filterwarnings("ignore", category=RuntimeWarning, module="pydub")
    
    # Также отключаем предупреждения для moviepy
    warnings.filterwarnings("ignore", category=RuntimeWarning, module="moviepy")
    
    # Отключаем все RuntimeWarning для pydub
    warnings.filterwarnings("ignore", message="Couldn't find ffmpeg or avconv")
    
    print(f"FFmpeg настроен до импортов: {ffmpeg_found}, {ffprobe_found}")

# Выполняем настройку при импорте
setup_before_imports() 