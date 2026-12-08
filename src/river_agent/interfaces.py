"""Вузькі інтерфейси агента (принцип розділення інтерфейсів, ISP).

Кожен вузол графа залежить лише від того інтерфейсу, який йому потрібен:
вузол пошуку — від KnowledgeRetriever, вузол генерації — від ChatModel,
інструмент — від RiverDataSource. Реалізації можна замінювати (наприклад,
фейковими в тестах), не змінюючи граф.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from langchain_core.messages import AIMessage, BaseMessage


@dataclass(frozen=True)
class Chunk:
    """Фрагмент бази знань, знайдений під час пошуку."""

    source: str
    text: str
    score: float


class KnowledgeRetriever(Protocol):
    """Пошук знань: знайти фрагменти, релевантні питанню."""

    def retrieve(self, question: str, k: int = 3) -> list[Chunk]: ...


class ChatModel(Protocol):
    """Генерація: мовна модель, що вміє викликати інструменти."""

    def bind_tools(self, tools: Sequence[Any]) -> Any: ...

    def invoke(self, input: list[BaseMessage], /) -> AIMessage: ...


class RiverDataSource(Protocol):
    """Дані: останні вимірювання рівня води для річки."""

    def latest_levels(self, river_name: str, limit: int) -> dict[str, Any] | None: ...
