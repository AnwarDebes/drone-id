# Catalog YAML schema

One file per drone model under `data/catalog/<category>/<slug>.yaml`. Each file is
parsed into `app.schemas.DroneCreate`, schema-validated, then citation-validated.

## Required

| Field | Type | Notes |
|---|---|---|
| `model_name` | string | Product/platform name. |
| `manufacturer` | string | Producing company. |
| `manufacturer_country` | string | ISO 3166-1 alpha-2 of the **producer** (CN, US, TR, FR...). Not an operator nationality. |
| `category` | enum | consumer, commercial, racing, fixed_wing, vtol, military_isr, military_strike, other |
| `airframe` | enum | multirotor, fixed_wing, hybrid_vtol, single_rotor |

## Optional spec fields (null = unknown)

- Identity: `aliases` (list), `slug` (derived if omitted), `description`
- Physical: `length_mm`, `width_mm`, `height_mm`, `diagonal_mm`, `weight_g`, `mtow_g`
- Performance: `max_speed_kmh`, `range_km`, `endurance_min`, `max_altitude_m`, `max_payload_g`
- Comms: `control_freq_bands` (list), `video_freq_bands` (list), `control_protocol`, `gnss_support` (list)
- Detection signatures: `remote_id_supported` (bool), `remote_id_standard`, `radar_cross_section_class` (micro/mini/small/medium/large), `acoustic_notes`, `visual_identifiers`
- Media: `reference_image_urls` (list)

Controlled vocabularies for bands and GNSS live in `app/enums.py`. Use those exact
tokens (e.g. `2.4GHz`, `5.8GHz`, `C-band`, `Ku-band`; `GPS`, `GLONASS`, `GALILEO`, `BEIDOU`).

## Provenance (this is what makes an entry acceptable)

```yaml
data_confidence: verified        # verified | partial | unverified
sources:
  - field: "weight_g, length_mm, control_freq_bands"   # field(s) this source backs, or "*"
    url_or_citation: "https://example.com/specs"
    retrieved_at: 2026-06-14
```

Rule enforced by `app.validation`: **every populated spec field must be covered by
a source** (a source whose `field` names it, or a `*` wildcard source). Entries
that populate a spec without a citation are rejected by `python -m ingestion.seed`.
Leave unknown fields out (or `null`) rather than guessing.
