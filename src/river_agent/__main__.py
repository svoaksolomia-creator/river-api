"""CLI RAG-агента RiverWatch.

Запуск у Docker:  docker compose run --rm agent "Де витік Дністра?"
Без питання — інтерактивний режим (вихід: порожній рядок).
"""

import json
import sys
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, ToolMessage

from river_agent.data import PostgresRiverData
from river_agent.graph import build_graph
from river_agent.llm import MissingApiKeyError, make_llm
from river_agent.retriever import KeywordRetriever
from river_agent.tools import make_river_tool

KNOWLEDGE_DIR = Path(__file__).resolve().parents[2] / "knowledge"
LINE = "─" * 70


def short(text: str, limit: int = 110) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def print_update(node: str, update: dict[str, Any]) -> None:
    if node == "retrieve":
        chunks = update["context"]
        print(f"[retrieve] знайдено фрагментів у базі знань: {len(chunks)}")
        for c in chunks:
            print(f"    • {c.source} (score {c.score}): {short(c.text, 90)}")
    elif node == "generate":
        message = update["messages"][-1]
        assert isinstance(message, AIMessage)
        model = message.response_metadata.get("model_name", "?")
        if message.tool_calls:
            for call in message.tool_calls:
                args = json.dumps(call["args"], ensure_ascii=False)
                print(f"[generate] LLM ({model}) викликає інструмент {call['name']}({args})")
        else:
            print(f"[generate] LLM ({model}) сформувала відповідь")
    elif node == "tools":
        for message in update["messages"]:
            assert isinstance(message, ToolMessage)
            print(f"[tools] результат з БД: {short(str(message.content), 300)}")


def ask(app: Any, question: str) -> None:
    print(LINE)
    print(f"Питання: {question}")
    print(LINE)
    answer = ""
    for step in app.stream({"question": question}, stream_mode="updates"):
        for node, update in step.items():
            print_update(node, update)
            if node == "generate":
                answer = str(update["messages"][-1].content)
    print(LINE)
    print(f"Відповідь агента:\n{answer.strip() or '(модель не повернула текст)'}")
    print(LINE)


def main() -> None:
    try:
        llm = make_llm()
    except MissingApiKeyError as error:
        sys.exit(str(error))
    app = build_graph(KeywordRetriever(KNOWLEDGE_DIR), llm, [make_river_tool(PostgresRiverData())])

    if len(sys.argv) > 1:
        ask(app, " ".join(sys.argv[1:]))
        return
    print("RiverWatch RAG-агент. Введіть питання (порожній рядок — вихід).")
    while question := input("> ").strip():
        ask(app, question)


if __name__ == "__main__":
    main()
