"""Сховища даних.

Принцип відкритості/закритості (OCP): API залежить лише від абстракції
Repository. Щоб додати новий тип сховища (MongoDB, Redis, файл…), достатньо
написати новий клас-нащадок — жоден наявний рядок коду змінювати не треба.
Так само новий ресурс (таблиця) обслуговується тим самим SqlRepository.
"""

from abc import ABC, abstractmethod
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlmodel import SQLModel, select


class ConflictError(Exception):
    """Дані суперечать обмеженням БД (дубль, неіснуючий зовнішній ключ)."""


class Repository[T: SQLModel](ABC):
    """Абстрактне сховище записів одного типу (CRUD)."""

    @abstractmethod
    def list(self, offset: int = 0, limit: int = 100, **filters: Any) -> list[T]: ...

    @abstractmethod
    def get(self, item_id: int) -> T | None: ...

    @abstractmethod
    def add(self, data: dict[str, Any]) -> T: ...

    @abstractmethod
    def update(self, item_id: int, data: dict[str, Any]) -> T | None: ...

    @abstractmethod
    def delete(self, item_id: int) -> bool: ...


class SqlRepository[T: SQLModel](Repository[T]):
    """Сховище в реляційній БД (PostgreSQL) через ORM SQLModel/SQLAlchemy."""

    def __init__(self, model: type[T], engine: Any) -> None:
        self._model = model
        self._engine = engine

    def list(self, offset: int = 0, limit: int = 100, **filters: Any) -> list[T]:
        with Session(self._engine) as session:
            query = select(self._model)
            for field, value in filters.items():
                query = query.where(getattr(self._model, field) == value)
            order_column = getattr(self._model, "id")  # noqa: B009
            query = query.order_by(order_column).offset(offset).limit(limit)
            return list(session.scalars(query).all())

    def get(self, item_id: int) -> T | None:
        with Session(self._engine) as session:
            return session.get(self._model, item_id)

    def add(self, data: dict[str, Any]) -> T:
        item = self._model(**data)
        with Session(self._engine) as session:
            session.add(item)
            self._commit(session)
            session.refresh(item)
            return item

    def update(self, item_id: int, data: dict[str, Any]) -> T | None:
        with Session(self._engine) as session:
            item = session.get(self._model, item_id)
            if item is None:
                return None
            for field, value in data.items():
                setattr(item, field, value)
            self._commit(session)
            session.refresh(item)
            return item

    def delete(self, item_id: int) -> bool:
        with Session(self._engine) as session:
            item = session.get(self._model, item_id)
            if item is None:
                return False
            session.delete(item)
            self._commit(session)
            return True

    @staticmethod
    def _commit(session: Session) -> None:
        try:
            session.commit()
        except IntegrityError as error:
            session.rollback()
            # Деталі помилки БД не віддаємо клієнту, щоб не розкривати структуру бази
            raise ConflictError("запис дублює наявний або посилається на неіснуючий") from error


class InMemoryRepository[T: SQLModel](Repository[T]):
    """Сховище в оперативній пам'яті — для тестів і демонстрації OCP."""

    def __init__(self, model: type[T]) -> None:
        self._model = model
        self._items: dict[int, T] = {}
        self._next_id = 1

    def list(self, offset: int = 0, limit: int = 100, **filters: Any) -> list[T]:
        items = [
            item
            for item in self._items.values()
            if all(getattr(item, field) == value for field, value in filters.items())
        ]
        return items[offset : offset + limit]

    def get(self, item_id: int) -> T | None:
        return self._items.get(item_id)

    def add(self, data: dict[str, Any]) -> T:
        item = self._model(**data)
        setattr(item, "id", self._next_id)  # noqa: B010
        self._items[self._next_id] = item
        self._next_id += 1
        return item

    def update(self, item_id: int, data: dict[str, Any]) -> T | None:
        item = self._items.get(item_id)
        if item is None:
            return None
        for field, value in data.items():
            setattr(item, field, value)
        return item

    def delete(self, item_id: int) -> bool:
        return self._items.pop(item_id, None) is not None
