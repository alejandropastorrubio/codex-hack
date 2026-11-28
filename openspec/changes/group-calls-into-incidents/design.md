# Design

## Context

This is FloodLink's incident-intelligence step (`docs/floodlink-context.md` §4.3 and §5). The voice side (Twilio plus OpenAI Realtime) hands over a report as soon as the key facts are collected. The orchestrator owns operator alerts, approvals and outbound calls. The dashboard reads the incident list. The repo stack is Python 3.12 with uv (AGENTS.md wins over the TypeScript proposal in the context doc). The demo runs live on venue Wi-Fi, so offline determinism matters more than cleverness.

## Goals / Non-Goals

**Goals:**
- A plain Python library that both the voice server and the dashboard server can import.
- Deterministic results for the demo calls with no network.
- Every decision can be explained in one sentence (`IngestResult.reason`, `link_reason`).

**Non-Goals:**
- Approvals, the incident lifecycle state machine, outbound calls. These live in the orchestrator, and nothing here can dispatch.
- Persistence, and scale beyond one process.

## Decisions

### 1. Input: answers per question
`CallReport(call_id, received_at, location, what, people, caller_name, transcript)`.
- **Why:** the intake agent asks location, danger and people one at a time, so per-question fields avoid parsing a whole transcript again.
- `what` carries everything else the caller said, such as water, the road or danger.
- **Time:** a time without a zone is read as the local clock. Send ISO with an offset.

### 2. Extraction: OpenAI structured output under a deadline, keyword fallback
- **Primary:** one Responses API call with a strict JSON schema (`OPENAI_MODEL`, default `gpt-5.4-mini`), run in a worker thread with a 3.5 s deadline.
- **Fallback:** an English and Thai keyword extractor. It handles clause-local counts, hedges, vague amounts and negations, strips floor, room and house numbers, and reads Thai compound numbers.
- **Every fallback is logged.**
- **Provenance check:** model quotes must appear in the caller's words, otherwise they are dropped.
- **Counts:** must be integers from 0 to 500, otherwise unknown.
- **Alternative considered:** model only. Rejected, because a stage demo cannot depend on venue Wi-Fi.

### 3. Location: curated gazetteer only
- `fixtures/bangkok_places.json` holds real landmarks (coordinates checked by hand against OpenStreetMap) and fictional demo buildings marked `simulated`.
- **Matching:** regardless of spacing; Latin-script names match whole words only; a building beats a landmark, then the longest alias wins.
- **No public geocoder:** context §7 rules out automated Nominatim use.
- **Alternative considered:** a licensed geocoder, deferred. A wrong pin is worse than an unconfirmed one.

### 4. Linking: strong evidence only, otherwise ask the operator
- **Same building, same hazard, within 60 min (of the incident's latest report):** link.
- **Same hazard within 200 m, no confirmed same building:** a new incident with `possible_duplicate_of`. The operator can `merge`.
- **Distance:** measured to the nearest located report in the incident, so the result does not depend on call order.
- **Never auto-linked:** a different named building, or an unconfirmed location.
- **Thresholds:** 200 m and 60 min, the context doc's unvalidated demo heuristics, kept as module constants.
- **Alternative considered:** the model judging same / different / uncertain (context §5.1 step 2). Deferred: the deterministic rule already covers the demo, and the model step can be added behind the same `reason` field.

### 5. Facts: provenance, no sums, visible conflicts
Each count keeps per-report values. When values agree there is one value; when they disagree there is a conflict with the minimum and maximum. Access is blocked if any report says blocked. Priority is `urgent_review` on any trapped, injured or danger signal, computed on every ingest, so the first call already triggers review.

### 6. Briefing: English template, versioned
- **Template:** fixed, with caller-credited details, unknowns and conflicts said out loud, location precision, and a recommended kind of unit.
- **Never:** a unit name, an ETA, or "on the way".
- **Snapshot:** `{incident_id, version, generated_at, text}`, so the orchestrator can freeze it for the officer call and detect changes.
- **Alternative considered:** model-written text. Rejected, because it can invent facts.

### 7. Store
- **In-memory**, with a lock around matching.
- **Idempotent** by `call_id`.
- **Thread-safe:** concurrent first callers make one incident.
- **Private by default:** caller names appear in the JSON only with `include_private=True`.

## Risks / Trade-offs

- **The speech-to-text output of the building name drifts** (for example "demo building eh") → no match, a new unconfirmed incident. Mitigation: rehearse with the real speech-to-text output and add aliases.
- **Two different emergencies in one building with the same hazard get linked** → accepted for this version. Every report and its reason are visible, and splitting a merge is future work.
- **The model is never run on this machine (no key)** → run `scripts/replay_demo.py` once with a key before 17:30. A wrong model name only produces logged fallbacks.
- **State is lost on restart** → acceptable for the demo; `reset()` starts a clean run.

## Open Questions

- Which server hosts `GET /api/incidents`? The library works with either.
