"""Схеми вхідних даних REST API з валідацією регулярними виразами."""

import re
from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator

# Назва: українські/латинські літери, пробіл, дефіс, апостроф; 2–100 символів
RIVER_NAME_RE = re.compile(r"^[A-Za-zА-ЩЬЮЯҐЄІЇа-щьюяґєії'’ -]{2,100}$")
# Код гідропоста: UA-ДНП-001 латиницею, наприклад UA-DNP-001
STATION_CODE_RE = re.compile(r"^UA-[A-Z]{3}-\d{3}$")
# Email: ім'я@домен.зона
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
# Український мобільний номер у міжнародному форматі: +380 і 9 цифр
PHONE_RE = re.compile(r"^\+380\d{9}$")


def check(pattern: re.Pattern[str], value: str, message: str) -> str:
    """Перевіряє, що рядок повністю відповідає регулярному виразу."""
    value = value.strip()
    if not pattern.fullmatch(value):
        raise ValueError(message)
    return value


class RiverIn(BaseModel):
    """Дані для створення (POST) та повної заміни (PUT) річки."""

    name: str
    length_km: float = Field(gt=0)
    basin_area_km2: float = Field(gt=0)
    source_elevation_m: float
    mouth_elevation_m: float = Field(ge=0)
    flood_level_cm: float = Field(gt=0)
    current_level_cm: float = Field(default=0.0, ge=0)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return check(RIVER_NAME_RE, value, "назва: лише літери, пробіл, дефіс, апостроф (2–100)")

    @model_validator(mode="after")
    def source_above_mouth(self) -> "RiverIn":
        # Інваріант I3 з ЛР6: річка тече вниз
        if self.source_elevation_m <= self.mouth_elevation_m:
            raise ValueError("висота витоку має бути більшою за висоту гирла")
        return self


class StationIn(BaseModel):
    """Дані для створення (POST) та повної заміни (PUT) гідропоста."""

    code: str
    name: str = Field(min_length=2, max_length=100)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    operator_email: str
    phone: str
    river_id: int = Field(gt=0)

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        return check(STATION_CODE_RE, value, "код поста має формат UA-XXX-000, напр. UA-DNP-001")

    @field_validator("operator_email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return check(EMAIL_RE, value, "некоректний email")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return check(PHONE_RE, value, "телефон має формат +380XXXXXXXXX")


class MeasurementIn(BaseModel):
    """Дані нового вимірювання."""

    station_id: int = Field(gt=0)
    measured_at: datetime
    level_cm: float = Field(ge=0)
    temperature_c: float | None = Field(default=None, ge=-5, le=45)
