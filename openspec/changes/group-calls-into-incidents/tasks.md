# Tasks

## 1. Setup and fixtures

- [x] 1.1 Add `openai` as a dependency and `pytest` as a dev dependency (`uv add openai`, `uv add --dev pytest`). Add `OPENAI_MODEL=` to `.env.example`. Verify that `uv run pytest` runs (no tests collected yet is fine).
- [x] 1.2 Create `fixtures/demo_calls.json` with the three calls from `docs/demo-script.md` (สมชาย, มาลี, นิรันดร์), with Malee's call 60 s after Somchai's and Niran's 90 s after that. Verify that it loads with `json.load` and has 3 records with every `CallReport` field.
- [x] 1.3 Create `fixtures/bangkok_places.json` with the demo landmarks and their aliases (ตลาดคลองเตย, แยกคลองเตย, ตลาดนัดจตุจักร) plus about 10 common Bangkok landmarks. สถานีคลองเตย and ประตูหนึ่ง were dropped because OpenStreetMap could not confirm them, and Niran's location resolves through ตลาดนัดจตุจักร. Check each coordinate on a map. Verify that ตลาดคลองเตย and แยกคลองเตย are within 500 m of each other.

## 2. Models and classification

- [x] 2.1 Write `src/codex_hack/incidents/models.py` with `CallReport`, `Incident`, `IngestResult` and the category-to-colour map. Rejecting an empty `call_id` or `location` must raise an error that names the field. Verify with a test in `tests/incidents/test_models.py`.
- [x] 2.2 Write `classify.py` with the Thai keyword fallback (category, trapped, injured, people detail). Verify with tests covering: ห้องแถว and ตึกแถว both → fire; the gas line → hazard; "ไม่แน่ใจ" → unknown; "ไม่มี" → 0; "คุณยายติดอยู่ชั้นสอง" → trapped 1.
- [ ] 2.3 Add the OpenAI structured-output path with a 2.5 s timeout, falling back to keywords and setting `classification_source`. Verify with a test that mocks a model failure and checks that the fallback was used, plus one manual run against the real API on the three demo calls.

## 3. Geocoding

- [x] 3.1 Write `geocode.py`: gazetteer lookup (longest alias wins) with Nominatim as fallback (Bangkok area only, 1.5 s timeout) and `location_unconfirmed` when both fail. Verify with offline tests: all three demo locations resolve from the gazetteer, an unknown place gets no coordinates and the flag, and the Nominatim call is mocked.

## 4. Matching and merging

- [x] 4.1 Write `store.py` with `IncidentStore.ingest`: the 500 m / 30 min / same-category rule, nearest wins, and no coordinates always means a new incident. Verify with tests for every scenario under "Attach each report to an incident".
- [x] 4.2 Combine facts on merge: caller count, call ids, first and latest times, the highest trapped and injured counts (keeping `unknown`), and severity. Verify with tests for "Combine facts across callers".
- [x] 4.3 Add `list_incidents()` (JSON-ready, newest first, including each caller's name and spoken location). Verify with a test that ingests the three demo calls and checks the 2-incident result in "Demo calls on the dashboard".

## 5. Briefing

- [x] 5.1 Write `briefing.py` with the Thai template (type, location, callers, minutes ago, people, severity), the unknown-people phrase and the 400-character limit. Verify with tests for every scenario in the `incident-briefing` spec.
- [x] 5.2 Include the current briefing in each incident's JSON, and expose `ingest`, `list_incidents` and `briefing` from `codex_hack.incidents`. Verify with a test that the briefing changes after Malee's call joins.

## 6. Demo check

- [x] 6.1 Write `scripts/replay_demo.py`, which feeds `fixtures/demo_calls.json` through `ingest` one call at a time and prints each ingest result, the incident JSON and the Khlong Toei briefing. Verify that `uv run python scripts/replay_demo.py` prints `new`, `joined`, `new`, then 2 incidents, then a briefing that mentions 2 callers and 1 trapped.
- [x] 6.2 Run `uv run pytest` and `openspec validate --all`, and check that both pass. Add a line to `docs/codex-usage.md` for any part built with Codex.

## Workflow follow-up

- Share the `CallReport` fields with the Twilio teammate and the incident JSON shape with the dashboard teammate before task 4 is done.
- Archive the change once the demo flow works end to end.
