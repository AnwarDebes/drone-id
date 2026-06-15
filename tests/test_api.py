"""End-to-end API tests against the seeded catalog (DB + Chroma in-process)."""

from __future__ import annotations

import pytest

from tests.conftest import ADMIN_HEADERS

pytestmark = pytest.mark.asyncio


async def test_health(client):
    body = (await client.get("/health")).json()
    assert body["status"] == "ok"
    assert body["database"] is True
    assert body["semantic_search"]["available"] is True
    assert body["semantic_search"]["indexed"] >= 50


async def test_root_states_scope(client):
    body = (await client.get("/")).json()
    # The model-vs-operator distinction must be visible at the root.
    assert "does_not_identify" in body
    assert "operator" in body["does_not_identify"].lower()


async def test_list_all(client):
    body = (await client.get("/drones")).json()
    assert body["total"] >= 50


@pytest.mark.parametrize(
    "query,must_include,must_exclude",
    [
        ("manufacturer_country=CN", {"DJI Mini 4 Pro", "DJI Matrice 350 RTK"}, {"MQ-9A Reaper", "Bayraktar TB2"}),
        ("category=military_strike", {"Bayraktar TB2", "MQ-9A Reaper"}, {"DJI Mini 4 Pro"}),
        ("airframe=fixed_wing", {"Bayraktar TB2", "MQ-9A Reaper"}, {"DJI Mini 4 Pro"}),
        ("freq_band=2.4GHz", {"DJI Mini 4 Pro", "DJI Matrice 350 RTK"}, {"MQ-9A Reaper"}),
        ("freq_band=Ku-band", {"MQ-9A Reaper"}, {"DJI Mini 4 Pro"}),
        ("remote_id_supported=true", {"DJI Mini 4 Pro"}, {"MQ-9A Reaper", "Bayraktar TB2"}),
        ("manufacturer=DJI", {"DJI Mini 4 Pro"}, {"MQ-9A Reaper"}),
        ("q=reaper", {"MQ-9A Reaper"}, set()),
    ],
)
async def test_filters(client, query, must_include, must_exclude):
    # limit high enough that small membership sets are not paginated away
    body = (await client.get(f"/drones?{query}&limit=200")).json()
    names = {x["model_name"] for x in body["results"]}
    assert must_include <= names, f"{query}: missing {must_include - names}"
    assert not (must_exclude & names), f"{query}: should exclude {must_exclude & names}"


async def test_weight_range_filter(client):
    body = (await client.get("/drones?weight_max=300&limit=200")).json()
    names = {x["model_name"] for x in body["results"]}
    assert "DJI Mini 4 Pro" in names
    assert "MQ-9A Reaper" not in names
    for x in body["results"]:
        assert x["weight_g"] is not None and x["weight_g"] <= 300


async def test_get_by_slug_and_404(client):
    ok = await client.get("/drones/dji-mini-4-pro")
    assert ok.status_code == 200
    d = ok.json()
    assert d["manufacturer_country"] == "CN"
    assert d["category"] == "consumer"
    assert len(d["sources"]) >= 1
    assert (await client.get("/drones/does-not-exist")).status_code == 404


async def test_country_is_manufacturer_not_operator(client):
    # The catalog never claims who operates a drone; it only records producer country.
    d = (await client.get("/drones/mq-9a-reaper")).json()
    assert d["manufacturer_country"] == "US"
    assert "operator" not in d  # no such field exists anywhere
    assert "operated_by" not in d


async def test_describe_returns_structured_results(client):
    body = {"text": "small foldable mini camera quadcopter under 250 grams on 2.4GHz", "limit": 5}
    res = (await client.post("/search/describe", json=body)).json()
    assert res["count"] >= 1
    for r in res["results"]:
        assert 0.0 <= r["score"] <= 1.0
        assert "data_confidence" in r["drone"]  # provenance travels with the candidate
    assert "operator" in res["note"].lower() or "whose" in res["note"].lower()


