# Data sources

There is no single global API that lists every drone model with full specs. The
catalog is therefore assembled from several sources, each with a different scope
and reliability. Every populated spec field in the database carries a citation
back to one of these (see the `sources` array on each entry and `data/SCHEMA.md`).

This file documents what each source covers and how far to trust it. The goal is
that anyone reading an entry can trace each number back to where it came from.

## How reliability is rated

- **High**: primary, authoritative, and specific to the field (manufacturer spec
  page for physical specs, regulator for compliance facts).
- **Medium**: reputable secondary source that aggregates primary data; good for
  cross-checking and for fields the primary source omits.
- **Context only**: useful for background, not cited as the sole source of a spec.

A field is only marked in an entry if a source at **Medium or High** supports it.
Conflicts between sources are recorded in the entry notes, and the manufacturer or
regulator figure wins.

## Sources

### 1. Manufacturer spec sheets and manuals
- **Examples**: dji.com / enterprise.dji.com, parrot.com, baykartech.com, ga-asi.com.
- **Covers**: physical dimensions, weight, MTOW, performance (speed, endurance,
  range, ceiling), comms bands, control protocol, GNSS, payload.
- **Reliability**: High for the model's own specs. This is the primary source for
  consumer and commercial drones. Caveats: marketing pages sometimes quote
  best-case numbers (for example transmission range under one regulatory domain),
  and figures change between firmware or hardware revisions. Capture the exact
  page and the variant.

### 2. FAA UAS data (United States)
- **UAS Declaration of Compliance (DOC) list**: https://uasdoc.faa.gov/
  - **Covers**: which models declared Remote ID / Part 89 compliance and under
    which standard (ASTM F3411). Authoritative for the regulatory fact "does this
    model support broadcast Remote ID in the US".
  - **Reliability**: High for compliance facts. US-market models only. Access is
    an interactive search without a clean bulk API, so today these facts enter
    through the manual path citing the FAA or the manufacturer compliance page.
- **FAA / DroneZone registration**: counts and registrant data, not model specs.
  Note: registration tells you a drone exists in a registry, never who is flying a
  specific airframe at a specific time. It is not an operator-attribution source.

### 3. EASA documentation (European Union)
- **Civil drones framework**: https://www.easa.europa.eu/en/domains/civil-drones
  - **Covers**: drone class marking (C0 to C6, which bound weight and speed) and
    EU direct Remote ID (EN 4709-002).
  - **Reliability**: High for regulatory bounds and EU Remote ID. EASA publishes
    standards and guidance rather than a single product database, and class marks
    are largely declared per product by manufacturers.

### 4. Defense and aviation references (military / fixed-wing platforms)
- **Examples**: official USAF fact sheets (af.mil), GA-ASI product pages, Baykar
  product pages, Jane's, Air & Space Forces Magazine, Army Technology / Air Force
  Technology, designation-systems.net, GlobalSecurity.org.
- **Covers**: dimensions, MTOW, endurance, ceiling, payload, general datalink
  architecture (for example C-band line of sight plus Ku-band SATCOM) for
  military ISR and strike platforms.
- **Reliability**: High for manufacturer and official government fact sheets;
  Medium for the aggregators (good for cross-checking, and they cite primaries).
  Important limits: exact RF frequencies, radar cross section, and similar
  signature details are usually classified or simply not published, so those
  fields stay null rather than guessed. Specs also vary by block / variant, which
  is noted per entry.

### 5. Encyclopedic cross-checks
- **Example**: Wikipedia.
- **Covers**: a convenient cross-check and a way to find primary citations.
- **Reliability**: Context only. Used to reconcile conflicts and locate primaries,
  not as a sole source for a spec.

## What is deliberately NOT a source here

- **Anything that claims who operates or owns a specific drone.** Operator and
  nationality attribution is out of scope (see README). The catalog records the
  country of the manufacturer, which is a property of the model, not of any flight.
- **Simulated or estimated sensor data.** This project does not fabricate RF,
  radar, acoustic, or image signatures. Detection-signature fields describe what a
  separate sensing layer could match against, sourced from public technical
  descriptions, not from captured signals.

## Adding a source

When you add or update an entry, cite each populated spec field. The ingestion
validator (`python -m ingestion.seed`) rejects entries whose populated specs are
not covered by a source. See `data/SCHEMA.md` for the citation format and
`ingestion/sources/` for the per-source importer scaffolds.
