# Tasks

Group 1 comes first. After it, groups 2 to 4 (server) and group 5 (pages) can go to different people. Pages can be built against the event formats in design decision 6 before the server side is finished.

## 1. Preconditions and API check

- [x] 1.1 Confirm `add-browser-voice-intake` is applied. Verify that `uv run python -m codex_hack` starts, a call from `http://localhost:8000` connects and the agent greets, and `uv run pytest` passes.
- [x] 1.2 Check the two assumptions behind design decision 1. In `POST /api/call`, read the call ID from the `Location` header of the `calls.create` response, or call `/v1/realtime/calls` with httpx if the SDK hides it. Then open `client.realtime.connect(call_id=...)` and log each event type. Verify with one browser call: the server log shows the call ID, `conversation.item.input_audio_transcription.completed` and `response.output_audio_transcript.done`. Write the outcome (sideband or browser-forwarding fallback) into design.md decision 1.

## 2. Incident state and events

- [x] 2.1 Create `src/codex_hack/incidents.py` with the Incident, Report and Assignment model and a store, as in design decision 2. The store supports: create, link a report (merge details), append transcript lines, add an assignment, claim, record a decision, mark a report disconnected, and JSON snapshot. Each change calls a publish hook. Verify with `tests/test_incidents.py`:
  - a linked report merges details and adds no assignment;
  - a claim succeeds only from ringing;
  - decision fields are stored;
  - the snapshot round-trips as JSON.
- [x] 2.2 Create `src/codex_hack/events.py` with the broadcaster and `GET /api/events` (roles dashboard and officer, snapshot first, keepalive every 15 s, duty roster from open officer streams), as in design decision 6. Verify with `tests/test_events.py` on the stream generator:
  - a dashboard subscriber gets the snapshot, then incident events;
  - an officer subscriber gets only its agency's ring events;
  - opening and closing an officer stream publishes the updated roster.

## 3. Intake reporting

- [x] 3.1 Create `src/codex_hack/sideband.py`, as in design decisions 1 and 5. It attaches to a call ID and routes transcript lines to the right report or briefing. It passes function calls to registered handlers, then sends the `function_call_output` and `response.create`. It queues system messages until `response.done` and marks the call disconnected when the socket closes. Verify with `tests/test_sideband.py` using a fake connection:
  - transcript lines land in order;
  - a tool call gets an output, then `response.create`;
  - a system message sent during an active response waits for `response.done`.
- [x] 3.2 Add `report_incident` to the intake session in `agent.py`, together with the open-incident list and the linking rule (design decisions 3 and 4). Make `POST /api/call` register the caller call and attach its sideband. The handler creates or links the incident and dispatches the first agency through a dispatch hook. Verify with `tests/test_intake_reporting.py`:
  - a new incident dispatches its first agency;
  - `same_incident_id` links the report, dispatches nothing, and sends a system message to in-briefing calls;
  - the output says no_unit when nobody of that agency is on duty;
  - the session instructions list open incidents.

## 4. Dispatch and briefing

- [x] 4.1 Create `src/codex_hack/dispatch.py` and `POST /api/officer/call`, as in design decision 7. Covers: dispatching an agency, ring and ring_stop events, a resent ring when a ringing incident changes, the timeout (`RING_TIMEOUT_S`, default 90), claiming, 404 for an unknown incident, 409 if already taken, and 502 that reverts the assignment to ringing. Verify with `tests/test_dispatch.py`:
  - only the agency's responders are rung;
  - two answers give 200 and 409;
  - a short injected timeout marks the assignment unanswered and sends ring_stop;
  - a failed call creation leaves the assignment ringing.
- [x] 4.2 Create `src/codex_hack/briefing.py` with `briefing_session_config(incident, agency)` and the `record_response` and `request_agency` handlers (design decisions 4 and 8). Verify with `tests/test_briefing.py`:
  - the instructions contain the incident fields, both report transcripts, the other agencies' statuses and `requested_by`;
  - accept stores the name and arrival time;
  - decline stores the reason;
  - `request_agency` dispatches rescue with `requested_by`;
  - a second request for rescue rings nobody, and its output reports rescue's status.
- [x] 4.3 Relay decisions, timeouts and escalation outcomes to connected callers as system messages, skipping disconnected ones (design decision 5). Write the end-to-end flow and module map in `docs/architecture.md`. Verify with `tests/test_relays.py`: an accept reaches the connected caller and not the disconnected one. Also check that every module named in `docs/architecture.md` exists.

## 5. Pages

