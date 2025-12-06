from sqlalchemy import text
from bot.database import async_session_maker

async def migrate():
    async with async_session_maker() as session:
        # Удаляем таблицу, если она уже существует
        await session.execute(
            text("DROP TABLE IF EXISTS table_name")
        )
        # Создаем таблицу
        # await session.execute(
        #     text("""
        #         CREATE TABLE table_name
        #     """)
        # )
        await session.commit()