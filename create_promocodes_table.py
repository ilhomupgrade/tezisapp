import asyncio
import sys
from pathlib import Path

# Добавляем корневую директорию проекта в PYTHONPATH
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from bot.database import async_session_maker
from sqlalchemy import text

async def create_promocodes_table():
    """Создает таблицу promocodes напрямую через SQL"""
    async with async_session_maker() as session:
        try:
            # SQL для создания таблицы promocodes
            create_table_sql = """
            CREATE TABLE IF NOT EXISTS promocodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                amount INTEGER,
                discount INTEGER,
                activated_users_ids TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            
            await session.execute(text(create_table_sql))
            await session.commit()
            
            print("✅ Таблица promocodes успешно создана!")
            
            # Проверяем, что таблица создана
            check_sql = "SELECT name FROM sqlite_master WHERE type='table' AND name='promocodes'"
            result = await session.execute(text(check_sql))
            table_exists = result.scalar()
            
            if table_exists:
                print("✅ Таблица promocodes существует в базе данных")
            else:
                print("❌ Таблица promocodes не найдена в базе данных")
                return False
                
            return True
            
        except Exception as e:
            await session.rollback()
            print(f"❌ Ошибка при создании таблицы: {e}")
            return False

async def main():
    print("Создание таблицы promocodes...")
    success = await create_promocodes_table()
    if success:
        print("✅ База данных обновлена. Теперь можно запускать бота.")
    else:
        print("❌ Ошибка при обновлении базы данных.")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main()) 