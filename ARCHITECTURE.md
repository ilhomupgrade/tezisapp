# 🏛️ Архитектура TEZIS-SUM

## Философия дизайна

TEZIS-SUM построен на принципах:
- **Elegance over complexity** - простые, понятные решения
- **Separation of Concerns** - каждый модуль отвечает за своё
- **Fail-fast with grace** - ошибки обрабатываются явно
- **Testability by design** - код легко тестировать
- **Performance through async** - асинхронность везде, где нужно

## Слои архитектуры

```
┌─────────────────────────────────────────┐
│         Telegram Bot API                │
│      (aiogram 3 handlers)               │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│         Handlers Layer                  │
│  (commands, events, message collection) │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│         Services Layer                  │
│    (ChatAnalyzer, Summarizer)           │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│         Data Access Layer (DAO)         │
│      (database operations)              │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│           Database                      │
│     (SQLite / PostgreSQL)               │
└─────────────────────────────────────────┘
```

### Слой 1: Handlers

**Ответственность**: Обработка входящих событий от Telegram

```python
# Типы handlers:
- users/       # Команды в личных чатах (/start, /help)
- groups/      # Команды в группах (/summarize, /settings)
- groups/      # События (бот добавлен/удален)
- groups/      # Сбор сообщений для анализа
```

**Принципы**:
- Handlers должны быть thin - только валидация и вызов сервисов
- Не содержат бизнес-логику
- Не работают с БД напрямую

### Слой 2: Services

**Ответственность**: Бизнес-логика приложения

#### ChatAnalyzer
```python
class ChatAnalyzer:
    """
    Анализирует сообщения чата и создаёт сводки.

    Методы:
    - analyze_stored_messages()  # Анализ из БД
    - create_and_send_summary()  # Полный цикл: анализ → GPT → отправка
    """
```

#### SummarizationService
```python
class SummarizationService:
    """
    Работа с OpenAI API для создания сводок.

    Методы:
    - create_summary()           # Главный метод - создаёт все части
    - _generate_summary()        # Основное резюме
    - _extract_key_points()      # Ключевые моменты
    - _extract_action_items()    # Задачи
    - _analyze_sentiment()       # Тональность
    """
```

**Принципы**:
- Сервисы независимы друг от друга
- Асинхронные операции выполняются параллельно
- Все ошибки логируются и обрабатываются

### Слой 3: Data Access Layer (DAO)

**Ответственность**: Взаимодействие с базой данных

```python
# BaseDAO - базовый класс с CRUD
class BaseDAO:
    - find_one_or_none()
    - find_all()
    - add()
    - update()
    - delete()
    - count()
    - exists()

# Специфичные DAO наследуются от BaseDAO
class UserDAO(BaseDAO):
    model = User
    # + специфичные методы
```

**Принципы**:
- Один DAO = одна модель
- DAO не знают о бизнес-логике
- Все операции через SQLAlchemy ORM

### Слой 4: Database Models

```python
# Модели данных (SQLAlchemy)
User          # Пользователи бота
Chat          # Зарегистрированные чаты
Message       # Сохранённые сообщения
Summary       # Созданные сводки
Subscription  # Тарифные планы
Payment       # История платежей
```

## Ключевые компоненты

### 1. Scheduler (APScheduler)

```python
class SummaryScheduler:
    """
    Автоматические сводки по расписанию.

    - Запускается при старте бота
    - Выполняет задачи по cron-расписанию
    - Обрабатывает все активные чаты
    """
```

**Flow**:
```
18:00 ежедневно → Scheduler триггер
    ↓
Получить все чаты с summary_time=18:00
    ↓
Для каждого чата:
    - Получить сообщения за 24ч
    - Создать сводку через GPT
    - Отправить в чат
    - Сохранить в БД
```

### 2. Message Collection

**Проблема**: Telegram Bot API не даёт читать историю без прав админа

**Решение**: Сохраняем сообщения "на лету"

```python
@router.message(F.chat.type.in_(["group", "supergroup"]))
async def collect_message(message: Message):
    # Сохраняем каждое сообщение в БД
    await MessageDAO.save_message(...)
```

**Преимущества**:
- Не нужны права на чтение истории
- Можем фильтровать что сохранять
- Контроль над данными

### 3. Configuration (Pydantic Settings)

```python
class Settings(BaseSettings):
    # Все настройки из .env
    # Валидация типов
    # Секреты через SecretStr

    @field_validator("BOT_TOKEN")
    def validate_token(cls, v):
        # Нельзя запустить без токена!
        if not v:
            raise ValueError("Token required")
```

**Безопасность**:
- Все токены в `.env`
- SecretStr не попадает в логи
- Валидация при старте

### 4. Database Session Management

```python
@connection
async def my_function(message, session, **kwargs):
    # session автоматически создаётся
    # автоматический commit/rollback
    # автоматическое закрытие
```

**Преимущества**:
- Нет забытых session.close()
- Автоматический rollback при ошибках
- Чистый код без boilerplate

