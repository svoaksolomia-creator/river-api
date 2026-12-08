"""REST API RiverWatch на FastAPI.

Запуск:  uv run uvicorn river_api.api:app --reload
Документація (Swagger UI): http://127.0.0.1:8000/docs
"""

from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse, RedirectResponse
from sqlmodel import create_engine

from river_api.config import DATABASE_URL
from river_api.models import Measurement, River, Station
from river_api.repository import ConflictError, Repository, SqlRepository
from river_api.schemas import MeasurementIn, RiverIn, StationIn

engine = create_engine(DATABASE_URL)

app = FastAPI(title="RiverWatch API", description="Моніторинг рівня води в річках України")


# ---------- Залежності: API бачить лише абстракцію Repository (OCP) ----------


def get_river_repo() -> Repository[River]:
    return SqlRepository(River, engine)


def get_station_repo() -> Repository[Station]:
    return SqlRepository(Station, engine)


def get_measurement_repo() -> Repository[Measurement]:
    return SqlRepository(Measurement, engine)


RiverRepo = Annotated[Repository[River], Depends(get_river_repo)]
StationRepo = Annotated[Repository[Station], Depends(get_station_repo)]
MeasurementRepo = Annotated[Repository[Measurement], Depends(get_measurement_repo)]


@app.exception_handler(ConflictError)
def conflict_handler(request: Request, error: ConflictError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": f"Конфлікт даних: {error}"})


def not_found(what: str, item_id: int) -> HTTPException:
    return HTTPException(status_code=404, detail=f"{what} з id={item_id} не знайдено")


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse("/docs")


# ---------------------------------- Річки ----------------------------------


@app.get("/rivers", response_model=list[River], tags=["Річки"])
def list_rivers(repo: RiverRepo, offset: int = 0, limit: int = 100) -> list[River]:
    return repo.list(offset, limit)


@app.get("/rivers/{river_id}", response_model=River, tags=["Річки"])
def get_river(river_id: int, repo: RiverRepo) -> River:
    river = repo.get(river_id)
    if river is None:
        raise not_found("Річку", river_id)
    return river


@app.post("/rivers", response_model=River, status_code=201, tags=["Річки"])
def create_river(data: RiverIn, repo: RiverRepo) -> River:
    return repo.add(data.model_dump())


@app.put("/rivers/{river_id}", response_model=River, tags=["Річки"])
def update_river(river_id: int, data: RiverIn, repo: RiverRepo) -> River:
    river = repo.update(river_id, data.model_dump())
    if river is None:
        raise not_found("Річку", river_id)
    return river


@app.delete("/rivers/{river_id}", status_code=204, tags=["Річки"])
def delete_river(river_id: int, repo: RiverRepo) -> Response:
    if not repo.delete(river_id):
        raise not_found("Річку", river_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/rivers/{river_id}/stations", response_model=list[Station], tags=["Річки"])
def list_river_stations(
    river_id: int,
    rivers: RiverRepo,
    stations: StationRepo,
) -> list[Station]:
    if rivers.get(river_id) is None:
        raise not_found("Річку", river_id)
    return stations.list(river_id=river_id)


# -------------------------------- Гідропости --------------------------------


@app.get("/stations", response_model=list[Station], tags=["Гідропости"])
def list_stations(repo: StationRepo, offset: int = 0, limit: int = 100) -> list[Station]:
    return repo.list(offset, limit)


@app.get("/stations/{station_id}", response_model=Station, tags=["Гідропости"])
def get_station(station_id: int, repo: StationRepo) -> Station:
    station = repo.get(station_id)
    if station is None:
        raise not_found("Гідропост", station_id)
    return station


@app.post("/stations", response_model=Station, status_code=201, tags=["Гідропости"])
def create_station(
    data: StationIn,
    repo: StationRepo,
    rivers: RiverRepo,
) -> Station:
    if rivers.get(data.river_id) is None:
        raise not_found("Річку", data.river_id)
    return repo.add(data.model_dump())


@app.put("/stations/{station_id}", response_model=Station, tags=["Гідропости"])
def update_station(
    station_id: int,
    data: StationIn,
    repo: StationRepo,
    rivers: RiverRepo,
) -> Station:
    if rivers.get(data.river_id) is None:
        raise not_found("Річку", data.river_id)
    station = repo.update(station_id, data.model_dump())
    if station is None:
        raise not_found("Гідропост", station_id)
    return station


@app.delete("/stations/{station_id}", status_code=204, tags=["Гідропости"])
def delete_station(station_id: int, repo: StationRepo) -> Response:
    if not repo.delete(station_id):
        raise not_found("Гідропост", station_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get(
    "/stations/{station_id}/measurements", response_model=list[Measurement], tags=["Гідропости"]
)
def list_station_measurements(
    station_id: int,
    stations: StationRepo,
    measurements: MeasurementRepo,
) -> list[Measurement]:
    if stations.get(station_id) is None:
        raise not_found("Гідропост", station_id)
    return measurements.list(station_id=station_id)


@app.post("/measurements", response_model=Measurement, status_code=201, tags=["Вимірювання"])
def create_measurement(
    data: MeasurementIn,
    repo: MeasurementRepo,
    stations: StationRepo,
) -> Measurement:
    if stations.get(data.station_id) is None:
        raise not_found("Гідропост", data.station_id)
    return repo.add(data.model_dump())
