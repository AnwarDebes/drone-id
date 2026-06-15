"""CRUD + filtering for the drone catalog.

Reads are open. Writes are gated behind the X-Admin-Key header. Every write
runs source-citation validation, and keeps the Chroma index in sync.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.deps import get_session, require_admin, semantic_dep
from app.enums import Airframe, Category
from app.models import DroneModel
from app.schemas import (
    DroneCreate,
    DroneListResponse,
    DroneRead,
    DroneUpdate,
)
from app.search import SemanticSearch
from app.validation import validate_sources

router = APIRouter(prefix="/drones", tags=["drones"])


@router.get("", response_model=DroneListResponse, summary="List / filter drone models")
async def list_drones(
    manufacturer: str | None = Query(None, description="Substring match on manufacturer."),
    manufacturer_country: str | None = Query(None, description="ISO 3166-1 alpha-2, e.g. CN."),
    category: Category | None = None,
    airframe: Airframe | None = None,
    remote_id_supported: bool | None = None,
    freq_band: str | None = Query(None, description="Match a control or video band, e.g. 2.4GHz."),
    weight_min: float | None = Query(None, ge=0, description="Min weight_g."),
    weight_max: float | None = Query(None, ge=0, description="Max weight_g."),
    mtow_min: float | None = Query(None, ge=0, description="Min mtow_g."),
    mtow_max: float | None = Query(None, ge=0, description="Max mtow_g."),
    q: str | None = Query(None, description="Free text over model name and aliases."),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> DroneListResponse:
    rows, total = await crud.list_drones(
        session,
        manufacturer=manufacturer,
        manufacturer_country=manufacturer_country,
        category=category.value if category else None,
        airframe=airframe.value if airframe else None,
        remote_id_supported=remote_id_supported,
        weight_min=weight_min,
        weight_max=weight_max,
        mtow_min=mtow_min,
        mtow_max=mtow_max,
        freq_band=freq_band,
        q=q,
        limit=limit,
        offset=offset,
    )
    return DroneListResponse(
        total=total,
        count=len(rows),
        limit=limit,
        offset=offset,
        results=[DroneRead.model_validate(r) for r in rows],
    )


@router.get("/{key}", response_model=DroneRead, summary="Get one model by id or slug")
async def get_drone(key: str, session: AsyncSession = Depends(get_session)) -> DroneModel:
    drone = await crud.get_drone(session, key)
    if not drone:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Drone model not found.")
    return drone


@router.post(
    "",
    response_model=DroneRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
    summary="Create a model (admin)",
)
async def create_drone(
    payload: DroneCreate,
    session: AsyncSession = Depends(get_session),
    sem: SemanticSearch = Depends(semantic_dep),
) -> DroneModel:
    report = validate_sources(payload)
    if not report.ok:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, {"errors": report.errors})

    if await crud.get_by_manufacturer_model(session, payload.manufacturer, payload.model_name):
        raise HTTPException(status.HTTP_409_CONFLICT, "A model with this manufacturer + name exists.")
    if await crud.get_drone(session, payload.resolved_slug()):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Slug '{payload.resolved_slug()}' already in use.")

    drone = await crud.create_drone(session, payload)
    await session.commit()
    sem.index(drone)
    return drone


@router.put(
    "/{key}",
    response_model=DroneRead,
    dependencies=[Depends(require_admin)],
    summary="Update a model (admin)",
)
async def update_drone(
    key: str,
    payload: DroneUpdate,
    session: AsyncSession = Depends(get_session),
    sem: SemanticSearch = Depends(semantic_dep),
) -> DroneModel:
    drone = await crud.get_drone(session, key)
    if not drone:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Drone model not found.")

    drone = await crud.update_drone(session, drone, payload)
    report = validate_sources(drone)
    if not report.ok:
        await session.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, {"errors": report.errors})

    await session.commit()
    sem.index(drone)
    return drone


@router.delete(
    "/{key}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
    summary="Delete a model (admin)",
)
async def delete_drone(
    key: str,
    session: AsyncSession = Depends(get_session),
    sem: SemanticSearch = Depends(semantic_dep),
) -> None:
    drone = await crud.get_drone(session, key)
    if not drone:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Drone model not found.")
    drone_id = drone.id
    await crud.delete_drone(session, drone)
    await session.commit()
    sem.delete(drone_id)
