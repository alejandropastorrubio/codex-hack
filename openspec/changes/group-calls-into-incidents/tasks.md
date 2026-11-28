# Tasks

## 1. Setup and fixtures

- [x] 1.1 Add `openai` as a dependency and `pytest` as a dev dependency, and add `OPENAI_MODEL=` to `.env.example`. Verify that `uv run pytest` runs.
- [x] 1.2 Write `fixtures/demo_calls.json` with FloodLink callers A and B (same building) and check caller C (a nearby, different building). All fictional. Verify that it loads and every record builds a `CallReport`.
- [x] 1.3 Write `fixtures/bangkok_places.json` with Wat Arun-area landmarks checked against OpenStreetMap by hand, two `simulated` demo buildings about 190 m apart, and the earlier Bangkok landmarks. Verify with `test_geocode.py`.

## 2. Extraction

- [x] 2.1 Write `models.py`: report, extraction, location, incident and result types. Rejected reports name the missing field; naive times are read as local. Verify with `test_models.py`.
- [x] 2.2 Write the keyword extractor: hazard, trapped and injured counts (clause-local, hedges, vague amounts, negations, floor numbers, Thai numbers), vulnerability, access, water level, danger and evidence quotes. Verify with `test_classify.py`.
- [x] 2.3 Write the model path: strict schema, a 3.5 s deadline in a worker thread, logged fallback, quote provenance check, range-checked counts. Verify with tests that mock failure, slowness and bad output.
- [ ] 2.4 Run `uv run python scripts/replay_demo.py` once with a real `OPENAI_API_KEY` and confirm that the calls show `[model]` and the same incidents as `--offline`.

## 3. Location

- [x] 3.1 Write `geocode.py`: gazetteer only, spacing-tolerant, whole words for Latin script, building beats landmark, precision and simulated flags, no network. Verify with `test_geocode.py`.

## 4. Linking and facts

- [x] 4.1 Write the linking rule in `store.py`: same building plus hazard within 60 min links; nearby without the same building is a possible duplicate; a different building or an unconfirmed location never links; each decision returns a reason; ingest is idempotent per call. Verify with `test_store.py`.
- [x] 4.2 Combine facts with provenance, no sums, conflicts, blocked access and `urgent_review` from the first report. Verify with the conflict and unknown tests.
- [x] 4.3 Add operator `merge`, `list_incidents` (private by default) and the thread-safety test. Verify with `test_store.py`.

## 5. Operator briefing

- [x] 5.1 Write the English briefing template in `briefing.py`, with caller-credited details, unknowns, conflicts, location precision, a recommended kind of unit only, and the 600-character limit. Verify with `test_briefing.py`.
- [x] 5.2 Add the versioned snapshot `briefing(incident_id)` and expose `ingest`, `briefing`, `list_incidents`, `merge` and `reset`. Verify with the snapshot and public API tests.

## 6. Demo check

- [x] 6.1 Update `scripts/replay_demo.py` for FloodLink. Verify that `--offline` prints `new`, `linked`, `new`, then 2 incidents, then the stage 3 briefing.
- [ ] 6.2 Run `uv run pytest` and `openspec validate --all --strict` and check that both pass. Log Codex-built parts in `docs/codex-usage.md`.

## Workflow follow-up

- Send the voice teammate the `ingest` contract (ISO times with an offset; call `ingest` as soon as location and danger are known) and the dashboard teammate the incident JSON.
- Archive the change once the end-to-end demo works.
