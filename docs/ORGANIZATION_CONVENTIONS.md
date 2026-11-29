# Organization and naming conventions

## Source of truth

`arko-sanyal-loci/LOCI-MEMORY-ENGINE` is the canonical engine. `arc` is the runtime and `loci-card-papers` holds publications. Preserve existing repository names and their casing; a rename is a separate owner decision. Do not push engine work to the legacy `loci-engine-2` checkout.

## Names and placement

| Item | Convention | Example |
|---|---|---|
| Long-lived branch | `main` | `main` |
| Working branch | `<area>/<short-description>`, lower-case kebab case | `ethics/validate-allocation` |
| Python module/function | lower-case snake case | `ethical_core.py`, `self_determined_resolver` |
| Python class | PascalCase | `CompetenceRecord` |
| Constant or environment variable | upper-case snake case | `TIER_HOT_BOUNDARY` |
| Test file/function | `test_*.py` / `test_*` | `test_ethical_core.py` |
| Documentation | descriptive upper-case process/reference page or lower-case topic page | `CHANGELOG.md`, `docs/PUSH_GUIDE.md` |
| Commit subject | imperative, scoped by content, under about 72 characters | `Validate ethical allocation claims` |

Put engine code in `loci_engine/`, retrieval code in `rag/`, bus code in `coordination_bus/`, tests in `tests/`, operational scripts in `scripts/`, and maintained explanations in `docs/`. Do not move legacy files in `mac-install/` without checking callers and deployment paths.

## Evidence and attribution

Describe observed behavior separately from intended behavior. Link measurements to data or tests; do not state an unverified benchmark as fact. Preserve authorship and provenance records in `AUTHORS.md` and source comments. A commit or pull request should name the contributor and any AI assistance accurately without assigning unverified authorship.

## Review and release record

Keep one `Unreleased` section in `CHANGELOG.md` and group entries under Added, Changed, Fixed, Removed, or Security. Record a change once, in the section matching its effect. Update the relevant README, user guide, or decision record when behavior, setup, interfaces, or architecture changes. The [push workflow](PUSH_WORKFLOW.md) defines the review and notification sequence.
