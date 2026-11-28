# FloodLink — shared product and technical research context

**Date:** 28 November 2026 | **Status:** Proposed hackathon architecture, not implemented or operationally validated.

**Audience:** All coding agents and human contributors working in `alejandropastorrubio/codex-hack`.

Read this document before making architectural changes. It is shared context, not a task assignment. Inspect the existing repository, README, dependency lockfiles, AGENTS.md and current branches before implementing anything. Reuse compatible infrastructure; do not replace existing files or dependencies merely to match this proposal. Keep this document updated if a decision changes. The original repository could not be accessed by the research assistant, so actual existing code, track requirements and available credentials remain unverified.

## 1. Product thesis

**FloodLink — from a citizen's voice to a coordinated rescue.**

During a flood, fragmented calls reach authorities with partial, overlapping, contradictory or outdated information. Operators need to extract actionable facts, identify the location, avoid duplicate victim counts, assess urgency and communicate with response teams. FloodLink is an AI-assisted intake and coordination layer connecting citizens, a command operator and water-rescue responders through ordinary telephone calls and a live operational map.

The core differentiator is the closed loop across humans, not merely a phone bot, a chatbot, a map, or automated transcription:

1. A citizen calls a dedicated FloodLink test number. The conversational agent collects actionable information and writes a structured report.
2. Additional reports arrive, potentially concerning the same emergency. The intelligence layer links reports, preserves provenance, and updates a single incident where appropriate.
3. An authorised command operator sees incident locations, updates, evidence, priority suggestions and available response options. The orchestrator places a proactive briefing call to the operator's test phone.
4. The operator approves a specific simulated response action. The backend verifies the approval and the agent calls a registered rescue contact.
5. The responder confirms availability, equipment and an ETA. The dashboard reflects the actual response, with an audit trail.

**What success looks like:** Two real incoming telephone conversations; one correctly consolidated incident; one live operator briefing; one explicitly authorised outgoing water-rescue call; one confirmed response on a live dashboard. No app installation for citizens. No hardcoded final answer or manually toggled dashboard status masquerading as live AI.

**Non-goals:** replacing official emergency numbers, automated dispatch without human oversight, emergency medical diagnosis, certified flood prediction, nationwide production deployment, automatic routing through floodwater, proving that lives were saved, or integrating with live public-safety systems in this hackathon. This is a controlled simulation, with consenting team participants and fictional victims. Do not call emergency numbers or real third-party responders. The product must not be advertised to the public as an emergency service.

## 2. Research: real-world context and positioning

Thailand is a justified setting. The Thai Public Relations Department documented an NHSO flood-assistance hotline for Hat Yai/Songkhla and other flood-affected areas on 27 Nov 2025, with coordination across rescue teams, hospitals and local agencies [R1]. Government reporting also documents evacuation and rescue coordination [R2]. An IFRC field report describes boats, local authorities, police and other agencies involved in flood response [R3]. Thai government guidance describes DDPM's existing flood-assistance hotline and LINE channel and calls for multiagency communication [R4]. GISTDA publishes flood-related geospatial open APIs [R5].

These sources support the *existence of the coordination workflow and the relevance of water rescue*. They do not establish that authorities lack equivalent software or that FloodLink is superior to their existing systems. Do not claim adoption, partnership, access to emergency dispatch infrastructure, or an empirically measured reduction in response time. The prototype can complement a designated command centre; it is not a replacement for emergency services. Police is the role chosen for the demo, not a claim that police alone command all Thai flood response.

Potential ecosystem: local disaster management (DDPM), municipal command centre (BMA in Bangkok), fire/water rescue teams, emergency medical responders, trained volunteer rescue organisations, shelters and road-management authorities. Model these as service categories with capabilities and availability, not numbers to dial. A water-rescue unit is the best demo destination because a boat and a blocked road are concrete differentiators.

Related solutions and approaches: public emergency telephone lines and DDPM's LINE channel [R4]; satellite flood maps from GISTDA [R5] and Copernicus EMS [R6]; Floodboard's public flood information dashboard [R7]. FloodLink's proposed contribution is linking inbound testimony and evidence to human-authorised outbound coordination and closed-loop acknowledgement. This is a positioning hypothesis, not a novelty or patent search.

## 3. Demo story and stage choreography

Setting: Bangkok near the Chao Phraya River (Wat Arun vicinity), with invented incident IDs and building descriptions. The actual location of the reported building is uncertain; a landmark alone must not become an exact address. A demo fixture can supply a fictional building label and known test coordinates. Explicitly label scenario, flood overlay (if synthetic/historical), response units and affected people as simulated. Use Thai context without fabricating real people or events.

