# Project Context

## Purpose
RiverWatch — система моніторингу рівня води в річках України (варіант 19 «Річка»).
ЛР6: доменний клас `River` з інваріантами. ЛР4: PostgreSQL + REST API.
ЛР8: RAG-агент, що відповідає на питання про річки з бази знань і з бази даних.

## Tech Stack
- Python 3.15, менеджер пакетів uv
- PostgreSQL 18 у Docker (база `rivers`), драйвер pg8000, ORM SQLModel/SQLAlchemy
- FastAPI (REST API з ЛР4)
- LangGraph + LangChain (агент), LLM через OpenRouter (`openrouter/free`)
- Ruff, Mypy, pytest; CI — GitHub Actions

## Project Conventions

### Code Style
- Ruff (E, F, I, UP, B), довжина рядка 100; Mypy з `disallow_untyped_defs`
- Коментарі та повідомлення користувачу — українською

### Architecture Patterns
- Порти й адаптери: код залежить від абстракцій (DIP, OCP, ISP)
- Вузькі інтерфейси агента: пошук знань, генерація, доступ до даних

### Testing Strategy
- pytest; LLM і базу в тестах замінюють фейкові реалізації інтерфейсів

## Domain Context
Таблиці: `river` (1:N) `station` (1:N) `measurement`; `river` (N:M) `region` через `river_region`.
Статус річки за відношенням поточного рівня до критичного: NORMAL < 0.6 ≤ WATCH < 0.8 ≤
FLOOD_WARNING < 1.0 ≤ FLOOD.

## Important Constraints
- Ключ OpenRouter лише в змінній оточення `OPENROUTER_API_KEY`, ніколи в коді чи репозиторії
- Агент лише читає базу; SQL пише код, а не LLM (LLM формує тільки параметри запиту)
- На Windows-машині розробника Smart App Control блокує скомпільовані модулі,
  тому агент запускається в Docker-контейнері (Linux)
