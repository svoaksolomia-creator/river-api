"""Єдиний інструмент агента: get_river_levels."""

import json

from langchain_core.tools import BaseTool, tool

from river_agent.data import RIVER_NAME_RE
from river_agent.interfaces import RiverDataSource


def make_river_tool(source: RiverDataSource) -> BaseTool:
    """Створює інструмент, прив'язаний до конкретного джерела даних (DIP)."""

    @tool
    def get_river_levels(river_name: str, limit: int = 3) -> str:
        """Повертає з бази даних RiverWatch останні вимірювання рівня води річки
        України, її критичний і поточний рівень та статус (NORMAL, WATCH,
        FLOOD_WARNING, FLOOD). Викликай, коли питають про поточний рівень води,
        вимірювання, гідропости або загрозу паводку.

        Args:
            river_name: назва річки українською в називному відмінку, напр. "Десна".
            limit: скільки останніх вимірювань повернути (1-10).
        """
        name = river_name.strip()
        if not RIVER_NAME_RE.fullmatch(name):
            return json.dumps({"error": "некоректна назва річки"}, ensure_ascii=False)
        limit = max(1, min(int(limit), 10))
        data = source.latest_levels(name, limit)
        if data is None:
            return json.dumps({"error": f"річку «{name}» не знайдено в базі"}, ensure_ascii=False)
        return json.dumps(data, ensure_ascii=False)

    return get_river_levels
