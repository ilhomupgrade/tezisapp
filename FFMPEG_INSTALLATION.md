# Установка FFmpeg для TezisBot

## Проблема
Если вы видите ошибку в логах:
```
Ошибка при обработке аудиофайла: Не удалось определить длительность файла: [Errno 2] No such file or directory: 'ffprobe'
```

Это означает, что на сервере не установлен FFmpeg, который необходим для работы с аудио и видео файлами.

## Решение

### Автоматическая установка (рекомендуется)
```bash
chmod +x install_ffmpeg.sh
./install_ffmpeg.sh
```

### Ручная установка

#### Ubuntu/Debian:
```bash
sudo apt update
sudo apt install -y ffmpeg
```

#### CentOS/RHEL:
```bash
sudo yum install -y ffmpeg
```

#### Alpine Linux:
```bash
sudo apk add ffmpeg
```

#### macOS (с Homebrew):
```bash
brew install ffmpeg
```

### Проверка установки
```bash
ffmpeg -version
ffprobe -version
```

## Что делает FFmpeg
- `ffmpeg` - конвертация и обработка медиафайлов
- `ffprobe` - получение информации о медиафайлах (длительность, кодек, размер и т.д.)

## После установки
После установки FFmpeg перезапустите бота:
```bash
# Если используете systemd
sudo systemctl restart your-bot-service

# Или если запускаете напрямую
pkill -f "python.*main.py"
python main.py
```

## Альтернативное решение
Если по каким-то причинам нельзя установить FFmpeg, код был модифицирован для работы с приблизительной оценкой длительности файлов, но это менее точный метод. 