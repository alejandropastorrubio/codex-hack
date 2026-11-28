# Design

## Context

This change builds on `add-browser-voice-intake`, which is not applied yet. That change provides:
- `src/codex_hack/agent.py` with `session_config()`;
- `src/codex_hack/server.py` with `POST /api/call`, which creates a WebRTC call through `client.realtime.calls.create(sdp=..., session=...)` and returns the SDP answer;
- `web/call.html`, which renders its transcript from the `oai-events` data channel.

Facts checked on 28 Nov 2026 against the installed `openai` SDK 3.60:
- `client.realtime.connect(call_id=...)` attaches a server-side connection (the "sideband") to an existing call.
- The SDK defines the events `response.function_call_arguments.done`, `conversation.item.input_audio_transcription.completed` and `response.output_audio_transcript.done`.
- `calls.create` returns the raw HTTP response wrapper. Its `.response.headers["location"]` is `/v1/realtime/calls/rtc_…`.
- Verified with a real browser call at 12:37 (task 1.2): a sideband attaches to a WebRTC call and receives every event the page receives, including `conversation.item.input_audio_transcription.completed`. It closes with `ConnectionClosedError` about 1 second after the browser hangs up.

Demo assumption: callers call one at a time, but nothing in the design limits it to one.

## Goals / Non-Goals

**Goals:**
- The server owns all incident state and handles every tool call. Browsers carry audio and render what the server pushes.
- Officer pages reuse the intake page's WebRTC code instead of copying it.

**Non-Goals:**
- Several server processes: one asyncio process holds all state.
- Changing how the intake page renders its own transcript.

## Decisions

**1. The server attaches a sideband to every call.**
After `calls.create`, the server reads the call ID from the response's `Location` header (`/v1/realtime/calls/{call_id}`) and opens `client.realtime.connect(call_id=...)` in a background task. Through it the server receives transcript lines and tool calls, and sends tool outputs and system messages. Each call is registered as caller or briefing, tied to its incident (and, for a briefing, its agency).
Alternative: the browser forwards tool calls to the server over HTTP and passes outputs back over its data channel. Rejected because incident state and every relay would then depend on browser tabs. Task 1.2 confirmed that the sideband works, so this fallback is not needed. The sideband closing is how the server marks a caller disconnected.

**2. Data model: one incident, many reports, one assignment per agency.**
`src/codex_hack/incidents.py`:
- **Incident:** id, type, location, summary, injuries, `reports` and `assignments`. No callback numbers: callers use a web page, so there is no number to call back.
- **Report:** caller call ID, time, transcript as `{role, text, item_id}` lines, connected flag.
- **Assignment:** one per agency (police, rescue). Holds status (ringing, in_briefing, accepted, declined, handed_over, unanswered, no_unit), responder name, arrival minutes and when they accepted, decline reason, the agency it was handed to, `requested_by` (responder name and reason, for escalations), briefing call ID and briefing transcript.

This matches the specs: linked reports add a report, and escalation adds an assignment.

**3. Linking repeat reports: open incidents go into the intake instructions.**
When `POST /api/call` builds the intake session, it adds a short list of open incidents (id, type, location, summary, report count) to the instructions. The rule added: if the caller's description matches one by place and kind, pass `same_incident_id` without asking the caller (decided 28 Nov 2026: no confirmation questions, for speed).
The agent sees this list only at call start. That is enough because callers come one at a time.
Alternative: the server matches by location string after the report. Rejected because the agent judges place and kind better than a string match.

