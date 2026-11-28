# Design

## Context

The repo is a skeleton: `src/codex_hack/` contains only an empty `__init__.py`, and there are no other specs. Three teammates work in parallel:

- The **Twilio** side runs the intake agent. It asks name, what, where and people (see `docs/demo-script.md`), and places the outbound call to the firefighter.
- The **dashboard** side draws pins and the incident list.
- **This change** sits between them. It takes a finished report in, gives back an ingest result to the agent, and exposes incidents as JSON to the dashboard.

The demo happens live on stage, with three callers and venue Wi-Fi. Being reliable and explainable matters more than being clever.

## Goals / Non-Goals

**Goals:**
- A plain Python library with no web framework, so the Twilio server and the dashboard server can both import it.
- Deterministic results for the three demo calls, even with no network.
- Every grouping decision can be explained in one sentence (for the devil's advocate and the Q&A).

**Non-Goals:**
- A general-purpose clustering engine, or scaling beyond one process.
- Accurate geocoding for any address in Thailand.

## Decisions

### 1. Input contract: answers per question, not a raw transcript
The agent already asks one question at a time, so the Twilio side passes each answer as its own field:

```python
CallReport(call_id, received_at, caller_name, what, location, people, transcript=None)
```

- **Why:** we avoid a second extraction pass over a messy transcript, and the read-back step in the script has already confirmed the answers.
- **Alternative considered:** pass the whole transcript and extract the fields with the model. Rejected because it adds latency and another way to fail.
- `transcript` is optional, kept for the dashboard only.

### 2. Classification: OpenAI structured output, with a keyword fallback
- **Primary:** one OpenAI chat call with a JSON schema, `{category, trapped, injured, people_detail}`. The model is read from `OPENAI_MODEL` (default `gpt-5.4-mini`), which keeps "Use of Codex/OpenAI" visible to the judges.
- **Fallback:** if there is no API key, or the call fails or takes longer than 2.5 s, a Thai keyword table takes over: ไฟไหม้, ไฟ, ควัน → fire; แก๊ส, สารเคมี, กลิ่น → hazard; ติด, จม, ชน → rescue. Trapped and injured fall back to `unknown`, except that ไม่มี gives 0.
- **Alternative considered:** compare embeddings of the "what" answers to group calls. Rejected for now: with only four categories, a category label plus distance is easier to explain, and embeddings would need tuning we have no time for.

### 3. Geocoding: local gazetteer first, then Nominatim
- **First:** `fixtures/bangkok_places.json` maps Thai landmark names and aliases to coordinates checked against OpenStreetMap: ตลาดคลองเตย, แยกคลองเตย, ศูนย์การประชุมแห่งชาติสิริกิติ์, ตลาดนัดจตุจักร, and about ten more. Matching is by substring on the spoken location, with the longest alias winning. Road names are left out on purpose: "ถนนพระรามสี่" is longer than "ตลาดคลองเตย" and would win over the landmark.
- **Fallback:** OpenStreetMap Nominatim, limited to the Bangkok area, with a 1.5 s timeout and no API key. It is a weak fallback: during setup it matched "สถานีคลองเตย" to an embassy.
- If both fail, the report is accepted with `location_unconfirmed`.
- **Why:** an on-stage lookup must never depend on the network. The gazetteer also makes the merge distance predictable.
- **Alternative considered:** Google Geocoding. Rejected because it needs a billing key and gives no benefit for the demo.

### 4. Matching: a fixed rule
A report joins an incident when the category is the same, the distance is 500 m or less (haversine), and the incident's latest report is 30 minutes old or less. If several qualify, the nearest wins. Otherwise a new incident opens.

- **Why:** "same type, within 500 metres, within half an hour" can be said out loud and tested directly.
- The thresholds are module constants, so they can be tuned without changing the spec.

### 5. Briefing: a Thai template, not free model text
The briefing is filled from incident fields with a fixed Thai template that matches the briefing line in the demo script. Unknown counts use a fixed phrase: ผู้แจ้งไม่ทราบว่ามีผู้ติดค้างหรือบาดเจ็บหรือไม่ ("the callers did not know whether anyone is trapped or injured").

- **Why:** this guarantees the briefing contains only reported facts and that repeated requests give the same text.
- **Alternative considered:** have the model write the summary. Rejected because it can add details nobody reported, which is the exact failure the devil's advocate will push on.

### 6. Store and API
An in-memory `IncidentStore` guarded by a lock, created once per process. Public API in `codex_hack.incidents`:

- `ingest(report) -> IngestResult`, with fields `status: "new" | "joined"`, `incident_id`, `caller_count`, `classification_source`
- `list_incidents() -> list[dict]`, the JSON-ready incident list, newest first
- `briefing(incident_id, now) -> str`

Whoever runs the web server adds a `GET /incidents` route that returns `list_incidents()`.

### 7. Layout
`src/codex_hack/incidents/` contains:

- `models.py`: report and incident data types
- `classify.py`
- `geocode.py`
- `store.py`: matching and merging
- `briefing.py`
- `__init__.py`: the public API

Tests go in `tests/incidents/`. The three demo calls are in `fixtures/demo_calls.json`.

## Risks / Trade-offs

- **Gazetteer misses a landmark a caller improvises** → Nominatim fallback. On stage, callers stick to the script.
- **Two fires on the same block get merged** → accepted for this version. The dashboard shows every caller's spoken location, so a dispatcher can spot it.
- **A 500 m radius is too tight for vague locations ("แถวพระรามสี่")** → such a report opens its own incident. That is safer than merging wrongly.
- **Model latency on venue Wi-Fi** → 2.5 s timeout, then keyword fallback. Together with the 1.5 s geocoding timeout, ingest stays under the 5 s limit.
- **The two demo fire landmarks are about 440 m apart**, close to the 500 m radius. Fine for the scripted calls; a third caller naming a landmark further away would open a new incident.
- **State is lost on restart** → acceptable for the demo. A replay script can reload `fixtures/demo_calls.json`.

## Open Questions

- Which process hosts `GET /incidents`: the Twilio webhook server or a separate dashboard server? The library works with either.
- Whether to add more landmarks (for example the MRT stations) once their coordinates can be checked.
