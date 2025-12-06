# Руководство по развертыванию TezisBot на Ubuntu сервере

## Предварительные требования

### Системные требования
- Ubuntu 20.04 LTS или новее
- Python 3.11+
- Минимум 2GB RAM
- 10GB свободного места на диске

### Необходимые пакеты
```bash
sudo apt update
sudo apt install -y python3.11 python3.11-venv python3.11-dev
sudo apt install -y git curl wget
sudo apt install -y ffmpeg  # для работы с аудио/видео
sudo apt install -y build-essential  # для компиляции некоторых Python пакетов
```

## Пошаговое развертывание

### 1. Подготовка сервера

```bash
# Обновляем систему
sudo apt update && sudo apt upgrade -y

# Создаем пользователя для бота (рекомендуется)
sudo adduser tezisbot
sudo usermod -aG sudo tezisbot
sudo su - tezisbot
```

### 2. Клонирование проекта

```bash
# Переходим в домашнюю директорию
cd ~

# Клонируем проект (замените на ваш репозиторий)
git clone https://github.com/your-username/TezisBot.git
cd TezisBot

# Или если у вас есть архив с проектом
# wget https://your-domain.com/TezisBot.zip
# unzip TezisBot.zip
# cd TezisBot
```

### 3. Настройка Python окружения

```bash
# Создаем виртуальное окружение
python3.11 -m venv myenv

# Активируем виртуальное окружение
source myenv/bin/activate

# Обновляем pip
pip install --upgrade pip

# Устанавливаем зависимости
pip install -r requirements.txt
```

### 4. Настройка конфигурации

```bash
# Создаем файл .env
nano .env
```

Содержимое файла `.env`:
```env
BOT_TOKEN=your_bot_token_here
ADMIN_IDS=[123456789,987654321]
OPENAI_TOKEN=your_openai_token_here
PROVIDER_TOKEN=your_provider_token_here
```

### 5. Настройка базы данных

```bash
# Создаем директорию для данных
mkdir -p data

# Инициализируем Alembic
alembic init migration

# Применяем миграции
alembic upgrade head
```

### 6. Создание необходимых директорий

```bash
# Создаем директории для загрузок
mkdir -p bot/download
mkdir -p bot/download_pdf

# Устанавливаем права доступа
chmod 755 bot/download
chmod 755 bot/download_pdf
```

### 7. Настройка systemd сервиса

```bash
# Создаем файл сервиса
sudo nano /etc/systemd/system/tezisbot.service
```

Содержимое файла сервиса:
```ini
[Unit]
Description=TezisBot Telegram Bot
After=network.target

[Service]
Type=simple
User=tezisbot
Group=tezisbot
WorkingDirectory=/home/tezisbot/TezisBot
Environment=PATH=/home/tezisbot/TezisBot/myenv/bin
ExecStart=/home/tezisbot/TezisBot/myenv/bin/python -m bot.main
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

### 8. Запуск сервиса

```bash
# Перезагружаем systemd
sudo systemctl daemon-reload

# Включаем автозапуск
sudo systemctl enable tezisbot

# Запускаем сервис
sudo systemctl start tezisbot

# Проверяем статус
sudo systemctl status tezisbot

# Просмотр логов
sudo journalctl -u tezisbot -f
```

## Альтернативные способы запуска

### Способ 1: Через screen (для тестирования)

```bash
# Устанавливаем screen
sudo apt install screen

# Создаем новую сессию
screen -S tezisbot

# Активируем виртуальное окружение и запускаем бота
source myenv/bin/activate
python -m bot.main

# Отключаемся от сессии (Ctrl+A, затем D)
# Для подключения обратно: screen -r tezisbot
```

### Способ 2: Через tmux

```bash
# Устанавливаем tmux
sudo apt install tmux

# Создаем новую сессию
tmux new-session -d -s tezisbot

# Подключаемся к сессии
tmux attach-session -t tezisbot

# Запускаем бота
source myenv/bin/activate
python -m bot.main

# Отключаемся (Ctrl+B, затем D)
# Для подключения обратно: tmux attach-session -t tezisbot
```

### Способ 3: Через nohup

```bash
# Запускаем в фоне
nohup python -m bot.main > bot.log 2>&1 &

# Проверяем процесс
ps aux | grep python

# Просмотр логов
tail -f bot.log
```

## Мониторинг и обслуживание

### Просмотр логов

```bash
# Логи systemd
sudo journalctl -u tezisbot -f

