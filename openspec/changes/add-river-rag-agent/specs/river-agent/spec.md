## ADDED Requirements

### Requirement: Knowledge Retrieval
The agent SHALL find the most relevant fragments of the knowledge base (`knowledge/*.md`)
for the user's question before generating an answer.

#### Scenario: Question about a known river
- **WHEN** користувач питає «Де витік Дністра?»
- **THEN** вузол `retrieve` повертає фрагмент про Дністер серед перших результатів
- **AND** знайдені фрагменти передаються вузлу `generate` як контекст

#### Scenario: Different word forms
- **WHEN** у питанні вжито іншу відмінкову форму («Дніпра», «Десні»)
- **THEN** пошук знаходить документ про «Дніпро» / «Десну» (нормалізація слів)

#### Scenario: No relevant knowledge
- **WHEN** питання не стосується річок («Привіт, що ти вмієш?»)
- **THEN** вузол `retrieve` повертає порожній контекст
- **AND** агент відповідає без вигадування фактів про річки

### Requirement: Answer Generation
The agent SHALL generate the answer with an LLM (OpenRouter `openrouter/free`) using only the
retrieved context and tool results as sources of facts, in Ukrainian.

#### Scenario: Answer with context
- **WHEN** контекст містить потрібний факт
- **THEN** відповідь спирається на цей факт і називає джерело (назву документа)

### Requirement: Database Tool
The agent SHALL have exactly one tool, `get_river_levels(river_name, limit)`, that reads the
latest water-level measurements of a river from PostgreSQL. The LLM SHALL form only the tool
arguments; the SQL text SHALL be fixed in code and parameterized.

#### Scenario: Current water level
- **WHEN** користувач питає «Який зараз рівень води в Десні?»
- **THEN** LLM викликає `get_river_levels` з `river_name="Десна"`
- **AND** інструмент повертає останні вимірювання, критичний рівень і статус
- **AND** агент формує відповідь на основі цих даних

#### Scenario: Unknown or malicious river name
- **WHEN** аргумент `river_name` не відповідає шаблону назви річки
  (наприклад, містить `;` чи SQL-код)
- **THEN** інструмент не звертається до бази і повертає повідомлення про помилку

### Requirement: Graph Structure
The agent SHALL be implemented as a LangGraph `StateGraph` with nodes `retrieve`, `generate`
and `tools` and a conditional edge from `generate` to `tools` when the LLM requests a tool call.

#### Scenario: Tool loop is bounded
- **WHEN** LLM повторно запитує інструмент
- **THEN** кількість викликів інструмента за одне питання обмежена (не більше 2)

### Requirement: Secrets Handling
The OpenRouter API key SHALL be read only from the `OPENROUTER_API_KEY` environment variable.

#### Scenario: Missing key
- **WHEN** змінну не задано
- **THEN** CLI завершується зрозумілим повідомленням, як задати ключ
