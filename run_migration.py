import asyncio
import sys
from pathlib import Path

# Добавляем корневую директорию проекта в PYTHONPATH
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from alembic.config import Config
from alembic import command
from bot.config import database_url
import os

def run_migration():
    """Запускает миграцию базы данных"""
    # Создаем конфигурацию alembic
    alembic_cfg = Config("alembic.ini")
    
    # Устанавливаем URL базы данных
    alembic_cfg.set_main_option("sqlalchemy.url", database_url)
    
    print("Запуск миграции базы данных...")
    
    try:
        # Запускаем миграцию
        command.upgrade(alembic_cfg, "head")
        print("✅ Миграция успешно выполнена!")
    except Exception as e:
        print(f"❌ Ошибка при выполнении миграции: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = run_migration()
    if success:
        print("База данных обновлена. Теперь можно запускать бота.")
    else:
        print("Ошибка при обновлении базы данных.")
        sys.exit(1) 