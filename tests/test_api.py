"""E2E-тести REST API з REST-клієнтом (TestClient).

Замість PostgreSQL підставляється InMemoryRepository: API цього не помічає,
бо залежить лише від абстракції Repository (принцип OCP).
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from river_api.api import app, get_measurement_repo, get_river_repo, get_station_repo
from river_api.models import Measurement, River, Station
from river_api.repository import InMemoryRepository

DNIPRO = {
    "name": "Дніпро",
    "length_km": 2201,
    "basin_area_km2": 504000,
    "source_elevation_m": 220,
    "mouth_elevation_m": 0,
    "flood_level_cm": 600,
    "current_level_cm": 310,
}

KYIV_STATION = {
    "code": "UA-DNP-001",
    "name": "Київ",
    "latitude": 50.45,
    "longitude": 30.52,
    "operator_email": "kyiv@riverwatch.example",
    "phone": "+380671234567",
    "river_id": 1,
}


@pytest.fixture
def client() -> Iterator[TestClient]:
    rivers = InMemoryRepository(River)
    stations = InMemoryRepository(Station)
    measurements = InMemoryRepository(Measurement)
    app.dependency_overrides[get_river_repo] = lambda: rivers
    app.dependency_overrides[get_station_repo] = lambda: stations
    app.dependency_overrides[get_measurement_repo] = lambda: measurements
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_river_crud(client: TestClient) -> None:
    created = client.post("/rivers", json=DNIPRO)
    assert created.status_code == 201
    river_id = created.json()["id"]

    assert client.get(f"/rivers/{river_id}").json()["name"] == "Дніпро"
    assert len(client.get("/rivers").json()) == 1

    updated = client.put(f"/rivers/{river_id}", json={**DNIPRO, "current_level_cm": 450})
    assert updated.json()["current_level_cm"] == 450

    assert client.delete(f"/rivers/{river_id}").status_code == 204
    assert client.get(f"/rivers/{river_id}").status_code == 404


@pytest.mark.parametrize(
    "field, bad_value",
    [
        ("name", "Дніпро123"),  # цифри в назві
        ("name", "D"),  # закоротка
        ("length_km", -5),  # від'ємна довжина
        ("mouth_elevation_m", 500),  # гирло вище витоку
    ],
)
def test_river_validation(client: TestClient, field: str, bad_value: object) -> None:
    response = client.post("/rivers", json={**DNIPRO, field: bad_value})
    assert response.status_code == 422


@pytest.mark.parametrize(
    "field, bad_value",
    [
        ("code", "DNP-1"),
        ("code", "ua-dnp-001"),
        ("operator_email", "kyiv@"),
        ("phone", "0671234567"),
        ("phone", "+38067123"),
    ],
)
def test_station_regex_validation(client: TestClient, field: str, bad_value: str) -> None:
    client.post("/rivers", json=DNIPRO)
    response = client.post("/stations", json={**KYIV_STATION, field: bad_value})
    assert response.status_code == 422


def test_station_belongs_to_river(client: TestClient) -> None:
    assert client.post("/stations", json=KYIV_STATION).status_code == 404  # річки ще немає
    client.post("/rivers", json=DNIPRO)
    assert client.post("/stations", json=KYIV_STATION).status_code == 201
    stations = client.get("/rivers/1/stations").json()
    assert [s["code"] for s in stations] == ["UA-DNP-001"]


def test_measurements(client: TestClient) -> None:
    client.post("/rivers", json=DNIPRO)
    client.post("/stations", json=KYIV_STATION)
    measurement = {"station_id": 1, "measured_at": "2026-12-08T08:00:00", "level_cm": 320}
    assert client.post("/measurements", json=measurement).status_code == 201
    assert client.post("/measurements", json={**measurement, "level_cm": -1}).status_code == 422
    assert len(client.get("/stations/1/measurements").json()) == 1