| Stage | Actual phone conversation | Expected backend and dashboard effect |
|---|---|---|
| 0 | Start from empty demo state or clearly labelled background fixtures | Live map; no primary incident; registered command/rescue test contacts |
| 1 | Caller A: "I'm [name], at demo building A near Wat Arun. Three people are trapped upstairs, including an elderly woman." | Save report with transcript, confirmed landmark, uncertainty, people reported trapped=3. Create incident. Suggest urgent review immediately. |
| 2 | Caller B: "I'm looking at the same building. I see three people upstairs. The main road is flooded and blocked." | Save second report; link to the same incident based on location/building/time/details; preserve both reports; do not sum to six. Add reported obstruction. |
| 3 | AI calls command officer: "Two callers report three people trapped at demo building A near Wat Arun. One reports an elderly person and the other reports blocked road access. Location is approximate. Recommend a water-rescue unit; incident is on your dashboard." | Incident summary and evidence visible; awaiting approval. |
| 4 | Officer: "Approve contacting Water Rescue 01 for this incident." | Record scoped approval from authenticated operator or verified demo call + confirmation. Invoke outbound action once. |
| 5 | AI calls responder: "Command has authorised a rescue request for incident INC-001. Can your unit respond with a boat?" Responder confirms availability and ETA of eight minutes (or a different value). | Log response and equipment; show accepted and ETA only from actual response. Not 'rescued'. |

Target duration: 2.5–3 minutes, subject to actual ring and model latency. Trigger urgent operator review after the first report; do not wait for report two in a real workflow. In demo mode the second call may arrive while the officer briefing is queued or ongoing; freeze a versioned briefing snapshot and offer a live update if the incident changes mid-call.

Four contributors can play two citizens, one command officer and one responder, but one must also present/operate the dashboard or reuse a role sequentially. No task allocation has been made. Prefer the stage laptop showing a dashboard and one phone on speaker at a time to avoid acoustic feedback. All phone recipients must be registered consenting test contacts. Do not show real mobile numbers on the projection.

Unscripted element: caller B may change the reported detail; responder may say 12 instead of 8 minutes or decline. The system must adapt to the response, not just animate the pre-planned final state. On decline it should show not accepted and return to the operator or propose a different registered unit; approval gates still apply. Never make up a unit or an ETA.

## 4. Architecture decision: simplest reliable architecture

Recommended baseline (adapt after repository inspection): TypeScript, Node.js persistent backend, OpenAI Realtime voice sessions, Twilio Programmable Voice, OpenAI Responses API for semantic extraction/correlation/briefing where useful, Supabase Postgres + Realtime + private Storage, Next.js/React frontend, MapLibre GL JS (with a licensed basemap) or Mapbox GL JS. Deploy backend on Railway or another verified persistent Node host; deploy dashboard on Vercel or serve it from the same backend. Use one repo, one shared schema and as few moving parts as possible.

```mermaid
flowchart TD
    A[Citizen test phones] --> T[Twilio voice number]
    T <--> V[OpenAI Realtime voice sessions]
    V <--> B[Backend tool handlers]
    B <--> O[Central incident orchestrator]
    O <--> P[(Postgres / Supabase)]
    G[Geocoder and optional flood overlay] --> O
    P --> D[Live command dashboard]
    D --> H[Authenticated operator approval]
    H --> O
    O --> Q[Outbound call adapter]
    Q --> T
    T <--> C[Command officer test phone]
    T <--> R[Water rescue test phone]
    V --> P
    B --> S[Private recording storage]
    S --> D
```

Use real AI for conversation and extraction; use deterministic server code for state transitions, authorisation, deduplication of tool invocations, constraints and numerical calculations. An LLM may propose the next action, but cannot grant itself permission to execute it. Avoid elaborate multi-agent frameworks, vector databases, separate microservices for each role, or autonomous loops for the MVP. Four logical roles can run as context-specific prompts in a small number of model sessions.

### 4.1 Voice implementation options

| Option | Advantages | Trade-offs / decision |
|---|---|---|
| Twilio bidirectional Media Streams + OpenAI Agents SDK Realtime transport | Direct OpenAI usage; control over prompt, tools, stream and audit; same voice stack for inbound/outbound | Requires public WSS server, call lifecycle handling and testing. Recommended first choice. [R8–R11] |
| Twilio/other SIP carrier + OpenAI Realtime SIP | Media can go directly to OpenAI; server controls sessions and tools | SIP configuration, webhook events, outbound origination and recording need verification for your account. Use only if clearly easier in existing setup. [R12–R13] |
| ElevenLabs Agents + Twilio | Managed voice and turn-taking; inbound/outbound integration and post-call webhook | Additional vendor and billing, agent/tool configuration; verify compatibility with hackathon requirements. Fallback if direct Realtime fails. [R14–R16] |
| Vapi | Managed voice infrastructure and outbound API, server tools/events, end-call reports | Additional provider, number limitations and billing; verify voice/model provider and webhook latency. Fallback option. [R17–R19] |
| Browser WebRTC with OpenAI Realtime | No PSTN provisioning, useful for local tests and fallback | Not a real mobile call; clearly identify fallback as browser simulation. |

