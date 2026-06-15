"""Query endpoints: semantic describe + structured signature match.

Both endpoints answer "which catalog MODEL does this observation look like".
Neither attributes an operator or a nationality to an observed drone, and
neither processes raw sensor signals. See the per-endpoint notes below and the
README "Out of scope (Phase 2)" section.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.deps import get_session, semantic_dep
from app.schemas import (
    DescribeCandidate,
    DescribeRequest,
    DescribeResponse,
    DroneSummary,
    SignatureCandidate,
    SignatureRequest,
    SignatureResponse,
)
from app.scoring import DEFAULT_WEIGHTS, rank_models
from app.search import SemanticSearch

router = APIRouter(tags=["search"])

DESCRIBE_NOTE = (
    "Ranks catalog MODELS by semantic similarity to your text. It identifies what "
    "a drone is, never whose it is. Similarity is a search hint, not proof of identity."
)
SIGNATURE_NOTE = (
    "Matches on STRUCTURED observation features only (declared bands, rough size/weight, "
    "visual attributes, whether a Remote ID broadcast was seen). It does NOT process raw "
    "RF, radar, or acoustic signals; that requires a labeled signal dataset which is out "
    "of scope (Phase 2). Results identify a candidate MODEL, never an operator."
)


@router.post("/search/describe", response_model=DescribeResponse, summary="Semantic search by description")
async def describe(
    req: DescribeRequest,
    session: AsyncSession = Depends(get_session),
    sem: SemanticSearch = Depends(semantic_dep),
) -> DescribeResponse:
    if not sem.available:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            f"Semantic search unavailable: {sem.reason or 'not configured'}",
        )

    where = {}
    if req.manufacturer_country:
        where["manufacturer_country"] = req.manufacturer_country.upper()
    if req.category:
        where["category"] = req.category.value if hasattr(req.category, "value") else str(req.category)

    hits = sem.query(req.text, n=req.limit, where=where or None)
    drones = await crud.get_many(session, [h[0] for h in hits])

    results: list[DescribeCandidate] = []
    for _id, dist, _meta in hits:
        drone = drones.get(_id)
        if not drone:
            continue
        sim = max(0.0, 1.0 - dist) if dist is not None else None
        results.append(
            DescribeCandidate(
                drone=DroneSummary.model_validate(drone),
                score=round(sim, 4) if sim is not None else 0.0,
                distance=round(dist, 4) if dist is not None else None,
            )
        )

    backend = sem.model if sem.backend == "sentence_transformers" else sem.backend
    return DescribeResponse(
        query=req.text, count=len(results), backend=backend, results=results, note=DESCRIBE_NOTE
    )


@router.post("/match/signature", response_model=SignatureResponse, summary="Structured signature match")
async def match_signature(
    req: SignatureRequest,
    session: AsyncSession = Depends(get_session),
) -> SignatureResponse:
    models = await crud.all_drones(session)
    ranked = rank_models(req, models)

    results: list[SignatureCandidate] = []
    for drone, sr in ranked:
        if sr.total <= 0:
            continue
        results.append(
            SignatureCandidate(
                drone=DroneSummary.model_validate(drone),
                score=sr.total,
                components=sr.components,
                matched=sr.matched,
                mismatched=sr.mismatched,
            )
        )
        if len(results) >= req.limit:
            break

    # Flag when the top two candidates are too close to separate confidently.
    ambiguous = (
        len(results) >= 2
        and results[0].score > 0
        and (results[0].score - results[1].score) < 0.08
    )

    return SignatureResponse(
        count=len(results),
        weights=DEFAULT_WEIGHTS,
        ambiguous=ambiguous,
        results=results,
        note=SIGNATURE_NOTE,
    )
