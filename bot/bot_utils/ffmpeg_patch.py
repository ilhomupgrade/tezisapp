#!/usr/bin/env python3
"""
Патч для pydub для использования правильных путей к FFmpeg
"""

import os
import subprocess
from loguru import logger

def find_ffmpeg_binaries():
    """Находит пути к ffmpeg и ffprobe"""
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
    
    return ffmpeg_found, ffprobe_found

def patch_pydub():
    """Патчит pydub для использования правильных путей к FFmpeg"""
    ffmpeg_path, ffprobe_path = find_ffmpeg_binaries()
    
    if not ffmpeg_path or not ffprobe_path:
        logger.warning("FFmpeg или ffprobe не найдены")
        return False
    
    try:
        # Устанавливаем переменные окружения
        os.environ['FFMPEG_BINARY'] = ffmpeg_path
        os.environ['FFPROBE_BINARY'] = ffprobe_path
        
        # Патчим pydub.utils.which
        import pydub.utils
        original_which = pydub.utils.which
        
        def custom_which(program):
            if program == 'ffprobe':
                return ffprobe_path
            elif program == 'ffmpeg':
                return ffmpeg_path
            else:
                return original_which(program)
        
        pydub.utils.which = custom_which
        
        # Дополнительный патч для pydub.utils.mediainfo
        import pydub.utils
        original_mediainfo = pydub.utils.mediainfo
        
        def custom_mediainfo(file_path):
            """Кастомная функция mediainfo с правильными путями к ffprobe"""
            try:
                result = subprocess.run(
                    [ffprobe_path, '-v', 'quiet', '-print_format', 'json', '-show_format', '-show_streams', file_path],
                    capture_output=True,
                    text=True,
                    check=True
                )
                return result.stdout
            except subprocess.CalledProcessError as e:
                logger.error(f"Ошибка при получении информации о медиафайле: {e}")
                raise
            except Exception as e:
                logger.error(f"Неожиданная ошибка при получении информации о медиафайле: {e}")
                raise
        
        pydub.utils.mediainfo = custom_mediainfo
        
        logger.info(f"Pydub успешно патчирован: ffmpeg={ffmpeg_path}, ffprobe={ffprobe_path}")
        return True
        
    except Exception as e:
        logger.error(f"Ошибка при патчинге pydub: {e}")
        return False

# Выполняем патч при импорте
if __name__ != "__main__":
    patch_pydub() 