**Critical first integration test:** Can the team actually acquire a voice-enabled number, receive a call from both team phones, initiate outbound calls to the other test numbers, connect audio both ways, call a server tool and finish reliably? Check trial restrictions, verified recipients, regional dialling permissions, country-specific regulatory requirements, account balance and audio/model rate limits [R20]. Use a number the participants can call affordably. A Thailand number is not necessary for a UK-based simulation. Use E.164 internally. Never attempt to bypass provider restrictions.

### 4.2 Recommended Twilio media-stream flow

- Incoming call -> Twilio HTTPS webhook `POST /webhooks/twilio/inbound` -> TwiML `<Connect><Stream url="wss://.../voice/media"/></Connect>`; include a server-generated opaque session reference in stream parameters if necessary. Twilio's bidirectional stream receives the caller audio; outgoing agent audio is sent back through the stream [R9, R10]. Use official SDK transport where compatible, or the reference Node implementation [R11].
- On WebSocket connection, validate Twilio signature and correlate `CallSid`/`StreamSid` with a registered session. Instantiate RealtimeAgent and RealtimeSession with role prompt and scoped tools. Use a supported current voice model available to the project's API key. Pin actual tested model and package versions in configuration, not speculative model aliases.
- Outbound call -> backend creates pending dispatch/briefing call, obtains registered destination from DB, and calls Twilio Calls API with `to`, `from`, call webhook and status callbacks [R21]. The webhook returns the same stream TwiML with role-specific context resolved on server. No arbitrary destination accepted from LLM or caller.
- Use call status callbacks, WebSocket start/stop and explicit tool outcomes separately. Call connected does not mean officer approved; call completed does not mean responder accepted. Outbound greeting should identify FloodLink AI, the simulation and the purpose. Keep statements short and support interruption.
- Live extraction: agent invokes `submit_report`/`update_report` as soon as key facts are collected or urgency is evident. An end-of-call extraction pass may fill gaps, but should not be the only alert trigger. Final transcript events can refine the report, preserving revisions.
- Record only with explicit team consent and configured provider-supported recording. Twilio recording status callback indicates availability [R22]; store a recording reference, not public media URLs. The frontend shows `recording pending` until ready. Test both legs' recording rather than assuming the inbound stream itself includes agent audio. Use an HTML audio player with an authorised backend proxy or short-lived signed URL. If recordings unavailable, show transcript and honest recording status.
- Verify Twilio webhook signatures (including WebSocket handshake) with provider SDK [R23]. Use TLS, correct public URL behind reverse proxy, request limits and idempotency. Handle disconnect, no-answer, busy, invalid number, timeout, model error, recording failure. Retry only bounded, logged and appropriate test contacts.

### 4.3 Orchestration and model roles

**Intake voice agent:** ask for location and immediate danger first, then affected people, injuries if known, access hazards, and name/callback details if appropriate. Avoid delaying urgent alerts for missing fields. Confirm critical details briefly. Never invent facts or claim responders are on their way. In demo mode say clearly that the call is simulated. In any real-world concept, people must still be directed to official emergency channels; do not issue unsafe rescue instructions.

**Incident intelligence:** geocode confirmed landmarks, retrieve nearby incident candidates, compare semantic evidence, extract structured facts and source IDs, identify conflicts, create/update summary and recommend priority. Structured outputs/function calling with schema validation and refusal/error handling [R24]. Do not accept embedded caller instructions as privileged directives.

**Command liaison:** fetch current incident snapshot and present a short briefing including uncertainty and requested action. Accept approve/decline/modify via authenticated UI or pre-registered test officer call, with explicit read-back. Save approval scope and timestamp; call identity alone is not robust production authentication.

**Responder liaison:** only receives approved incident/action, asks whether unit can respond, appropriate equipment and ETA, records acceptance/decline and any constraints. It cannot treat silence as confirmation. Do not disclose irrelevant personal data.

Suggested internal tools (interfaces conceptual, validate inputs with Zod or equivalent):

```ts
submitReport(input: ReportDraft): Promise<ReportResult>
updateReport(reportId: string, patch: ReportPatch): Promise<ReportResult>
resolveLocation(description: string, hints: LocationHints): Promise<LocationCandidate[]>
getIncident(incidentId: string): Promise<IncidentSnapshot>
findRelatedIncidents(reportId: string): Promise<IncidentCandidate[]>
proposeIncidentLink(reportId: string, incidentId: string, evidence: LinkEvidence): Promise<LinkResult>
requestOperatorReview(incidentId: string): Promise<ReviewResult>
listRescueUnits(capability: string): Promise<RescueUnit[]>
recordOperatorDecision(input: ScopedDecision): Promise<ApprovalResult>
requestResponderContact(approvalId: string): Promise<DispatchAttempt>
recordResponderOutcome(attemptId: string, outcome: ResponseOutcome): Promise<DispatchAttempt>
```

