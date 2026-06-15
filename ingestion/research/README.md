# Research dumps (audit trail)

Each `*.json` here is the raw, cited research output for a batch of drone models,
written by the research step before conversion. They are kept in the repo as an
**audit trail**: every value in the catalog can be traced back to the JSON it came
from, including the researcher's `notes` (conflicts between sources, variant
differences, why a field was left null).

These files are the input to `python -m ingestion.convert_research`, which
validates and converts them into catalog YAML under `data/catalog/`. The converter
is a gate: it strips any field not covered by a citation, so nothing uncited
reaches the catalog. The YAML under `data/catalog/` is the source of truth that the
app reads; these dumps are provenance.
