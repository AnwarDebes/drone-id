# Importers

Each importer turns one source into validated, source-cited `DroneCreate` entries.
Whatever the origin, the pipeline runs `app.validation.validate_sources` on the
output, so an entry without citations for its populated specs is rejected, not
trusted.

| Importer | File | Status | Covers | Reliability |
|---|---|---|---|---|
| Manual YAML | `manual_yaml.py` | working | everything in `data/catalog/` | curator-reviewed, as reliable as the cited primary source |
| Manufacturer specs | `manufacturer.py` | scaffold | physical / performance / comms specs | primary source, per-vendor, fragile to page changes |
| FAA UAS DOC | `faa_uas.py` | scaffold | Remote ID / Part 89 compliance (US) | high for compliance facts only |
| EASA | `easa.py` | scaffold | EU class marking + EU Remote ID | high for regulatory bounds, EU focus |

The manual YAML path is the source of truth right now. The scaffolds document
exactly what each automated importer would pull and why it is not built yet; they
raise `NotImplementedError` rather than returning fabricated data.

See `../../SOURCES.md` for the full source list and reliability discussion.