# Логи приложения
tail -f bot/log.txt

# Логи с ротацией
sudo journalctl -u tezisbot --since "1 hour ago"
```

### Управление сервисом

```bash
# Остановка
sudo systemctl stop tezisbot

# Перезапуск
sudo systemctl restart tezisbot

# Перезагрузка конфигурации
sudo systemctl reload tezisbot

# Проверка статуса
sudo systemctl status tezisbot
```

### Обновление бота

```bash
# Останавливаем сервис
sudo systemctl stop tezisbot

# Переходим в директорию проекта
cd /home/tezisbot/TezisBot

# Получаем обновления
git pull origin main

# Активируем виртуальное окружение
source myenv/bin/activate

# Обновляем зависимости
pip install -r requirements.txt

# Применяем миграции базы данных
alembic upgrade head

# Запускаем сервис
sudo systemctl start tezisbot
```

## Устранение неполадок

### Частые проблемы

1. **Ошибка с правами доступа**
```bash
sudo chown -R tezisbot:tezisbot /home/tezisbot/TezisBot
chmod +x start_bot.sh
```

2. **Проблемы с зависимостями**
```bash
# Пересоздаем виртуальное окружение
rm -rf myenv
python3.11 -m venv myenv
source myenv/bin/activate
pip install -r requirements.txt
```

3. **Проблемы с базой данных**
```bash
# Проверяем миграции
alembic current
alembic history

# Принудительно применяем миграции
alembic upgrade head --force
```

4. **Проблемы с логами**
```bash
# Очищаем старые логи
sudo journalctl --vacuum-time=7d

# Проверяем место на диске
df -h
```

### Проверка работоспособности

```bash
# Проверяем статус сервиса
sudo systemctl status tezisbot

# Проверяем логи на ошибки
sudo journalctl -u tezisbot --since "10 minutes ago" | grep ERROR

# Проверяем подключение к базе данных
python3 -c "
import sqlite3
conn = sqlite3.connect('data/db.sqlite3')
print('База данных доступна')
conn.close()
"

# Проверяем доступность файлов
ls -la bot/download/
ls -la bot/download_pdf/
```

## Безопасность

### Настройка файрвола

```bash
# Устанавливаем ufw
sudo apt install ufw

# Разрешаем SSH
sudo ufw allow ssh

# Разрешаем HTTP/HTTPS если нужно
sudo ufw allow 80
sudo ufw allow 443

# Включаем файрвол
sudo ufw enable
```

### Настройка SSL (если используется веб-интерфейс)

```bash
# Устанавливаем certbot
sudo apt install certbot

# Получаем сертификат
sudo certbot certonly --standalone -d your-domain.com
```

## Резервное копирование

### Автоматическое резервное копирование

```bash
# Создаем скрипт резервного копирования
nano backup.sh
```

Содержимое скрипта:
```bash
#!/bin/bash
BACKUP_DIR="/home/tezisbot/backups"
DATE=$(date +%Y%m%d_%H%M%S)
PROJECT_DIR="/home/tezisbot/TezisBot"

# Создаем директорию для бэкапов
mkdir -p $BACKUP_DIR

# Создаем бэкап базы данных
cp $PROJECT_DIR/data/db.sqlite3 $BACKUP_DIR/db_$DATE.sqlite3

# Создаем бэкап конфигурации
tar -czf $BACKUP_DIR/config_$DATE.tar.gz -C $PROJECT_DIR .env bot/config.py

# Удаляем старые бэкапы (старше 7 дней)
find $BACKUP_DIR -name "*.sqlite3" -mtime +7 -delete
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete

echo "Backup completed: $DATE"
```

```bash
# Делаем скрипт исполняемым
chmod +x backup.sh

# Добавляем в cron для ежедневного выполнения
crontab -e
# Добавляем строку: 0 2 * * * /home/tezisbot/backup.sh
```

## Заключение

После выполнения всех шагов ваш бот должен успешно работать на Ubuntu сервере. Основные команды для управления:

- `sudo systemctl start tezisbot` - запуск
- `sudo systemctl stop tezisbot` - остановка
- `sudo systemctl restart tezisbot` - перезапуск
- `sudo systemctl status tezisbot` - проверка статуса
- `sudo journalctl -u tezisbot -f` - просмотр логов

Не забудьте настроить мониторинг и регулярное резервное копирование для обеспечения стабильной работы бота. 