#!/usr/bin/env python3
"""
Скрипт для добавления минут пользователю
Использование: python add_minutes.py <telegram_id> <minutes>
"""

import asyncio
import sys
from loguru import logger
from bot.database import async_session_maker
from bot.dao.dao import UserDAO
from bot.users.schemas import TelegramIDModel

async def add_minutes_to_user(telegram_id: int, minutes: int):
    """Добавляет указанное количество минут пользователю"""
    async with async_session_maker() as session:
        try:
            # Проверяем, существует ли пользователь
            user = await UserDAO.find_one_or_none(
                session=session, 
                filters=TelegramIDModel(telegram_id=telegram_id)
            )
            
            if not user:
                logger.error(f"Пользователь с Telegram ID {telegram_id} не найден")
                return False
            
            # Получаем текущий баланс
            current_balance = user.balance_min or 0
            new_balance = current_balance + minutes
            
            # Обновляем баланс
            await UserDAO.increase_limit(telegram_id, minutes, session)
            
            logger.info(f"Успешно добавлено {minutes} минут пользователю {telegram_id}")
            logger.info(f"Старый баланс: {current_balance}, новый баланс: {new_balance}")
            
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при добавлении минут: {e}")
            return False

async def main():
    if len(sys.argv) != 3:
        print("Использование: python add_minutes.py <telegram_id> <minutes>")
        print("Пример: python add_minutes.py 1979922062 1000")
        return
    
    try:
        telegram_id = int(sys.argv[1])
        minutes = int(sys.argv[2])
    except ValueError:
        print("Ошибка: telegram_id и minutes должны быть числами")
        return
    
    success = await add_minutes_to_user(telegram_id, minutes)
    
    if success:
        print(f"✅ Успешно добавлено {minutes} минут пользователю {telegram_id}")
    else:
        print(f"❌ Ошибка при добавлении минут пользователю {telegram_id}")

if __name__ == "__main__":
    asyncio.run(main()) 