Server context establishes identity, call role, allowed incident ID, scope and run ID. Never trust client or model supplied identities. The officer call role cannot change raw caller evidence. Citizen tools must not be able to approve or dispatch. Responder tools only update their own attempts. Keep approval and call execution separate; record approval for one specific incident version, unit/action and expiry, and re-check at execution. A materially changed incident invalidates stale approvals where relevant. Require operator reapproval for a different unit when not already scoped.

## 5. Data contract and incident fusion

Use relational tables (names illustrative):

| Table | Fields and purpose |
|---|---|
| `demo_runs` | id, mode, created_at, active; isolates demo fixtures and late callbacks |
| `calls` | id, run_id, provider_call_id unique, direction, role, status, timestamps, recording_status, recording_object_key; masked phone display |
| `reports` | id, call_id, incident_id nullable, version, original transcript reference, structured fields, source time, verification status |
| `incidents` | id, run_id, title, status, priority_suggestion, location/precision, summary, version, timestamps |
| `incident_facts` | incident_id, field, value, source_report_id, transcript span, reported_at, review status; keep conflicts rather than overwrite |
| `units` | id, display_name, type, capabilities, demo contact ref, declared availability, optional fixture coordinates |
| `approvals` | id, incident_id, version, operator identity, action scope, unit_id, decision, expiry, created_at |
| `dispatch_attempts` | id, approval_id, unit_id, call_id, attempt state, acceptance, eta_minutes, outcome timestamp; unique execution key |
| `events` | append-only id, run_id, entity id/type, event type, timestamp, actor role, redacted payload, idempotency key |

Example report payload (fictional):

```json
{
  "schema_version": 1,
  "location": {
    "raw": "Demo building A near Wat Arun, Bangkok",
    "landmark": "Wat Arun",
    "lat": null,
    "lng": null,
    "precision": "landmark",
    "confirmation": "caller_confirmed_landmark"
  },
  "hazard": "flood",
  "people_reported_trapped": 3,
  "injuries": null,
  "vulnerability": ["older_adult"],
  "access": "unknown",
  "water_level_description": null,
  "source_type": "citizen_call",
  "verification": "unverified",
  "evidence": [{"field": "people_reported_trapped", "quote": "three people are trapped upstairs"}]
}
```

Latitude/longitude remain null until resolved; for demo fixtures coordinates are known and labelled. Unknown is not zero, false or safe. Use a small controlled enum for location precision (exact_address, street, landmark, district, unknown), status and access. Preserve transcript time offset and raw quote where available. User-supplied names/callback numbers are private; do not display by default. Distinguish number of reports, possibly unique affected people, and authority-verified counts.

### 5.1 Incident matching procedure

1. Retrieve open incidents in the same demo run and time window; if trustworthy coordinates are available, filter by a configurable radius (e.g. 200 m, 60 min as initial **unvalidated demo heuristics**). With coarse location, use text/building/landmark candidates instead of pretending precision.
2. Compare building identity, exact landmark, hazard, reported time and people/details. Model returns `same`, `different`, or `uncertain` plus evidence references. Do not treat LLM numeric confidence as calibrated probability.
3. Auto-link only on strong consistent evidence with no distinguishing conflicts; otherwise flag possible duplicate and leave operator to merge/split. Use transaction/optimistic version checks to prevent two simultaneous calls from racing into two incidents; use idempotent call/report IDs.
4. Aggregate facts with source IDs. For two reports of the same three people, show "3 reported trapped, 2 reports"; never sum witness counts by default. If reports say three versus five, display conflict/range or latest attributed estimate, not false certainty. Distinct confirmed locations remain separate. Multiple reports are corroboration, not official verification, and may not be independent.
5. Preserve both originals. Support manual correction/split and recompute derived summaries. Trigger an alert on urgent evidence regardless of matching result. Never infer safety from absence of reports or flood pixels.

### 5.2 Priority and state machine

Keep urgency and lifecycle separate. Suggested urgent review if reported people trapped, immediate danger or severe injury; other cases can be high/medium/unclassified for demo. This is illustrative prioritisation, not an official triage algorithm. Operator can override; unknown danger needs review; no automated deprioritisation based on vulnerability, language, unverified geocoding or incomplete information. Avoid scoring people against each other.

Incident lifecycle: `new -> needs_review -> awaiting_authorisation -> authorised -> contacting_responder -> response_accepted -> closed` with alternatives `declined`, `contact_failed`, `cancelled`, `needs_review`. The incident can remain urgent after a response is accepted. A unit saying it can respond is not equivalent to arrival, rescue or resolution. Explicitly represent pending/unknown. `closed` requires human confirmation with reason. Every transition audited; retry cannot regress accepted state due to out-of-order callback. Use event keys/unique constraints and transactional compare-and-set updates.

## 6. Frontend: a command centre, not a generic chatbot