- [x] 5.1 Move the WebRTC and transcript code from `web/call.html` into `web/voice.js` (design decision 9), make `call.html` import it, and mount `web/` at `/web`. Verify that a browser call still connects, greets and shows the transcript in order, and that `uv run pytest` passes.
- [ ] 5.2 Create `web/officer.html` and `GET /officer`, as in design decision 9:
  - go-on-duty form, ring tone, vibration and wake lock;
  - the ringing card updates on changes and shows "requested by";
  - Answer calls `/api/officer/call` through `voice.js`;
  - taken and unanswered states;
  - live transcript.

  Add a "Responders' phones" section to the README with the cloudflared command and the `/officer` URL. Verify on a real phone through the tunnel: go on duty, get rung by a browser intake call, answer, and hear the briefing with the incident details.
- [x] 5.3 Create `web/dashboard.html` and `GET /dashboard`: responder columns per agency, incident cards with a reports counter, one status line per agency with "requested by", arrival time or reason, and collapsible transcripts. Add the `/dashboard` URL to the README. Verify:
  - an incident appears within 2 seconds of the agent reporting it;
  - a linked report updates the same card;
  - a reload mid-briefing shows the current state and transcripts.

## 6. End-to-end check

- [x] 6.1 Run `uv run pytest` and `openspec validate add-officer-dispatch`, and verify both pass.
- [ ] 6.2 Rehearse the demo with the laptop as caller and two phones (police and rescue center) through the tunnel, earphones on the phones:
  1. Caller one reports Asok junction flooded knee-high with cars stalling, and police rings.
  2. Police answers, is briefed, and passes the incident to the rescue center. Police shows handed over and does not ring again.
  3. The rescue center rings with "requested by", answers and accepts with 5 minutes. Caller one, if still connected, hears it.
  4. Caller two reports the water rising at Asok with an elderly woman stuck in her car. The agent links the report without asking and says it is already reported and the rescue center is on the way, with the minutes left. Police does not ring.
  5. The dashboard shows every step.

  Also report a flood at another place once: it must become a new incident. Note results and Codex involvement in `docs/codex-usage.md`.

## 7. Faster call script

- [x] 7.1 Remove the callback number: the intake question, the `report_incident` argument, the incident field and the dashboard row. Verify `uv run pytest` passes.
- [x] 7.2 Intake instructions: no repeating answers or asking to confirm them; the `report_incident` output for a new incident asks for one read-back of what and where with the agency being alerted; the linking question is a repeat caller's only confirmation. A location correction from the caller who created the incident updates it and is relayed to a briefing in progress. Verify with a test for the correction and its relay.
- [ ] 7.3 Briefing instructions: the opening ends by asking accept and arrival minutes; no repeating the responder; "we're going, N minutes" counts as accepting; `request_agency` is called without asking the responder to confirm; the close is one sentence with the decision and arrival time. Verify `uv run pytest` and `openspec validate --all` pass, then rehearse stages 1 to 5 by voice.

## 8. Handover flow

- [x] 8.1 Add the `handed_over` status with `handed_to`, and `accepted_at` on acceptance. `request_agency` takes `hand_over`; a responder who requested an agency and hangs up undecided is handed over, not rung again; `record_response` after a handover changes nothing. Verify with tests.
- [x] 8.2 A linked report tells the caller which accepted unit is on the way and the minutes left, and rings nobody. Verify with a test.
- [x] 8.3 Briefing instructions for handing over, and "passed the incident to you" in the escalation opening. Dashboard shows "Handed over" with the agency. Verify `uv run pytest` and `openspec validate --all` pass.

## 9. Police first, the officer decides

- [x] 9.1 Remove `agency` from `report_incident` and the intake instructions; the server dispatches every new incident to police. Verify with a test that a trapped person still rings police only.
- [x] 9.2 Police briefing: when the facts show someone trapped, hurt or in danger, or a fire, the opening recommends the rescue center and asks whether police takes it or passes it on. Verify `uv run pytest` and `openspec validate --all` pass.

## 10. Urgent, no confirmations

- [x] 10.1 Intake and briefing instructions sound urgent (short, firm, no pleasantries) and the voice plays slightly faster. No read-back after reporting; a matching repeat call is linked without asking; the briefing closes without repeating the decision. Verify the session config with the API and `uv run pytest`.
- [x] 10.2 Remove the "Simulation" label from the police command page (team decision), keeping the Replay/Live feed label. Verify in the browser.

## Workflow follow-up

- Archive with `openspec-archive-change` after `add-browser-voice-intake` is archived, so its specs exist first.
