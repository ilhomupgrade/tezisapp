from loguru import logger
from sqlalchemy import select, update, func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from bot.dao.base import BaseDAO
from bot.dao.models import User, Payment, Price, Promocodes
import json

class PaymentDAO(BaseDAO[Payment]):
    model = Payment


class PriceDAO(BaseDAO[Price]):
    model = Price

    @classmethod
    async def upd_price_package(cls, session: AsyncSession, price_id: int, price: int):
        query = select(cls.model).filter_by(id=price_id)
        result = await session.execute(query)
        setting_row = result.scalar_one_or_none()
        setting_row.price = price
        await session.commit()


class UserDAO(BaseDAO[User]):
    model = User

    @classmethod
    async def find_now_limit(cls, telegram_id: int, session: AsyncSession) -> int:
        """Найти текущий лимит в минутах для данного Telegram ID."""
        logger.info(f"Поиск {cls.model.__name__} с Telegram ID: {telegram_id}")

        try:
            # Выполняем запрос для поиска balance_min по заданному telegram_id
            query = select(cls.model.balance_min).filter_by(telegram_id=telegram_id)
            result = await session.execute(query)

            # Получаем запись; возвращаем 0, если не найдена
            record = result.scalar_one_or_none() or 0

            if record:
                logger.info(f"Запись найдена для Telegram ID {telegram_id}: {record}.")
            else:
                logger.info(f"Запись не найдена для Telegram ID {telegram_id}. Возвращаем стандартный лимит 0.")

            return record
        except SQLAlchemyError as e:
            logger.error(f"Ошибка при поиске записи с Telegram ID {telegram_id}: {e}")
            raise

    @classmethod
    async def update_limit(cls, telegram_id: int, decrement: int, session: AsyncSession) -> int:
        """Обновить лимит, вычитая заданное значение из текущего лимита."""
        logger.info(f"Обновление лимита для Telegram ID: {telegram_id}. Вычитаем: {decrement}.")

        try:
            # Находим текущий лимит
            current_limit = await cls.find_now_limit(telegram_id, session)

            # Вычисляем новое значение лимита
            new_limit = max(current_limit - decrement, 0)

            # Обновляем запись в базе данных
            if new_limit != current_limit:
                await session.execute(
                    update(cls.model).filter_by(telegram_id=telegram_id).values(balance_min=new_limit)
                )
                await session.commit()
                logger.info(f"Лимит для Telegram ID {telegram_id} обновлен: {new_limit}.")
            else:
                logger.info(f"Лимит для Telegram ID {telegram_id} не изменился. Текущий лимит: {current_limit}.")

            return new_limit
        except SQLAlchemyError as e:
            logger.error(f"Ошибка при обновлении лимита для Telegram ID {telegram_id}: {e}")
            raise

    @classmethod
    async def increase_limit(cls, telegram_id: int, increment: int, session: AsyncSession) -> int:
        """Увеличить лимит, добавляя заданное значение к текущему лимиту."""
        logger.info(f"Увеличение лимита для Telegram ID: {telegram_id}. Добавляем: {increment}.")

        try:
            # Находим текущий лимит
            current_limit = await cls.find_now_limit(telegram_id, session)

            # Вычисляем новое значение лимита
            new_limit = current_limit + increment

            # Обновляем запись в базе данных
            await session.execute(
                update(cls.model).filter_by(telegram_id=telegram_id).values(balance_min=new_limit)
            )
            await session.commit()
            logger.info(f"Лимит для Telegram ID {telegram_id} увеличен: {new_limit}.")

            return new_limit
        except SQLAlchemyError as e:
            logger.error(f"Ошибка при увеличении лимита для Telegram ID {telegram_id}: {e}")
            raise

    @classmethod
    async def increase_asked_min(cls, telegram_id: int, increment: int, session: AsyncSession) -> int:
        """Увеличить значение asked_min, добавляя заданное значение к текущему."""
        logger.info(f"Увеличение asked_min для Telegram ID: {telegram_id}. Добавляем: {increment}.")

        try:
            query = select(cls.model.asked_min).filter_by(telegram_id=telegram_id)
            result = await session.execute(query)
            current_asked_min = result.scalar_one_or_none() or 0

            new_asked_min = current_asked_min + increment

            await session.execute(
                update(cls.model).filter_by(telegram_id=telegram_id).values(asked_min=new_asked_min)
            )
            await session.commit()
            logger.info(f"asked_min для Telegram ID {telegram_id} увеличен: {new_asked_min}.")

            return new_asked_min
        except SQLAlchemyError as e:
            logger.error(f"Ошибка при увеличении asked_min для Telegram ID {telegram_id}: {e}")
            raise

    @classmethod
    async def get_all_etm_count(cls, session: AsyncSession):
        # Запрос всех записей из таблицы
        result = await session.execute(select(cls.model))
        records = result.scalars().all()

        # Словарь для подсчета каждого источника
        source_counts = {}

        # Обрабатываем каждую запись
        for record in records:
            source = record.source if record.source is not None else 'Не указано'
            if source in source_counts:
                source_counts[source] += 1
            else:
                source_counts[source] = 1

        # Формируем строку с подсчитанными источниками
        formatted_result = "".join(
            f"{source} - {count} раз(а)\n" for source, count in source_counts.items()
        )

        return formatted_result

    @classmethod
    async def get_user_profile(cls, telegram_id: int, session: AsyncSession) -> dict:
        """Получить информацию профиля пользователя."""
        logger.info(f"Формирование профиля пользователя для Telegram ID: {telegram_id}.")

        try:
            query = select(cls.model.balance_min, cls.model.asked_min).filter_by(telegram_id=telegram_id)
            result = await session.execute(query)
            record = result.one_or_none()

            if not record:
                logger.warning(f"Пользователь с Telegram ID {telegram_id} не найден.")
                return {
                    "balance_min": 0,
                    "asked_min": 0,
                    "referrals_count": 0
                }

            balance_min, asked_min = record

            referrals_query = select(func.count(cls.model.id)).filter_by(referral_id=telegram_id)
            referrals_result = await session.execute(referrals_query)
            referrals_count = referrals_result.scalar() or 0

            profile = {
                "balance_min": balance_min,
                "asked_min": asked_min,
                "referrals_count": referrals_count
            }

            logger.info(f"Профиль пользователя сформирован: {profile}.")
            return profile
        except SQLAlchemyError as e:
            logger.error(f"Ошибка при формировании профиля для Telegram ID {telegram_id}: {e}")
            raise




