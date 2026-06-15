"""FastAPI application for the drone identification system."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.routers import drones, health, search
from app.search import get_semantic

API_DESCRIPTION = """
Reference catalog and query API for drone **models**.

**What this is:** a curated, source-cited catalog of drone models plus endpoints
to match an observation to a known model, by free-text description (semantic
search) or by a structured feature set (signature match).

**Two distinctions this system enforces and never blurs:**

1. **Model identification vs operator attribution.** It tells you *what* a drone
   is (model, manufacturer, country of manufacture). It never tells you *whose*
   a given drone is. `manufacturer_country` is the country of the producing
   company; it is not the nationality of an operator and operator attribution is
   out of scope. A Turkish-made or US-made airframe is flown by many nations.

2. **Catalog vs sensor.** This is a database, not a sensing system. It stores
   *whether* a model supports Remote ID and *what* its RF/visual signatures look
   like, so a separate sensing layer can match against it. It does not receive
   Remote ID, capture RF, run radar, or classify camera images. Those need
   hardware and labeled datasets and are Phase 2 (see README).
"""

tags_metadata = [
    {"name": "drones", "description": "CRUD and filtering over the catalog. Writes need X-Admin-Key."},
    {"name": "search", "description": "Match an observation to candidate models."},
    {"name": "meta", "description": "Health and capability."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Touch the semantic backend once so its availability shows up in /health.
    get_semantic()
    yield


app = FastAPI(
    title="Drone Identification API",
    version=__version__,
    description=API_DESCRIPTION,
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

# Permissive CORS for local dev; lock this down before any real deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(drones.router)
app.include_router(search.router)


@app.get("/", tags=["meta"], summary="Service banner + scope")
async def root() -> dict:
    return {
        "service": "Drone Identification API",
        "version": __version__,
        "identifies": "what a drone MODEL is (model, manufacturer, country of manufacture)",
        "does_not_identify": "whose a drone is (operator / nationality attribution is out of scope)",
        "is_a": "reference catalog matched against structured detection inputs",
        "is_not_a": "sensor (no live RF / radar / acoustic / image capture)",
        "docs": "/docs",
    }
