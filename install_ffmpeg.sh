#!/bin/bash

echo "Установка FFmpeg..."

# Определяем тип системы
if command -v apt-get &> /dev/null; then
    echo "Обнаружена система на базе Debian/Ubuntu"
    apt update
    apt install -y ffmpeg
elif command -v yum &> /dev/null; then
    echo "Обнаружена система на базе CentOS/RHEL"
    yum install -y ffmpeg
elif command -v apk &> /dev/null; then
    echo "Обнаружена система Alpine Linux"
    apk add ffmpeg
elif command -v brew &> /dev/null; then
    echo "Обнаружена система macOS с Homebrew"
    brew install ffmpeg
else
    echo "Не удалось определить тип системы. Попробуйте установить FFmpeg вручную."
    echo "Для Ubuntu/Debian: sudo apt install ffmpeg"
    echo "Для CentOS/RHEL: sudo yum install ffmpeg"
    echo "Для Alpine: sudo apk add ffmpeg"
    exit 1
fi

# Проверяем установку
if command -v ffmpeg &> /dev/null; then
    echo "✅ FFmpeg успешно установлен!"
    ffmpeg -version | head -n 1
else
    echo "❌ Ошибка установки FFmpeg"
    exit 1
fi 