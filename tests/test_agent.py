"""Тести RAG-агента без мережі та без бази: LLM і джерело даних — фейкові.

На Windows зі Smart App Control бібліотеки LangGraph заблоковані, тому
тести автоматично пропускаються; повністю вони виконуються в Docker і CI.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("langgraph")

from langchain_core.messages import AIMessage, BaseMessage, SystemMessage  # noqa: E402

from river_agent.graph import build_graph  # noqa: E402
from river_agent.retriever import KeywordRetriever  # noqa: E402
from river_agent.tools import make_river_tool  # noqa: E402

KNOWLEDGE = Path(__file__).resolve().parents[1] / "knowledge"


class FakeLLM:
    """Повертає наперед задані відповіді й запам'ятовує, що отримала."""

    def __init__(self, replies: list[AIMessage]) -> None:
        self.replies = replies
        self.seen: list[list[BaseMessage]] = []

    def bind_tools(self, tools: Sequence[Any]) -> FakeLLM:
        return self

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        self.seen.append(list(messages))
        return self.replies.pop(0)


class FakeRiverData:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def latest_levels(self, river_name: str, limit: int) -> dict[str, Any] | None:
        self.calls.append(river_name)
        if river_name != "Десна":
            return None
        return {
            "river": "Десна",
            "current_level_cm": 260,
            "flood_level_cm": 550,
            "status": "NORMAL",
        }


@pytest.fixture(scope="module")
def retriever() -> KeywordRetriever:
    return KeywordRetriever(KNOWLEDGE)


@pytest.mark.parametrize(
    "question, expected",
    [
        ("Де витік Дністра?", "dnister.md"),
        ("Які притоки має Дніпро?", "dnipro.md"),
        ("Через яке місто тече Десна?", "desna.md"),
        ("Що означає статус FLOOD_WARNING?", "statusy.md"),
        ("Де бере початок Прут?", "karpaty.md"),
    ],
)
def test_retriever_finds_document(
    retriever: KeywordRetriever, question: str, expected: str
) -> None:
    assert retriever.retrieve(question)[0].source == expected


def test_retriever_empty_for_small_talk(retriever: KeywordRetriever) -> None:
    assert retriever.retrieve("Привіт, що ти вмієш?") == []


def test_answer_with_context(retriever: KeywordRetriever) -> None:
    llm = FakeLLM([AIMessage("Дністер бере початок біля села Вовче [dnister.md].")])
    app = build_graph(retriever, llm, [make_river_tool(FakeRiverData())])
    result = app.invoke({"question": "Де витік Дністра?"})
    system = llm.seen[0][0]
    assert isinstance(system, SystemMessage)
    assert "Вовче" in str(system.content)  # контекст потрапив у промпт
    assert result["messages"][-1].content.startswith("Дністер")


def test_tool_call_flow(retriever: KeywordRetriever) -> None:
    data = FakeRiverData()
    call = {"name": "get_river_levels", "args": {"river_name": "Десна"}, "id": "c1"}
    llm = FakeLLM([AIMessage("", tool_calls=[call]), AIMessage("Рівень Десни 260 см, NORMAL.")])
    app = build_graph(retriever, llm, [make_river_tool(data)])
    result = app.invoke({"question": "Який зараз рівень води в Десні?"})
    assert data.calls == ["Десна"]
    tool_output = json.loads(result["messages"][-2].content)
    assert tool_output["status"] == "NORMAL"
    assert result["tool_calls"] == 1


def test_tool_rejects_injection() -> None:
    data = FakeRiverData()
    tool = make_river_tool(data)
    output = json.loads(tool.invoke({"river_name": "Десна'; DROP TABLE river; --"}))
    assert "error" in output
    assert data.calls == []  # до бази не дійшло


def test_tool_loop_is_bounded(retriever: KeywordRetriever) -> None:
    calls = [
        AIMessage(
            "",
            tool_calls=[
                {"name": "get_river_levels", "args": {"river_name": "Десна"}, "id": f"c{i}"}
            ],
        )
        for i in range(2)
    ]
    llm = FakeLLM([*calls, AIMessage("Готово.")])
    app = build_graph(retriever, llm, [make_river_tool(FakeRiverData())])
    result = app.invoke({"question": "Рівень Десни?"})
    assert result["tool_calls"] == 2
    assert result["messages"][-1].content == "Готово."