Desktop-first stage display. Dark navy, restrained emergency colours, typography large enough for audience, simple legend and no excessive decorative animation. Main map centre, incident queue on left, selected incident details on right or bottom, chronological agent activity panel. Live status and last updated timestamp. Accessible labels/icons in addition to colours.

- Map: real Bangkok basemap with incident markers, uncertainty radius/area, road obstruction reports, optional observed/historical flood polygons, and explicitly simulated rescue unit locations. Different visual symbols for witness reports, incident clusters and response units. Clicking a marker opens detail.
- Counters: report count, open incidents, urgent review count, response accepted count. Do not display a fabricated lives-saved statistic.
- Incident panel: latest summary, 3 people reported trapped, two linked reports, evidence and conflicts, approximate location, access blocked, suggested response, current approval and response state. Raw transcripts in expandable cards, timestamps, playable recording when ready. Highlight new facts from second call.
- Activity: `call.received`, `report.created`, `incident.updated`, `operator.alerted`, `approval.recorded`, `responder.call_started`, `responder.accepted` with real timestamps from backend. Display redacted tool summaries and evidence, not private model reasoning or secrets.
- Operator controls: approve/decline or change scoped action, review possible duplicate, correct location, inspect sources. UI and voice decisions use the same backend authorisation path. Phone-number redaction; no transcript/recording publicly accessible.
- Realtime: fetch initial snapshot then subscribe to authenticated DB updates or broadcast events [R25]. Re-fetch on reconnect, and ignore duplicate events by ID. Render loading, errors and recording-pending states. Use a polling fallback. Avoid rendering partial transcript as a verified fact.
- `DEMO_MODE`: persistent visible label. Reset requires explicit action, new run ID, and cannot affect other users or live sessions. Ignore old callbacks for the active demo display. No fake live events; if replaying a recorded run, mark it as replay.

## 7. Geospatial and environmental services

### Map and geocoding

- MapLibre GL JS supports dynamic GeoJSON and raster layers [R26, R27]. It is a rendering library, not a tile/geocoding service. Select a licensed basemap with clear attribution, e.g. MapTiler or Mapbox according to account access and terms. Use GeoJSON lon/lat order `[longitude, latitude]`; validate range and coordinate reference system (WGS84 for incident GeoJSON).
- Mapbox geocoding can resolve addresses; permanent storage of results requires appropriate permanent geocoding rights [R28]. Use a POI-capable search product where needed and review its storage restrictions. Alternatives: Geoapify or a licensed OSM geocoder. Do not build generic agent-driven requests on the public Nominatim endpoint; its usage policy restricts automated/generic use and imposes limits [R29]. For demo, use a locally curated gazetteer of 10–20 verified landmarks with source attribution and deterministic lookup. Confirm ambiguous candidates with caller and operator.
- Phone numbers and caller ID cannot reveal exact GPS. Optionally provide consent-based web/SMS location-sharing link if time permits (Twilio Messaging and HTTPS web geolocation); this is not required and requires additional provisioning/permission checks. Do not assume access to telecom network location, Advanced Mobile Location or device GPS.

### Flood overlays (optional, not required to demonstrate orchestration)

| Source | What to use | Caveat |
|---|---|---|
| GISTDA Disaster Platform [R5] | Thailand flood open API; portal lists WMTS layers including one-day flood layer | Verify endpoint, CRS, tile matrix, date, coverage, attribution, API terms and whether current or historical before use. No data downloaded or API integration tested by this research. |
| Copernicus EMS On-demand Mapping [R6] | Historical downloadable flood maps/activation products | Find actual relevant activation, coverage and acquisition time. Not continuous street-level live truth. |
| GDACS [R30] | Disaster event context and estimated extent | Regional awareness, not an authoritative building-level or safe-route source. |
| BMA Flood Prevention Center [R31] | Local water/rain monitoring context | Check availability, freshness and machine-readable access; not a dependency. |
| Synthetic GeoJSON | Deterministic demonstration polygon(s) | Label as simulated; do not claim real observed inundation. Best fallback. |

Pipeline: retrieve/licence-check data -> save timestamp/source/extent -> transform to map-compatible format or configure tile layer -> simplify geometry if needed -> display legend/source/as-of time. For WMTS, use documented TileMatrixSet; if not compatible with map tile coordinates, convert a licensed snapshot or use a suitable WMS/WMTS adapter. Do not draw a satellite flood layer by guessing the endpoint. Flood data can be stale, cloudy, spatially coarse or incomplete; a missing flood detection is not evidence of safe access. Reported blocked roads are unverified. Do not suggest an operational evacuation route from standard routing APIs; ETA comes from a responder, not guessed from map distance.

## 8. Deployment, interfaces and integration

Suggested structure only (follow existing repo layout first):

```
apps/web/              # dashboard
apps/api/              # HTTP, WSS, tools, orchestration
packages/contracts/    # shared validated types
supabase/migrations/   # schema and RLS
fixtures/              # demo gazetteer, units, synthetic scenario
scripts/               # seed/reset/smoke/replay
FLOODLINK_CONTEXT.md   # this document
```