## Data Flow

### Сценарий 1: Ручная сводка

```
Пользователь → /summarize
    ↓
Handler: summarize.cmd_summarize()
    ↓
Проверка: это группа?
    ↓
Service: ChatAnalyzer.create_and_send_summary()
    ↓
DAO: MessageDAO.get_messages_for_period()
    ↓
Service: SummarizationService.create_summary()
    ↓ (параллельно 4 запроса к GPT)
[резюме, ключ.моменты, задачи, тональность]
    ↓
Форматирование красивого сообщения
    ↓
bot.send_message() → в чат
    ↓
DAO: SummaryDAO.create_summary() → сохранить
    ↓
DAO: MessageDAO.mark_as_processed()
```

### Сценарий 2: Автоматическая сводка

```
18:00 по МСК
    ↓
Scheduler триггер: process_scheduled_summaries()
    ↓
DAO: ChatDAO.get_active_chats_for_summary(time="18:00")
    ↓
Для каждого чата:
    Service: ChatAnalyzer.create_and_send_summary()
    (далее как в сценарии 1)
```

### Сценарий 3: Сбор сообщений

```
Пользователь пишет в группе
    ↓
Handler: message_collector.collect_message()
    ↓
Фильтрация: не команда? не короткое?
    ↓
DAO: ChatDAO.get_or_create_chat() → убедиться что чат в БД
    ↓
DAO: MessageDAO.save_message() → сохранить
    ↓
(молча, без ответа пользователю)
```

## Масштабирование

### Текущее состояние (MVP)
- Single-server deployment
- SQLite database
- In-memory scheduler
- Polling mode

### Готовность к росту

#### Horizontal Scaling
```
                  Load Balancer
                       ↓
    ┌─────────────────┼─────────────────┐
    ↓                 ↓                 ↓
Bot Instance 1   Bot Instance 2   Bot Instance 3
    ↓                 ↓                 ↓
    └─────────────────┼─────────────────┘
                       ↓
                  PostgreSQL
                       ↓
                  Redis (cache, queue)
```

#### Что изменить для масштабирования:

1. **Database**: SQLite → PostgreSQL
   ```python
   # Только изменить DB_URL в .env
   DB_URL=postgresql+asyncpg://user:pass@host/db
   ```

2. **Scheduler**: APScheduler → Celery + Redis
   ```python
   @celery.task
   async def process_scheduled_summaries():
       # тот же код
   ```

3. **State Storage**: MemoryStorage → RedisStorage
   ```python
   from aiogram.fsm.storage.redis import RedisStorage
   storage = RedisStorage(redis_url="redis://localhost")
   ```

4. **Message Queue**: Direct calls → RabbitMQ/Redis Queue
   ```python
   # Вместо прямого вызова GPT
   await queue.publish(AnalyzeMessageTask(chat_id, messages))
   ```

## Безопасность

### 1. Токены и секреты
```python
# ✅ Правильно
BOT_TOKEN: SecretStr  # не попадёт в логи

# ❌ Неправильно
BOT_TOKEN = "123456:ABC..."  # в коде
```

### 2. SQL Injection Protection
```python
# ✅ Безопасно (SQLAlchemy ORM)
query = select(User).where(User.telegram_id == user_id)

# ❌ Опасно
query = f"SELECT * FROM users WHERE telegram_id = {user_id}"
```

### 3. Rate Limiting
```python
# TODO: Добавить middleware
class RateLimitMiddleware:
    # Ограничить кол-во запросов в минуту
```

### 4. Input Validation
```python
# Все входные данные валидируются
if not message.text or len(message.text) < 3:
    return  # игнорировать
```

## Тестирование

### Unit Tests
```python
# tests/test_summarizer.py
async def test_create_summary():
    service = SummarizationService()
    result = await service.create_summary(mock_messages)
    assert "summary" in result
```

### Integration Tests
```python
# tests/test_dao.py
async def test_user_creation():
    user, created = await UserDAO.get_or_create_user(...)
    assert created is True
```

### E2E Tests
```python
# tests/test_bot.py
async def test_summarize_command():
    # Эмулируем команду /summarize
    # Проверяем что сводка отправлена
```

## Мониторинг и логирование

### Логи
```python
# Структурированные логи с loguru
logger.info("User {user_id} created summary for chat {chat_id}")
logger.error("OpenAI API error: {error}")
```

### Метрики (TODO)
- Количество обработанных чатов
- Среднее время генерации сводки
- Количество ошибок GPT API
- Использованные токены

## Заключение

Архитектура TEZIS-SUM спроектирована для:
1. **Читаемости** - понятная структура
2. **Тестируемости** - каждый слой можно тестировать отдельно
3. **Масштабируемости** - легко добавить новые компоненты
4. **Надёжности** - graceful degradation при ошибках
5. **Безопасности** - best practices by default

---

*"Simplicity is the ultimate sophistication"* - Leonardo da Vinci