**4. Tools, all handled on the server.**
- **Intake:** `report_incident(incident_type, location, summary, injuries, same_incident_id?)`.
  - `incident_type` is one of flood, fire, medical, crime, traffic, other. There is no `agency` argument: every new incident goes to police, and only a responder brings in the rescue center (decided 28 Nov 2026, so the officer decides and not the caller's wording).
  - With `same_incident_id`, the report is linked: details are merged (the new summary and injuries replace the old ones, the location is kept) and nothing new is dispatched.
  - A repeated call on the same caller call updates that call's report instead of adding another. If that caller created the incident, a new location replaces the old one (a correction after the read-back) and is relayed to any briefing in progress. A linked caller cannot change the location.
- **Briefing:**
  - `record_response(decision, eta_minutes?, reason?)`, where `decision` is accept or decline. Any other value is refused and nothing is recorded, so an unclear answer never reaches callers as a decline. Arrival minutes are read from `5`, `5.0` or "5 minutes".
  - `request_agency(agency, reason, hand_over)`. It dispatches that agency with `requested_by` set, unless that agency already has an assignment. With `hand_over`, the requesting assignment becomes `handed_over` with `handed_to` set, so it never rings again and no decline reaches callers. A responder who requests an agency and hangs up without deciding is handed over the same way, but only while that agency is ringing, in briefing or accepted: otherwise the responder is rung again, so the incident is never left with nobody. Handing over to one's own agency is refused. The output tells the agent which case happened, so it can answer as the spec says.
  - A linked report's output names each accepted agency, its responder and the minutes left (arrival minutes minus minutes since `accepted_at`), so the second caller hears that a unit is on the way without anyone being rung.
- **Handling:** on `response.function_call_arguments.done`, the server validates the arguments with pydantic, applies them, sends `conversation.item.create` with a `function_call_output`, then `response.create`. The `report_incident` output tells the agent whether the incident is new, linked or no_unit, and the agency, so it says the right thing to the caller. Every output asks for one short sentence and no read-back of what the caller said.

**5. System messages for updates into live conversations.**
Two cases:
- A decision, a timeout, or an escalation's outcome goes to every connected caller of the incident.
- A newly linked report goes to every in-briefing call of the incident.

In both, the server sends `conversation.item.create` with a `system` message ("Dispatch update: rescue center accepted, Niran, about 5 minutes. Tell the caller now.") and then `response.create`. If a response is in progress, `response.create` would be rejected, so each sideband keeps a small queue that it drains on `response.done`.

**6. Full-state events over Server-Sent Events.**
`src/codex_hack/events.py` is an async broadcaster with `GET /api/events`.
- Every change publishes the whole incident (`{"type": "incident", ...}`), and every duty change publishes the whole roster (`{"type": "duty", ...}`). Pages replace what they show instead of applying deltas.
- `?role=dashboard` receives everything.
- `?role=officer&agency=rescue&name=Niran` receives `ring` and `ring_stop` events for its agency, plus a fresh `ring` whenever a ringing incident changes. The stream counts as on duty while it is open.
- New subscribers get a snapshot first. A keepalive comment goes out every 15 seconds.

Alternative: WebSocket. Rejected because pages never send on it: answers go through HTTP. EventSource also reconnects by itself and passes through cloudflared.

Event contract. Each SSE message is one unnamed `data:` line of JSON with a `type` field.

- **Incident JSON.** `{id: "INC-1", type, location, summary, injuries, created_at, updated_at, reports, assignments}`.
  - A report is `{call_id, reported_at, connected, transcript}`.
  - An assignment is `{agency, status, responder, eta_minutes, accepted_at, reason, handed_to, requested_by, dispatched_at, transcript}`. `requested_by` is null or `{name, agency, reason}`.
  - A transcript line is `{role: "caller" | "agent" | "responder", text, item_id}`.
  - Timestamps are ISO 8601 UTC. `status` is one of ringing, in_briefing, accepted, declined, handed_over, unanswered, no_unit.
- **Dashboard stream.**
  1. `{type: "snapshot", incidents: [...], responders: [...]}`.
  2. Then `{type: "incident", incident}` and `{type: "duty", responders: [{name, agency}]}`.
- **Officer stream.**
  1. `{type: "hello", name, agency}`.
  2. A `{type: "ring", incident}` for every assignment of that agency that is already ringing.
  3. Then further `ring` events, and `{type: "ring_stop", incident_id, reason: "taken" | "unanswered", taken_by}`.
- **Answer.** `POST /api/officer/call?incident=INC-1&agency=rescue&name=Niran` with the SDP offer as body. It returns the SDP answer (200), 404 for an unknown incident or agency, 409 when the assignment is not ringing, or 502 on upstream errors.

**7. Ringing and claiming per assignment.**
`src/codex_hack/dispatch.py`:
1. **Dispatch.** Dispatching an agency creates its assignment. With no responder of that agency on duty, the status is no_unit. Otherwise it is ringing, `ring` goes to that agency's responders, and a timer starts. The timeout is 90 seconds, so the second caller can report while police is still ringing; `RING_TIMEOUT_S` overrides it. When the timer fires, the status is unanswered, `ring_stop` goes out, and callers are updated.
2. **Claim.** When a responder presses Answer, the page posts its WebRTC offer to `POST /api/officer/call?incident={id}&agency={agency}&name={name}`. The server first claims the assignment: status must be ringing, otherwise 409. On a successful claim it records the name, sets in_briefing, cancels the timer and sends `ring_stop` with `taken_by`.
3. **Create the call.** Then it creates the call with the briefing session, attaches the sideband and returns the SDP answer. Claiming first means two answers can never both win. If call creation fails, the assignment goes back to ringing and the rings are resent.

**8. Briefing session: `src/codex_hack/briefing.py`.**
`briefing_session_config(incident, agency)` starts from `agent.session_config()` for the voice and transcription settings. It replaces the instructions with a briefing prompt containing:
- the incident fields;
- every report transcript as plain text;
- the other agencies' statuses;
- `requested_by` for an escalation;
- the rules: speak first, answer only from these facts, otherwise say "I don't have that information", ask accept or decline with an arrival time, call `request_agency` when asked for another agency.

The tools are `record_response` and `request_agency`. As on the intake page, the officer page sends the opening `response.create` when its data channel opens.

**9. Shared front-end call code: `web/voice.js`.**
An ES module with `startCall({endpoint, greeting, onLine, onState})` that returns `hangup()`. It takes the getUserMedia, peer connection, data channel and transcript-row logic out of `web/call.html`, which then imports it. The server mounts `web/` at `/web` and serves `/officer` and `/dashboard`.
- **Officer page.** "Go on duty" unlocks the AudioContext for the ring tone, asks for the microphone up front, and takes a Screen Wake Lock. The ring is a Web Audio tone pattern plus `navigator.vibrate` where supported. A ringing card shows type, location, summary, report count and, for escalations, "requested by". The page is drawn like a phone's own call screens (matte, system type, no effects) and has an emblem, colour and ringtone per agency, with the demo responder's name preset; `/police` and `/rescue` serve the same page with the agency locked.
- **Dashboard.** Large type. Three agency columns for responders on duty. Incident cards show one status line per agency, a reports counter, and collapsible transcripts per caller and per briefing.

**10. Phones reach the laptop through a cloudflared quick tunnel.**
Microphones need HTTPS on phones. The laptop runs `cloudflared tunnel --url http://localhost:8000`, and responders open `https://<random>.trycloudflare.com/officer`. The server keeps binding 127.0.0.1, because cloudflared connects locally.

**11. Tests.**
pytest with a fake realtime client: `calls.create` returns an SDP answer and a `Location` header, and a fake sideband records what it is sent and plays scripted server events. Covered:
- new incident, linked report, no_unit;
- agency routing from tool arguments;
- the claim race (second answer gets 409);
- ring timeout, with the timeout injected short;
- `record_response` and `request_agency`, including when the agency is already dispatched;
- system-message queueing while a response is active, and skipping disconnected callers;
- the broadcaster's snapshot and per-agency filtering, tested on the generator rather than over HTTP streaming.

Pages are checked by hand.

## Risks / Trade-offs

- [The SDK hides the `Location` header] → Call `/v1/realtime/calls` with httpx directly (multipart `sdp` and `session`). Decided in task 1.2.
- [A sideband cannot attach to WebRTC calls] → The browser-forwarding fallback from decision 1, about one extra task. Decided in task 1.2 before anything else is built.
- [The agent links a report that is not the same incident, or misses a match] → It links only on the same place and kind and otherwise reports a new incident; the caller hears that it was already reported. Rehearse both cases in task 6.2.
- [The agent calls `request_agency` when the responder was only thinking aloud] → Speed wins: the agent requests it straight away, without asking the responder to confirm, and says which agency it alerted, so the responder can correct it at once. A duplicate request is harmless because of the already-dispatched rule, and the dashboard shows who asked and their words.
- [Safari suspends the officer tab when the screen locks] → Wake lock, keep the page in the foreground, and EventSource reconnects.
- [Caller laptop and responder phones hear each other on stage] → Earphones on the responder phones.
- [The tunnel URL is public and anyone with it could start billed calls] → The URL is random. Run the tunnel only for rehearsal and the demo.
- [Venue Wi-Fi blocks WebRTC] → Phone hotspot, as for intake.

## Open Questions

- Ring tone pattern and volume. Tune them in rehearsal on the actual phones.