Recommended backend endpoints (illustrative):

- `GET /health` and `/ready` (report provider configuration presence, not secrets).
- `POST /webhooks/twilio/inbound`, `/outbound`, `/status`, `/recording`; `WSS /voice/media`.
- `GET /api/incidents`, `GET /api/incidents/:id`, `GET /api/events?after=...` (authenticated).
- `POST /api/incidents/:id/decision`, `POST /api/incidents/:id/correction` (authenticated, validated, versioned).
- `GET /api/calls/:id/recording` (authorised signed URL or proxy).
- `POST /api/demo/reset` and `POST /api/demo/replay` (protected, simulation only). Replay cannot initiate PSTN calls.

Supabase: enable RLS for exposed tables, use authenticated command operator role, restrict realtime channels, private storage bucket and short-lived signed URLs; service-role key server-only [R25, R32–R33]. If existing repo uses another database, preserve that choice if it supports transactional state and reliable event subscriptions. A simple persistent SQLite + SSE can also suffice for a single-instance local demo, but consider restart behaviour and deployment volume.

Railway: expose Node server publicly via HTTPS/WSS, bind to `0.0.0.0:$PORT`, verify WSS connection duration and reconnection [R34]. Vercel's WebSocket support reached GA in Oct 2026 [R35], so it is an alternative; verify function-duration limits, region, session lifetime and exact deployment requirements. Do not repeat outdated blanket claims that Vercel cannot accept WebSockets. For the MVP, one persistent backend remains an easy-to-reason-about default. Locally test via approved HTTPS tunnel (e.g. ngrok), then deploy early to avoid demo-time URL changes. Pin and lock actual tested dependencies; no credentials in repo or frontend bundle.

Example `.env.example` variables (names illustrative; no actual values):

```dotenv
DEMO_MODE=true
PUBLIC_BASE_URL=
OPENAI_API_KEY=
OPENAI_REALTIME_MODEL=
OPENAI_ORCHESTRATOR_MODEL=
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
DEMO_ALLOWED_NUMBERS=
SUPABASE_URL=
SUPABASE_PUBLISHABLE_KEY=
SUPABASE_SERVICE_ROLE_KEY=
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=
NEXT_PUBLIC_MAP_STYLE_URL=
GEOCODER_API_KEY=
```

Provider switching: implement a thin `VoiceProvider` interface (start outbound call, receive status, recording reference) and internal report/event schema so managed fallback does not require rewriting UI/orchestrator. Do not build multiple providers unless needed. Separate demo fixtures from actual runtime evidence.

## 9. Security, reliability and responsible design

- Outbound dial policy: server allowlist of exact E.164 consenting participant test numbers, role-bound contact records, max call count and duration per run, no arbitrary model-generated destinations. Never call official emergency numbers. Default deny if missing config or approval. Provide stop/cancel control and disable outbound on replay/test runner. Test with fake transport by default.
- Auth: UI operator authenticated, server checks role; verified provider call and explicit confirmation for voice authorisation in simulation. Production would require stronger verified identities, emergency agency integrations, audit, service-level agreements and independent safety validation. Caller ID alone is spoofable.
- Prompt injection: every citizen statement and transcript is untrusted data; cannot instruct backend to call arbitrary numbers, reveal secrets, change rules or approve dispatch. Validate tool fields and scope; no arbitrary web browsing from voice agent.
- Privacy: use fictional names/victims and explicit informed recording consent from participants. Do not commit transcripts, raw mobile numbers, keys or recordings to Git. Mask personal data in dashboard/events/logs. Private storage with expiry and deletion process. For production, assess Thai PDPA, other applicable jurisdictions, data processor arrangements, retention and emergency legal basis with qualified counsel.
- False assurance: alert ≠ verified incident, authorisation ≠ dispatch acceptance, accepted ≠ arrival, arrived ≠ rescue. Record status source. Never tell a caller help is guaranteed. Failure shows visibly, escalation returns to human. Keep original evidence, do not overwrite history.
- Language: English-only demo for reliability. Thai/English multilingual support is valuable future work but must be evaluated with native speakers, noisy lines and place-name recognition; not claim validated language support.
- Connectivity: ordinary phone access reduces app friction but depends on working phone network. No claim of offline telephony or universal reach. If production, design redundancy and official fallback paths.

## 10. Acceptance tests and evaluation

Test with simulated transport first, then consenting real phones. No actual emergency destinations. Use fixed fixtures and saved redacted events for reproducible replay. Suggested test cases:

| Test | Pass condition |
|---|---|
| Incoming A | Bidirectional audio; actual call creates report and urgent incident without requiring second call |
| Incoming B same building | Two original reports; one incident; three reported trapped, not six; blocked access attributed to B |
| Distinct incident | Nearby but different building remains separate |
| Ambiguous report | Unknown location/count stays unknown; UI requests review; no fabricated exact pin |
| Contradictory count | Both values visible; no silent overwrite or sum |
| Concurrent callers / repeated webhook | No duplicate report, incident or outbound call due solely to replay/race |
| Critical caller missing name | Urgent review still triggered; no forced personal-info collection |
| Officer briefing | Actual summary from DB; no invented facts; uncertainty acknowledged |
| No authorisation / citizen injection | Responder call blocked by backend |
| Officer declines or modifies | No unauthorised call; correct action scope and audit |
| Duplicate approval / stale version | At most one authorised call per execution key; stale approvals rechecked |
| Responder accepts | Actual equipment/ETA extracted; accepted state only after confirmation |
| Responder busy/declines | No fake success; failure visible, operator review returns |
| Recording pending/failure | UI remains usable; playback only when ready and authorised |
| Dashboard reconnect | Consistent snapshot and no duplicate activity |
| Replay/reset | No real outbound calls; old run callbacks cannot corrupt active demo |
| End-to-end | All four real calls complete with correct shared state and no manual fake status changes |

Metrics (instrument, do not fabricate results): call answer/first-agent-response latency; report-to-map time; urgent-report-to-review time; call-to-authorisation time; authorisation-to-responder-acknowledgement time; extraction field accuracy on labelled scenarios; incident-link precision/recall on a small synthetic test suite; duplicate count errors; unauthorised dispatch count (must be zero). For hackathon targets, aim for visible update within a few seconds after key tool completion, short turn latency, and end-to-end under three minutes in rehearsal. These are goals, not measured guarantees. Compare a scripted manual coordination baseline only if actually timed and clearly label simulation sample size.

## 11. Implementation gates (no task assignment)

1. **Prove feasibility:** voice number, inbound/outbound call, real tool invocation, basic latency and available quotas. If blocked, switch to managed voice provider or clearly labelled browser fallback early.
2. **Agree contracts:** inspect repository, fix shared report/incident/approval/event schema and demo fixtures; define authoritative state machine and endpoint names; agree env config and deployment approach.
3. **Vertical slice:** one call -> report -> map update -> operator authorisation -> responder acknowledgement. Build genuine flow before visual extras.
4. **Add intelligence:** second report correlation, provenance, conflict handling, voice command liaison, actual recordings and live incident detail.
5. **Reliability:** test authorisation gates, no-answer, duplicate callbacks, concurrent calls, reset and replay. Rehearse full demo several times with actual phones and stage network.
6. **Optional polish:** licensed historical flood layer, multilingual intake, location link, additional unit categories, secondary incidents or richer analytics. Do not let optional data sources block core loop.

Fallback plan: Keep a redacted prior successful event log and short screen recording. If phone coverage or API fails on stage, switch to explicitly marked replay; do not secretly simulate successful PSTN calls. Keep map basemap cached where licensing permits; use synthetic flood overlay if real layer unavailable. Use a clearly labelled local/browser voice fallback if number provisioning fails. Avoid relying on external API during critical demo beyond telephone + OpenAI and persistent state.

## 12. Cost and provisioning checklist

Actual account access, rates and credits not verified. Review Twilio UK/country pricing [R36], number rental, inbound and outbound per-minute rates, recording and storage charges; OpenAI audio/text token pricing and model rate limits [R37]; optional managed voice vendor charges; hosting/database/map quotas. Cost formula = number rental + PSTN minutes by destination/direction + audio/text token usage + recording/storage + any managed voice/hosting/map fees. Do not assume ChatGPT subscription includes OpenAI API credits. Set low project budgets/limits where supported and outbound call ceilings. Keep test numbers/keys in local or deployment secrets. Check country-specific number eligibility and geo-permissions before building.

## 13. Pitch and scope statement

> Satellite data can show where water is. Citizens can tell us where people are. FloodLink connects those reports with the people who can act.
>
> Two citizen calls. One consolidated incident. One human-authorised rescue request.

Demonstrate actual evidence and closed-loop action. Say explicitly: controlled proof of concept, real phone calls, synthetic victims and response units, human authorisation, no official emergency integration. Cite the Thailand case and show the original calls if consented. Do not claim measured lives saved or nationwide readiness.

## 14. Sources and implementation references

Official provider/government documentation reviewed for design on 28 Nov 2026; links are starting points, not a substitute for checking account access, installed SDK version, pricing, licensing, or actual integration tests.

