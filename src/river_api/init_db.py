"""Ініціалізація бази даних: створення таблиць і вставка тестових даних.

Виконує SQL-запити безпосередньо з Python через драйвер pg8000.
Усі значення передаються параметрами (:name), а не підставляються
в текст запиту, — це захищає від SQL-ін'єкцій.

Запуск:  uv run python -m river_api.init_db
"""

from datetime import datetime, timedelta

import pg8000.native

from river_api.config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER

SCHEMA = [
    "DROP TABLE IF EXISTS measurement, station, river_region, region, river CASCADE",
    """
    CREATE TABLE river (
        id                 SERIAL PRIMARY KEY,
        name               VARCHAR(100) NOT NULL UNIQUE,
        length_km          DOUBLE PRECISION NOT NULL CHECK (length_km > 0),
        basin_area_km2     DOUBLE PRECISION NOT NULL CHECK (basin_area_km2 > 0),
        source_elevation_m DOUBLE PRECISION NOT NULL,
        mouth_elevation_m  DOUBLE PRECISION NOT NULL CHECK (mouth_elevation_m >= 0),
        flood_level_cm     DOUBLE PRECISION NOT NULL CHECK (flood_level_cm > 0),
        current_level_cm   DOUBLE PRECISION NOT NULL DEFAULT 0 CHECK (current_level_cm >= 0),
        CHECK (source_elevation_m > mouth_elevation_m)
    )
    """,
    """
    CREATE TABLE region (
        id   SERIAL PRIMARY KEY,
        name VARCHAR(100) NOT NULL UNIQUE,
        code VARCHAR(2)   NOT NULL UNIQUE
    )
    """,
    """
    CREATE TABLE river_region (
        river_id  INTEGER NOT NULL REFERENCES river(id)  ON DELETE CASCADE,
        region_id INTEGER NOT NULL REFERENCES region(id) ON DELETE CASCADE,
        PRIMARY KEY (river_id, region_id)
    )
    """,
    """
    CREATE TABLE station (
        id             SERIAL PRIMARY KEY,
        code           VARCHAR(10)  NOT NULL UNIQUE,
        name           VARCHAR(100) NOT NULL,
        latitude       DOUBLE PRECISION NOT NULL,
        longitude      DOUBLE PRECISION NOT NULL,
        operator_email VARCHAR(100) NOT NULL,
        phone          VARCHAR(13)  NOT NULL,
        river_id       INTEGER NOT NULL REFERENCES river(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE measurement (
        id            SERIAL PRIMARY KEY,
        station_id    INTEGER NOT NULL REFERENCES station(id) ON DELETE CASCADE,
        measured_at   TIMESTAMP NOT NULL,
        level_cm      DOUBLE PRECISION NOT NULL CHECK (level_cm >= 0),
        temperature_c DOUBLE PRECISION
    )
    """,
]

# Довідкові дані приблизні (для навчальних цілей).
# (назва, довжина км, площа басейну км², висота витоку м, висота гирла м,
#  критичний рівень см, поточний рівень см)
RIVERS = [
    ("Дніпро", 2201, 504000, 220, 0, 600, 310),
    ("Дністер", 1362, 72100, 760, 0, 500, 240),
    ("Південний Буг", 806, 63700, 321, 0, 450, 200),
    ("Десна", 1130, 88900, 230, 92, 550, 260),
    ("Сіверський Донець", 1053, 98900, 200, 5, 500, 210),
    ("Прут", 967, 27500, 1580, 5, 400, 180),
    ("Тиса", 966, 157186, 1800, 72, 700, 350),
    ("Інгулець", 549, 14870, 200, 1, 350, 120),
    ("Рось", 346, 12575, 300, 80, 300, 140),
    ("Горинь", 659, 27700, 300, 120, 350, 160),
    ("Прип'ять", 761, 121000, 170, 100, 450, 200),
]

REGIONS = [
    ("Київська", "KV"), ("Черкаська", "CK"), ("Дніпропетровська", "DP"),
    ("Запорізька", "ZP"), ("Херсонська", "KS"), ("Полтавська", "PL"),
    ("Львівська", "LV"), ("Івано-Франківська", "IF"), ("Тернопільська", "TE"),
    ("Чернівецька", "CV"), ("Вінницька", "VN"), ("Одеська", "OD"),
    ("Хмельницька", "KM"), ("Кіровоградська", "KR"), ("Миколаївська", "MK"),
    ("Чернігівська", "CN"), ("Харківська", "KH"), ("Донецька", "DN"),
    ("Луганська", "LH"), ("Закарпатська", "ZK"), ("Рівненська", "RV"),
    ("Волинська", "VL"),
]  # fmt: skip

# Зв'язок N:M: через які області протікає річка
RIVER_REGIONS = {
    "Дніпро": ["KV", "CK", "DP", "ZP", "KS", "PL"],
    "Дністер": ["LV", "IF", "TE", "CV", "VN", "OD"],
    "Південний Буг": ["KM", "VN", "KR", "MK"],
    "Десна": ["CN", "KV"],
    "Сіверський Донець": ["KH", "DN", "LH"],
    "Прут": ["IF", "CV"],
    "Тиса": ["ZK"],
    "Інгулець": ["KR", "DP", "KS"],
    "Рось": ["KV", "CK"],
    "Горинь": ["KM", "RV"],
    "Прип'ять": ["VL", "RV", "KV"],
}

