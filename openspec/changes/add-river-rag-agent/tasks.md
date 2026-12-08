## 1. Knowledge base
- [x] 1.1 Довідкові тексти `knowledge/*.md` про основні річки та статуси рівня води
- [x] 1.2 `KeywordRetriever`: розбиття на фрагменти, нормалізація слів, ранжування BM25

## 2. Agent graph
- [x] 2.1 Стан графа `AgentState` (питання, контекст, повідомлення, кількість викликів)
- [x] 2.2 Вузол `retrieve`
- [x] 2.3 Вузол `generate` (LLM OpenRouter з прив'язаним інструментом)
- [x] 2.4 Вузол `tools` і умовне ребро `generate → tools → generate`

## 3. Database tool
- [x] 3.1 `get_river_levels(river_name, limit)` з валідацією назви regex
- [x] 3.2 Параметризований SQL до PostgreSQL (river → station → measurement)

## 4. Delivery
- [x] 4.1 CLI `python -m river_agent` з трасуванням вузлів
- [x] 4.2 Dockerfile і сервіс `agent` у docker-compose
- [x] 4.3 Тести з фейковими LLM і сховищем даних
- [x] 4.4 Ruff, Mypy, pytest у CI
