"""
Base DAO (Data Access Object) class with common database operations.
Provides CRUD functionality for all models.
"""
from typing import Any, Optional, Sequence, Type, TypeVar

from sqlalchemy import select, update, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from bot.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseDAO:
    """Base Data Access Object with common database operations."""

    model: Type[Base] = None

    @classmethod
    async def find_one_or_none(
        cls,
        session: AsyncSession,
        **filter_by
    ) -> Optional[ModelType]:
        """
        Find a single record matching the filter or return None.

        Args:
            session: Database session
            **filter_by: Filter conditions

        Returns:
            Model instance or None
        """
        try:
            query = select(cls.model).filter_by(**filter_by)
            result = await session.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error in find_one_or_none for {cls.model.__name__}: {e}")
            raise

    @classmethod
    async def find_one_or_none_by_id(
        cls,
        session: AsyncSession,
        data_id: int
    ) -> Optional[ModelType]:
        """
        Find a record by ID.

        Args:
            session: Database session
            data_id: Record ID

        Returns:
            Model instance or None
        """
        return await cls.find_one_or_none(session, id=data_id)

    @classmethod
    async def find_all(
        cls,
        session: AsyncSession,
        **filter_by
    ) -> Sequence[ModelType]:
        """
        Find all records matching the filter.

        Args:
            session: Database session
            **filter_by: Filter conditions

        Returns:
            List of model instances
        """
        try:
            query = select(cls.model).filter_by(**filter_by)
            result = await session.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error in find_all for {cls.model.__name__}: {e}")
            raise

    @classmethod
    async def add(
        cls,
        session: AsyncSession,
        **values
    ) -> ModelType:
        """
        Add a new record to the database.

        Args:
            session: Database session
            **values: Field values

        Returns:
            Created model instance
        """
        try:
            new_instance = cls.model(**values)
            session.add(new_instance)
            await session.flush()
            await session.refresh(new_instance)
            return new_instance
        except Exception as e:
            logger.error(f"Error in add for {cls.model.__name__}: {e}")
            raise

    @classmethod
    async def add_many(
        cls,
        session: AsyncSession,
        instances: list[dict[str, Any]]
    ) -> None:
        """
        Add multiple records to the database.

        Args:
            session: Database session
            instances: List of dictionaries with field values
        """
        try:
            new_instances = [cls.model(**values) for values in instances]
            session.add_all(new_instances)
            await session.flush()
        except Exception as e:
            logger.error(f"Error in add_many for {cls.model.__name__}: {e}")
            raise

    @classmethod
    async def update(
        cls,
        session: AsyncSession,
        filter_by: dict[str, Any],
        values: dict[str, Any]
    ) -> int:
        """
        Update records matching the filter.

        Args:
            session: Database session
            filter_by: Filter conditions
            values: New values

        Returns:
            Number of updated records
        """
        try:
            query = (
                update(cls.model)
                .filter_by(**filter_by)
                .values(**values)
            )
            result = await session.execute(query)
            await session.flush()
            return result.rowcount
        except Exception as e:
            logger.error(f"Error in update for {cls.model.__name__}: {e}")
            raise

    @classmethod
    async def delete(
        cls,
        session: AsyncSession,
        **filter_by
    ) -> int:
        """
        Delete records matching the filter.

        Args:
            session: Database session
            **filter_by: Filter conditions

        Returns:
            Number of deleted records
        """
        try:
            query = delete(cls.model).filter_by(**filter_by)
            result = await session.execute(query)
            await session.flush()
            return result.rowcount
        except Exception as e:
            logger.error(f"Error in delete for {cls.model.__name__}: {e}")
            raise

    @classmethod
    async def count(
        cls,
        session: AsyncSession,
        **filter_by
    ) -> int:
        """
        Count records matching the filter.

        Args:
            session: Database session
            **filter_by: Filter conditions

        Returns:
            Number of records
        """
        try:
            query = select(func.count()).select_from(cls.model).filter_by(**filter_by)
            result = await session.execute(query)
            return result.scalar()
        except Exception as e:
            logger.error(f"Error in count for {cls.model.__name__}: {e}")
            raise

    @classmethod
    async def exists(
        cls,
        session: AsyncSession,
        **filter_by
    ) -> bool:
        """
        Check if a record exists.

        Args:
            session: Database session
            **filter_by: Filter conditions

        Returns:
            True if exists, False otherwise
        """
        count = await cls.count(session, **filter_by)
        return count > 0