async def test_describe_finds_distinctive_model(client):
    # A query rich in a model's distinctive tokens should surface that model.
    res = (await client.post(
        "/search/describe",
        json={"text": "Bayraktar TB2 Turkish armed fixed wing UAV with inverted V tail pusher propeller", "limit": 3},
    )).json()
    names = [r["drone"]["model_name"] for r in res["results"]]
    assert "Bayraktar TB2" in names


async def test_describe_with_country_filter(client):
    res = (await client.post("/search/describe", json={"text": "military UAV", "manufacturer_country": "US", "limit": 5})).json()
    for r in res["results"]:
        assert r["drone"]["manufacturer_country"] == "US"


async def test_signature_match_consumer(client):
    sig = {
        "freq_bands": ["2.4 GHz", "5.8GHz"],
        "visual_attributes": ["foldable", "quadcopter"],
        "weight_estimate": {"value": 245, "tolerance": 60},
        "size_estimate": {"value": 150, "tolerance": 80},
        "remote_id_fields": {"present": True, "standard": "ASTM F3411"},
        "limit": 3,
    }
    res = (await client.post("/match/signature", json=sig)).json()
    top = res["results"][0]
    # With many sub-250g DJI variants now in the catalog, assert the right CLASS,
    # not one exact SKU: the top match must be a DJI consumer multirotor.
    assert top["drone"]["manufacturer"] == "DJI"
    assert top["drone"]["category"] == "consumer"
    assert top["score"] > 0.5
    assert "data_confidence" in top["drone"]
    assert "ambiguous" in res
    # disclaimer about structured-only matching must be present
    assert "structured" in res["note"].lower()


async def test_signature_match_fixed_wing(client):
    sig = {
        "freq_bands": ["Ku-band", "C-band"],
        "visual_attributes": ["v-tail", "turboprop", "pusher"],
        "weight_estimate": {"value": 4_500_000, "tolerance": 1_000_000},
        "size_estimate": {"value": 20000, "tolerance": 3000},
        "limit": 3,
    }
    res = (await client.post("/match/signature", json=sig)).json()
    assert res["results"][0]["drone"]["model_name"] == "MQ-9A Reaper"


async def test_admin_gate_required(client):
    payload = {
        "model_name": "NoAuth", "manufacturer": "ACME", "manufacturer_country": "US",
        "category": "consumer", "airframe": "multirotor",
    }
    assert (await client.post("/drones", json=payload)).status_code == 401


async def test_create_rejects_uncited_specs(client):
    payload = {
        "model_name": "Uncited", "manufacturer": "ACME", "manufacturer_country": "US",
        "category": "consumer", "airframe": "multirotor", "weight_g": 900,
    }
    r = await client.post("/drones", headers=ADMIN_HEADERS, json=payload)
    assert r.status_code == 400
    assert "errors" in r.json()["detail"]


async def test_create_update_delete_cycle(client):
    payload = {
        "model_name": "ACME Scout", "manufacturer": "ACME", "manufacturer_country": "US",
        "category": "consumer", "airframe": "multirotor", "weight_g": 900,
        "data_confidence": "partial",
        "sources": [{"field": "weight_g", "url_or_citation": "https://example.com/acme", "retrieved_at": "2026-06-14"}],
    }
    created = await client.post("/drones", headers=ADMIN_HEADERS, json=payload)
    assert created.status_code == 201
    slug = created.json()["slug"]

    # duplicate -> 409
    dup = await client.post("/drones", headers=ADMIN_HEADERS, json=payload)
    assert dup.status_code == 409

    # update
    upd = await client.put(f"/drones/{slug}", headers=ADMIN_HEADERS, json={"max_speed_kmh": 50,
          "sources": [{"field": "weight_g, max_speed_kmh", "url_or_citation": "https://example.com/acme"}]})
    assert upd.status_code == 200
    assert upd.json()["max_speed_kmh"] == 50

    # delete
    assert (await client.delete(f"/drones/{slug}", headers=ADMIN_HEADERS)).status_code == 204
    assert (await client.get(f"/drones/{slug}")).status_code == 404
