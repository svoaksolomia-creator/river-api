"""Доступ до бази даних RiverWatch для інструмента агента.

LLM передає лише назву річки (аргумент інструмента). Текст SQL-запиту
зафіксований у коді, а значення передаються параметрами — LLM не може
змінити запит (захист від SQL-ін'єкції через prompt injection).
"""

import re
from typing import Any

import pg8000.native

from river_api.config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER

RIVER_NAME_RE = re.compile(r"^[A-Za-zА-ЩЬЮЯҐЄІЇа-щьюяґєії'’ -]{2,50}$")

LATEST_LEVELS_SQL = """
    SELECT r.name, r.flood_level_cm, r.current_level_cm,
           s.code, s.name, m.measured_at, m.level_cm, m.temperature_c
    FROM river r
    JOIN station s ON s.river_id = r.id
    JOIN measurement m ON m.station_id = s.id
    WHERE r.name ILIKE :pattern
    ORDER BY m.measured_at DESC, s.code
    LIMIT :limit
"""


def river_status(current_cm: float, flood_cm: float) -> str:
    """Статус річки за правилами ЛР6 (відношення поточного рівня до критичного)."""
    ratio = current_cm / flood_cm
    if ratio >= 1.0:
        return "FLOOD"
    if ratio >= 0.8:
        return "FLOOD_WARNING"
    if ratio >= 0.6:
        return "WATCH"
    return "NORMAL"


class PostgresRiverData:
    """Читання останніх вимірювань з PostgreSQL (лише SELECT)."""

    def latest_levels(self, river_name: str, limit: int) -> dict[str, Any] | None:
        con = pg8000.native.Connection(
            user=DB_USER, password=DB_PASSWORD, host=DB_HOST, port=DB_PORT, database=DB_NAME
        )
        try:
            rows = con.run(LATEST_LEVELS_SQL, pattern=river_name, limit=limit)
            if not rows:
                # LLM могла передати назву не в називному відмінку («Десні»):
                # шукаємо за основою з перших 4 літер.
                rows = con.run(LATEST_LEVELS_SQL, pattern=river_name[:4] + "%", limit=limit)
        finally:
            con.close()
        if not rows:
            return None
        name, flood, current = rows[0][0], rows[0][1], rows[0][2]
        return {
            "river": name,
            "flood_level_cm": flood,
            "current_level_cm": current,
            "status": river_status(current, flood),
            "measurements": [
                {
                    "station": f"{row[3]} ({row[4]})",
                    "measured_at": row[5].isoformat(sep=" ", timespec="minutes"),
                    "level_cm": row[6],
                    "temperature_c": row[7],
                }
                for row in rows
            ],
        }
