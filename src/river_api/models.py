"""Доменні класи (вони ж моделі таблиць бази даних).

Зв'язки:
    River 1 ── N Station        (у річки багато гідропостів; гідропост N:1 річка)
    Station 1 ── N Measurement  (у гідропоста багато вимірювань)
    River N ── M Region         (через проміжну таблицю river_region)
"""

from datetime import datetime

from sqlmodel import Field, Relationship, SQLModel


class RiverRegionLink(SQLModel, table=True):
    """Проміжна таблиця для зв'язку N:M між річками та областями."""

    __tablename__ = "river_region"

    river_id: int | None = Field(default=None, foreign_key="river.id", primary_key=True)
    region_id: int | None = Field(default=None, foreign_key="region.id", primary_key=True)


class Region(SQLModel, table=True):
    """Область України, через яку протікає річка."""

    __tablename__ = "region"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=100, unique=True)
    code: str = Field(max_length=2, unique=True)

    rivers: list["River"] = Relationship(back_populates="regions", link_model=RiverRegionLink)


class River(SQLModel, table=True):
    """Річка (поля такі самі, як у класі River з лабораторної роботи №6)."""

    __tablename__ = "river"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=100, unique=True)
    length_km: float
    basin_area_km2: float
    source_elevation_m: float
    mouth_elevation_m: float
    flood_level_cm: float
    current_level_cm: float = 0.0

    stations: list["Station"] = Relationship(back_populates="river")
    regions: list[Region] = Relationship(back_populates="rivers", link_model=RiverRegionLink)


class Station(SQLModel, table=True):
    """Гідропост — пункт спостереження за рівнем води на річці."""

    __tablename__ = "station"

    id: int | None = Field(default=None, primary_key=True)
    code: str = Field(max_length=10, unique=True)
    name: str = Field(max_length=100)
    latitude: float
    longitude: float
    operator_email: str = Field(max_length=100)
    phone: str = Field(max_length=13)
    river_id: int = Field(foreign_key="river.id")

    river: River | None = Relationship(back_populates="stations")
    measurements: list["Measurement"] = Relationship(back_populates="station")


class Measurement(SQLModel, table=True):
    """Одне вимірювання рівня та температури води на гідропосту."""

    __tablename__ = "measurement"

    id: int | None = Field(default=None, primary_key=True)
    station_id: int = Field(foreign_key="station.id")
    measured_at: datetime
    level_cm: float
    temperature_c: float | None = None

    station: Station | None = Relationship(back_populates="measurements")