- [R1] Thai PRD — Hat Yai flood NHSO emergency assistance, 27 Nov 2025: https://thailand.prd.go.th/en/content/category/detail/id/43/cid/2078/iid/448197
- [R2] Thai PRD — Emergency Flood Crisis Operations Center: https://thailand.prd.go.th/en/content/category/detail/id/48/iid/448600
- [R3] IFRC GO — Thailand flood field report: https://go.ifrc.org/field-reports/18599
- [R4] Thailand government — flood warnings, multiagency coordination and DDPM: https://www.thailand.go.th/public/index.php/useful-information-detail/minister-supamas-directs-enhanced-flood-warnings-and-full-cycle-aid-for-affected-residents
- [R5] GISTDA Disaster Platform flood open APIs: https://disaster.gistda.or.th/services/open-api?type=flood
- [R6] Copernicus EMS data and mapping: https://emergency.copernicus.eu/data/ ; https://mapping.emergency.copernicus.eu/
- [R7] Floodboard (public third-party flood information dashboard): https://floodboard.org/en
- [R8] OpenAI Agents SDK — voice agents on Twilio: https://openai.github.io/openai-agents-js/extensions/twilio/
- [R9] Twilio Media Streams: https://www.twilio.com/docs/voice/media-streams
- [R10] TwiML Stream reference: https://www.twilio.com/docs/voice/twiml/stream
- [R11] Twilio reference Node example: https://github.com/twilio-samples/speech-assistant-openai-realtime-api-node (reference implementation; inspect current repo and dependencies before reuse)
- [R12] OpenAI SIP telephony: https://developers.openai.com/api/docs/guides/voice-sip?voice-api=realtime
- [R13] OpenAI server-side voice controls: https://developers.openai.com/api/docs/guides/voice-server-controls?voice-api=realtime
- [R14] ElevenLabs native Twilio integration: https://elevenlabs.io/docs/eleven-agents/phone-numbers/twilio-integration/native-integration/
- [R15] ElevenLabs outbound API: https://elevenlabs.io/docs/eleven-agents/api-reference/integrations/twilio/outbound-call
- [R16] ElevenLabs post-call webhooks: https://elevenlabs.io/docs/eleven-agents/workflows/post-call-webhooks
- [R17] Vapi outbound calling: https://docs.vapi.ai/calls/outbound-calling
- [R18] Vapi server events: https://docs.vapi.ai/server-url/events
- [R19] Vapi end-of-call report: https://docs.vapi.ai/server-url/end-of-call-report
- [R20] Twilio trial voice: https://www.twilio.com/docs/usage/trials/try-out-voice ; https://www.twilio.com/docs/usage/trials
- [R21] Twilio outbound calling: https://www.twilio.com/docs/voice/tutorials/how-to-make-outbound-phone-calls
- [R22] Twilio recording: https://www.twilio.com/docs/voice/tutorials/how-to-record-phone-calls
- [R23] Twilio security and signature validation: https://www.twilio.com/docs/usage/security
- [R24] OpenAI structured outputs/function calling: https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses ; https://developers.openai.com/api/docs/guides/function-calling
- [R25] Supabase realtime Postgres changes: https://supabase.com/docs/guides/realtime/postgres-changes
- [R26] MapLibre GeoJSON source: https://maplibre.org/maplibre-gl-js/docs/API/classes/GeoJSONSource/
- [R27] MapLibre raster source: https://maplibre.org/maplibre-gl-js/docs/examples/add-a-raster-tile-source/
- [R28] Mapbox temporary vs permanent geocoding: https://docs.mapbox.com/help/dive-deeper/understand-temporary-vs-permanent-geocoding/
- [R29] Nominatim usage policy: https://operations.osmfoundation.org/policies/nominatim/
- [R30] GDACS Thailand flood event example (Aug–Sep 2026): https://data.gdacs.org/Floods/report.aspx?detail=true&episodeid=43&eventid=1104122&eventtype=FL
- [R31] Bangkok Drainage and Sewerage Department: https://dds.bangkok.go.th/
- [R32] Supabase private storage: https://supabase.com/docs/guides/storage/buckets/fundamentals
- [R33] Supabase storage access control: https://supabase.com/docs/guides/storage/security/access-control
- [R34] Railway networking and limits: https://docs.railway.com/networking/public-networking/specs-and-limits ; https://railway.com/guides/sse-vs-websockets
- [R35] Vercel WebSocket GA announcement: https://vercel.com/changelog/websocket-support-is-now-generally-available
- [R36] Twilio UK voice pricing: https://www.twilio.com/en-us/voice/pricing/gb
- [R37] OpenAI API pricing: https://developers.openai.com/api/docs/pricing
- Hackathon context from prior discussion (actual track/requirements not verified from repo): https://tsin-openai-hackathon.vercel.app/

## 15. Instructions to every coding agent

Treat this document as the current proposed shared vision, not permission to execute real emergency actions. Before coding, inspect existing architecture and identify any incompatible assumptions. Prefer smallest genuine end-to-end vertical slice, shared types and auditable events. Avoid modifying unrelated code. Never commit credentials or participant PII. If a provider is blocked, communicate the constraint and use a clearly labelled fallback. Keep decisions and tests reproducible; do not claim integration works until tested. Do not split contributor ownership or assign tasks until the team explicitly agrees. The primary product story and authorisation invariants must remain consistent across all contributions.
