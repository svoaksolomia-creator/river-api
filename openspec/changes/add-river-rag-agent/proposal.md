# Change: Add RAG agent for river questions

## Why
Користувачам RiverWatch потрібно ставити питання природною мовою
(«Де витік Дністра?», «Який зараз рівень води в Десні?») і отримувати відповідь,
що спирається на перевірені джерела, а не на «пам'ять» мовної моделі.

## What Changes
- Додано пакет `river_agent` — RAG-систему на один крок у вигляді графа LangGraph:
  вузол пошуку знань (`retrieve`) → вузол генерації (`generate`) → за потреби вузол
  інструмента (`tools`) → повторна генерація.
- Додано базу знань `knowledge/*.md` (довідкові тексти про річки та статуси рівня води).
- Додано інструмент `get_river_levels`, який за назвою річки, сформованою LLM,
  читає з PostgreSQL останні вимірювання рівня води.
- Додано CLI: `python -m river_agent "питання"` з трасуванням кроків графа.
- Додано Docker-сервіс `agent` для запуску на Linux.

## Impact
- Affected specs: `river-agent` (нова можливість)
- Affected code: `src/river_agent/`, `knowledge/`, `docker-compose.yaml`, `Dockerfile`,
  `pyproject.toml`, `tests/test_agent.py`
- REST API з ЛР4 не змінюється