# (код, назва, широта, довгота, річка)
STATIONS = [
    ("UA-DNP-001", "Київ", 50.45, 30.52, "Дніпро"),
    ("UA-DNP-002", "Черкаси", 49.44, 32.06, "Дніпро"),
    ("UA-DNP-003", "Дніпро", 48.46, 35.05, "Дніпро"),
    ("UA-DST-001", "Галич", 49.12, 24.72, "Дністер"),
    ("UA-DST-002", "Могилів-Подільський", 48.45, 27.80, "Дністер"),
    ("UA-PBG-001", "Вінниця", 49.23, 28.47, "Південний Буг"),
    ("UA-PBG-002", "Первомайськ", 48.05, 30.85, "Південний Буг"),
    ("UA-DSN-001", "Чернігів", 51.49, 31.29, "Десна"),
    ("UA-DSN-002", "Новгород-Сіверський", 52.00, 33.26, "Десна"),
    ("UA-SDN-001", "Зміїв", 49.68, 36.35, "Сіверський Донець"),
    ("UA-PRT-001", "Чернівці", 48.29, 25.94, "Прут"),
    ("UA-PRT-002", "Яремче", 48.45, 24.55, "Прут"),
    ("UA-TSA-001", "Хуст", 48.18, 23.29, "Тиса"),
    ("UA-HRN-001", "Острог", 50.33, 26.52, "Горинь"),
    ("UA-ROS-001", "Біла Церква", 49.80, 30.11, "Рось"),
    ("UA-PRP-001", "Чорнобиль", 51.27, 30.22, "Прип'ять"),
]

MEASUREMENTS_PER_STATION = 4
FIRST_MEASUREMENT = datetime(2026, 11, 1, 8, 0)


def init_db() -> None:
    con = pg8000.native.Connection(
        user=DB_USER, password=DB_PASSWORD, host=DB_HOST, port=DB_PORT, database=DB_NAME
    )
    try:
        for statement in SCHEMA:
            con.run(statement)

        river_ids: dict[str, int] = {}
        current_levels: dict[str, float] = {}
        for name, length, area, source, mouth, flood, current in RIVERS:
            rows = con.run(
                "INSERT INTO river (name, length_km, basin_area_km2, source_elevation_m,"
                " mouth_elevation_m, flood_level_cm, current_level_cm)"
                " VALUES (:name, :length, :area, :source, :mouth, :flood, :current)"
                " RETURNING id",
                name=name, length=length, area=area, source=source,
                mouth=mouth, flood=flood, current=current,
            )  # fmt: skip
            river_ids[name] = rows[0][0]
            current_levels[name] = current

        region_ids: dict[str, int] = {}
        for name, code in REGIONS:
            rows = con.run(
                "INSERT INTO region (name, code) VALUES (:name, :code) RETURNING id",
                name=name,
                code=code,
            )
            region_ids[code] = rows[0][0]

        links = 0
        for river, codes in RIVER_REGIONS.items():
            for code in codes:
                con.run(
                    "INSERT INTO river_region (river_id, region_id) VALUES (:river, :region)",
                    river=river_ids[river],
                    region=region_ids[code],
                )
                links += 1

        measurements = 0
        for number, (code, name, lat, lon, river) in enumerate(STATIONS, start=1):
            rows = con.run(
                "INSERT INTO station (code, name, latitude, longitude, operator_email,"
                " phone, river_id)"
                " VALUES (:code, :name, :lat, :lon, :email, :phone, :river) RETURNING id",
                code=code, name=name, lat=lat, lon=lon,
                email=f"{code.lower().replace('-', '.')}@riverwatch.example",
                phone=f"+38067{number:07d}",
                river=river_ids[river],
            )  # fmt: skip
            station_id = rows[0][0]

            # Щотижневі вимірювання: рівень коливається довкола поточного
            for week in range(MEASUREMENTS_PER_STATION):
                level = current_levels[river] * (0.9 + 0.05 * ((number + week) % 4))
                con.run(
                    "INSERT INTO measurement (station_id, measured_at, level_cm, temperature_c)"
                    " VALUES (:station, :at, :level, :temp)",
                    station=station_id,
                    at=FIRST_MEASUREMENT + timedelta(weeks=week),
                    level=round(level, 1),
                    temp=round(9.0 - 1.5 * week + 0.1 * number, 1),
                )
                measurements += 1

        total = len(RIVERS) + len(REGIONS) + links + len(STATIONS) + measurements
        print(f"Річок: {len(RIVERS)}")
        print(f"Областей: {len(REGIONS)}")
        print(f"Зв'язків річка-область (N:M): {links}")
        print(f"Гідропостів: {len(STATIONS)}")
        print(f"Вимірювань: {measurements}")
        print(f"Усього записів: {total}")
    finally:
        con.close()


if __name__ == "__main__":
    init_db()
