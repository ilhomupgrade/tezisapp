# 🚀 Быстрый старт TEZIS-SUM

Пошаговая инструкция для запуска бота за 5 минут.

## Шаг 1: Получите токены

### Telegram Bot Token

1. Откройте [@BotFather](https://t.me/BotFather) в Telegram
2. Отправьте `/newbot`
3. Следуйте инструкциям (имя бота, username)
4. Скопируйте токен (выглядит как `123456:ABC-DEF...`)

### OpenAI API Key

1. Зарегистрируйтесь на [platform.openai.com](https://platform.openai.com/)
2. Перейдите в [API Keys](https://platform.openai.com/api-keys)
3. Создайте новый ключ
4. Скопируйте ключ (начинается с `sk-...`)

### Ваш Telegram ID

1. Откройте [@userinfobot](https://t.me/userinfobot)
2. Скопируйте ваш ID (число, например `123456789`)

## Шаг 2: Установите зависимости

```bash
# Перейдите в директорию проекта
cd TEZIS-SUM

# Запустите автоматическую установку
chmod +x setup.sh
./setup.sh
```

Или вручную:

```bash
# Создайте виртуальное окружение
python3 -m venv venv

# Активируйте его
source venv/bin/activate  # Mac/Linux
# или
venv\Scripts\activate     # Windows

# Установите зависимости
pip install -r requirements.txt

# Создайте базу данных
alembic upgrade head
```

## Шаг 3: Настройте .env

Отредактируйте файл `.env`:

```bash
# Откройте в редакторе
nano .env
# или
code .env
# или любой другой редактор
```

Заполните обязательные поля:

```env
BOT_TOKEN=ваш_токен_от_botfather
OPENAI_API_KEY=ваш_ключ_openai
ADMIN_IDS=[ваш_telegram_id]
```

Например:

```env
BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
OPENAI_API_KEY=sk-proj-abc123...xyz
ADMIN_IDS=[123456789]
```

## Шаг 4: Запустите бота

```bash
# Убедитесь что venv активирован
source venv/bin/activate

# Запустите
python run.py
```

Вы должны увидеть:

```
✅ Configuration loaded successfully
✅ Database initialized successfully
✅ Bot commands set successfully
✅ Scheduler started. Next summary: 2024-11-20 18:00
✅ Bot started successfully!
```

## Шаг 5: Протестируйте бота

### В личных сообщениях:

1. Найдите вашего бота по username в Telegram
2. Нажмите Start или отправьте `/start`
3. Вы должны получить приветственное сообщение

### В группе:

1. Создайте тестовую группу в Telegram
2. Добавьте вашего бота в группу
3. **Важно:** Дайте боту права администратора
4. Напишите несколько сообщений
5. Отправьте `/summarize`

Бот создаст сводку ваших сообщений!

## Возможные проблемы

### Ошибка: "BOT_TOKEN cannot be empty"

**Решение:** Проверьте что вы правильно вставили токен в `.env`

### Ошибка: "Module not found"

**Решение:**

```bash
# Активируйте venv
source venv/bin/activate

# Переустановите зависимости
pip install -r requirements.txt
```

### Бот не отвечает в группе

**Решение:**
1. Убедитесь что бот - администратор группы
2. Проверьте что Group Privacy выключен у бота (в BotFather)

### "Not enough messages for summary"

**Решение:**
- Напишите больше сообщений (минимум 10 по умолчанию)
- Или измените настройку: `/set_min_messages 5`

## Следующие шаги

✅ **Готово!** Бот работает.

Теперь:
1. Прочитайте [README.md](README.md) для деталей
2. Изучите [ARCHITECTURE.md](ARCHITECTURE.md) для понимания структуры
3. Настройте расписание автосводок
4. Добавьте бота в рабочие чаты

## Команды для управления

```bash
# Запустить бота
make run

# Запустить тесты
make test

# Применить миграции
make upgrade

# Создать новую миграцию
make migrate

# Очистить кэш
make clean
```

## Остановка бота

Нажмите `Ctrl+C` в терминале где запущен бот.

---

**Нужна помощь?** [Создайте issue](https://github.com/yourusername/tezis-sum/issues)