# Класс для работы с промокодами
class PromocodesDao(BaseDAO[Promocodes]):
    model = Promocodes

    # Метод для получения промокода по названию
    @classmethod
    async def get_promocode_by_name(cls, session: AsyncSession, name: str):
        try:
            query = select(cls.model).filter_by(name=name)
            result = await session.execute(query)
            setting_row = result.scalar_one_or_none()
            
            return setting_row
        
        except SQLAlchemyError as e:
            await session.rollback()
            logger.error(f"Ошибка при получении промокода по названию {name}: {e}")
            raise

    
    # Метод для добавления промокода
    @classmethod
    async def add_promocode(cls, session: AsyncSession, name: str, amount: int, discount: int):
        try:
            # Создаем промокод с пустым массивом JSON
            promocode = Promocodes(
                name=name, 
                amount=amount, 
                discount=discount,
                activated_users_ids=json.dumps({})
            )
            session.add(promocode)
            await session.commit()
            return promocode
        except SQLAlchemyError as e:
            await session.rollback()
            logger.error(f"Ошибка при добавлении промокода {name}: {e}")
            raise


    # Метод для активации промокода
    @classmethod
    async def activate_promocode(cls, session: AsyncSession, name: str, user_id: int):
        try:
            promocode = await cls.get_promocode_by_name(session=session, name=name)
            
            if not promocode:
                raise ValueError(f"Промокод {name} не найден")
                
            if str(user_id) in json.loads(promocode.activated_users_ids).keys():
                raise ValueError(f"Промокод {name} уже ранее был активирован вами!")
            
            if len(json.loads(promocode.activated_users_ids)) >= promocode.amount:
                raise ValueError(f"Количество активаций промокода {name} исчерпано!")
                
            # Создаем новый список с добавленным user_id
            new_activated_users = json.loads(promocode.activated_users_ids)
            new_activated_users[user_id] = True
            promocode.activated_users_ids = json.dumps(new_activated_users)
            
            # Явно помечаем объект как измененный
            session.add(promocode)
            await session.commit()
            
            logger.info(f"Промокод {name} успешно активирован пользователем {user_id}")
            return True
            
        except SQLAlchemyError as e:
            await session.rollback()
            logger.error(f"Ошибка при активации промокода {name} юзером {user_id}: {e}")
            raise


    # Метод для получения промокодов, которые применил пользователь
    @classmethod
    async def get_user_activated_promocodes(cls, session: AsyncSession, user_id: int) -> list[Promocodes]:
        try:
            query = select(cls.model)
            result = await session.execute(query)
            promocodes = result.scalars().all()

            user_promocodes = []
            for promocode in promocodes:
                try:
                    activated_users = json.loads(promocode.activated_users_ids)
                    if isinstance(activated_users, dict) and activated_users.get(str(user_id), False):
                        user_promocodes.append(promocode)
                except json.JSONDecodeError:
                    logger.error(f"Ошибка при разборе JSON для промокода {promocode.name}")
                    continue

            logger.info(f"Получены промокоды, которые применил пользователь {user_id}: {[p.name for p in user_promocodes]}")
            return user_promocodes
        
        except SQLAlchemyError as e:
            await session.rollback()
            logger.error(f"Ошибка при получении промокодов, которые применил пользователь {user_id}: {e}")
            raise


    # Метод для обнуления промокодов, которые применил пользователь
    @classmethod
    async def reset_user_promocodes(cls, session: AsyncSession, user_id: int):
        try:
            promocodes = await cls.get_user_activated_promocodes(session=session, user_id=user_id)
            
            if not promocodes:
                logger.info(f"У пользователя {user_id} нет активированных промокодов для сброса")
                return

            for promocode in promocodes:
                new_activated_users = json.loads(promocode.activated_users_ids)
                new_activated_users[user_id] = False
                promocode.activated_users_ids = json.dumps(new_activated_users)
                session.add(promocode)
                logger.info(f"Промокод {promocode.name} сброшен для пользователя {user_id}")

            await session.commit()
            logger.info(f"Все промокоды успешно сброшены для пользователя {user_id}")
            
        except SQLAlchemyError as e:
            await session.rollback()
            logger.error(f"Ошибка при обнулении промокодов, которые применил пользователь {user_id}: {e}")
            raise
