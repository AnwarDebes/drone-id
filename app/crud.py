"""Database access for the catalog.

Scalar filters run in SQL. Array-valued filters (frequency band, alias text)
run in Python after the SQL filter, which keeps the queries identical on
PostgreSQL and SQLite. The catalog is a curated reference set (hundreds to a few
thousand rows), so this is well within budget; revisit with PG array operators
if the catalog ever grows by orders of magnitude.
"""

from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DroneModel
from app.schemas import DroneCreate, DroneUpdate
from app.scoring import normalize_band


async def get_drone(session: AsyncSession, key: str) -> DroneModel | None:
    stmt = select(DroneModel).where(or_(DroneModel.id == key, DroneModel.slug == key))
    return await session.scalar(stmt)


async def get_by_manufacturer_model(
    session: AsyncSession, manufacturer: str, model_name: str
) -> DroneModel | None:
    stmt = select(DroneModel).where(
        DroneModel.manufacturer == manufacturer, DroneModel.model_name == model_name
    )
    return await session.scalar(stmt)


def _has_band(row: DroneModel, band: str) -> bool:
    target = normalize_band(band)
    bands = {normalize_band(b) for b in (row.control_freq_bands or []) + (row.video_freq_bands or [])}
    return target in bands


async def list_drones(
    session: AsyncSession,
    *,
    manufacturer: str | None = None,
    manufacturer_country: str | None = None,
    category: str | None = None,
    airframe: str | None = None,
    remote_id_supported: bool | None = None,
    weight_min: float | None = None,
    weight_max: float | None = None,
    mtow_min: float | None = None,
    mtow_max: float | None = None,
    freq_band: str | None = None,
    q: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[DroneModel], int]:
    stmt = select(DroneModel)
    if manufacturer:
        stmt = stmt.where(DroneModel.manufacturer.ilike(f"%{manufacturer}%"))
    if manufacturer_country:
        stmt = stmt.where(DroneModel.manufacturer_country == manufacturer_country.upper())
    if category:
        stmt = stmt.where(DroneModel.category == category)
    if airframe:
        stmt = stmt.where(DroneModel.airframe == airframe)
    if remote_id_supported is not None:
        stmt = stmt.where(DroneModel.remote_id_supported == remote_id_supported)
    if weight_min is not None:
        stmt = stmt.where(DroneModel.weight_g >= weight_min)
    if weight_max is not None:
        stmt = stmt.where(DroneModel.weight_g <= weight_max)
    if mtow_min is not None:
        stmt = stmt.where(DroneModel.mtow_g >= mtow_min)
    if mtow_max is not None:
        stmt = stmt.where(DroneModel.mtow_g <= mtow_max)
    stmt = stmt.order_by(DroneModel.manufacturer, DroneModel.model_name)

    rows = list((await session.scalars(stmt)).all())

    if q:
        ql = q.lower()
        rows = [
            r for r in rows
            if ql in r.model_name.lower() or any(ql in a.lower() for a in (r.aliases or []))
        ]
    if freq_band:
        rows = [r for r in rows if _has_band(r, freq_band)]

    total = len(rows)
    return rows[offset : offset + limit], total


async def all_drones(session: AsyncSession) -> list[DroneModel]:
    stmt = select(DroneModel).order_by(DroneModel.manufacturer, DroneModel.model_name)
    return list((await session.scalars(stmt)).all())


async def get_many(session: AsyncSession, ids: list[str]) -> dict[str, DroneModel]:
    if not ids:
        return {}
    stmt = select(DroneModel).where(DroneModel.id.in_(ids))
    return {d.id: d for d in (await session.scalars(stmt)).all()}


def _to_columns(data) -> dict:
    """Pydantic -> column kwargs (enums as values, dates as ISO strings)."""
    return data.model_dump(mode="json", exclude={"slug"}, exclude_unset=False)


async def create_drone(session: AsyncSession, data: DroneCreate) -> DroneModel:
    payload = _to_columns(data)
    drone = DroneModel(slug=data.resolved_slug(), **payload)
    session.add(drone)
    await session.flush()
    await session.refresh(drone)
    return drone


async def update_drone(session: AsyncSession, drone: DroneModel, data: DroneUpdate) -> DroneModel:
    payload = data.model_dump(mode="json", exclude_unset=True)
    for key, value in payload.items():
        setattr(drone, key, value)
    await session.flush()
    await session.refresh(drone)
    return drone


async def delete_drone(session: AsyncSession, drone: DroneModel) -> None:
    await session.delete(drone)
    await session.flush()
