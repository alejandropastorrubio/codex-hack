# Architecture

What runs today: browser voice calls to an OpenAI Realtime agent, one incident per emergency, and responders rung on a web page. This is the browser architecture chosen in [floodlink-context.md](floodlink-context.md) (sections 0 and 4), so the demo needs no phone numbers. It is a simulation: nobody dials a phone network. Real phone numbers are later work. [twilio-setup.md](twilio-setup.md) and `scripts/sip_smoke.py` keep the SIP groundwork.

Stack: Python 3.12, FastAPI, uvicorn, `openai[realtime]`. Everything lives in memory in one process, so restarting the server clears every incident.

## End-to-end flow

```mermaid
sequenceDiagram
    participant C as Caller page (/)
    participant S as Our server
    participant O as OpenAI Realtime
    participant P as Police page (/police)
    participant F as Rescue center page (/rescue)
    participant D as Dashboard (/dashboard)

    C->>S: POST /api/call (SDP offer)
    S->>O: calls.create(sdp, intake session + open incidents)
    O-->>S: SDP answer + call ID
    S-->>C: SDP answer
    S->>O: sideband connect(call_id)
    C<<->>O: audio (WebRTC)
    O-->>S: transcripts, report_incident(...)
    S->>S: create INC-1 or link the report
    S-->>D: incident (SSE)
    S-->>P: ring (SSE)
    P->>S: POST /api/officer/call?incident=INC-1&agency=police
    S->>O: calls.create(briefing session with the incident facts)
    P<<->>O: audio (WebRTC)
    O-->>S: request_agency(rescue) on the officer's request
    S-->>F: ring, "requested by Somchai of Police (191)"
    F->>S: POST /api/officer/call?incident=INC-1&agency=rescue
    O-->>S: record_response(accept, 5 min)
    S->>O: system message on every connected caller call: "Rescue center accepted, about 5 minutes"
    S-->>D: incident (SSE) at every step
```

1. **Intake.** The caller page sends its WebRTC offer to `POST /api/call`. The server creates the call with the intake session. The session lists up to five open incidents so the agent can link a matching call without asking. The server then attaches a sideband to the call ID. The API key never leaves the server.
2. **Report.** When what, where and injuries are known, the agent calls `report_incident`. A new incident is created and police is dispatched: every new incident goes to police first. If the caller confirmed a listed incident, the report is linked instead (`same_incident_id`) and anyone in a briefing is told about the new report.
3. **Ring.** An agency is rung only if one of its responders has `/officer` open. Otherwise the assignment is `no_unit` and the agent tells the caller a dispatcher will follow up. The first responder to answer wins, and the others see "taken". After `RING_TIMEOUT_S` (default 90) the assignment becomes `unanswered` and connected callers are told.
4. **Briefing.** Answering creates a second Realtime call. Its instructions hold only the incident's facts and every caller's transcript. The agent speaks first and answers only from those facts. Anything else gets "I don't have that information."
5. **Decision and escalation.** `record_response` stores accept with an arrival time, or decline with a reason. `request_agency` rings another agency and records who asked and why. A second request for an agency already assigned rings nobody.
6. **Relay.** Accept, decline and timeout reach every caller who is still connected, as a system message their agent says straight away. A caller who hung up is skipped.

The server never invents a unit, an arrival time or a status. They come only from a responder's spoken answer, through a tool call.

## One incident, step by step

The same flow with the words people say, from the first call to the second caller:

```mermaid
sequenceDiagram
    autonumber
    actor C1 as Caller 1
    actor C2 as Caller 2
    participant AI as AI agents (OpenAI Realtime)
    participant S as Server
    actor P as Police 191
    actor R as Rescue center 199
    participant D as Dashboard

    C1->>AI: "Asok junction is flooded, an elderly woman is stuck in her car"
    AI->>S: report_incident(flood, Asok junction)
    S-->>D: INC-1 created
    S-->>P: ring (every incident goes to police first)
    P->>AI: answers: briefed by voice from the caller's words
    AI->>P: "Someone is trapped. Do you take it, or shall I pass it to the rescue center?"
    P->>AI: "Pass it to the rescue center, they need a boat"
    AI->>S: request_agency(rescue, "boat", hand_over)
    S-->>R: ring, "passed on by Somchai of Police"
    R->>AI: answers: "Accept, 5 minutes"
    AI->>S: record_response(accept, 5)
    S-->>D: Rescue center: accepted, Niran, 5 min
    S->>AI: update for the caller still on the line
    AI->>C1: "The rescue center accepted, about 5 minutes away"
    C2->>AI: "The water is rising at Asok junction"
    AI->>S: report_incident(same_incident_id = INC-1)
    S-->>D: INC-1: 2 reports, nobody rung again
    AI->>C2: "Already reported. The rescue center is on the way, about 3 minutes"
```

## Status of an assignment

```mermaid
stateDiagram-v2
    [*] --> ringing: agency dispatched, someone on duty
    [*] --> no_unit: nobody on duty
    ringing --> in_briefing: a responder answers
    ringing --> unanswered: no answer within RING_TIMEOUT_S
    in_briefing --> accepted: "accept, N minutes"
    in_briefing --> declined: "decline, reason"
    in_briefing --> handed_over: "pass it to the rescue center"
    accepted --> [*]
    declined --> [*]
    handed_over --> [*]
```

Accepted is not arrived, and arrived is not rescued: the system never shows "rescued", and nothing is re-dispatched automatically.

## Module map

| Module | Role |
|---|---|
| `src/codex_hack/__main__.py` | Loads `.env` and starts uvicorn on `127.0.0.1:$PORT` (default 8000). |
| `src/codex_hack/server.py` | FastAPI app: routes, tool handlers (`report_incident`, `record_response`, `request_agency`), relays to callers and briefings, and sideband lifecycle. |
| `src/codex_hack/agent.py` | Intake session config: instructions, greeting, linking rule, `report_incident` schema and transcription settings. |
| `src/codex_hack/briefing.py` | Responder session config: the facts block, rules, and the `record_response` and `request_agency` schemas. |
| `src/codex_hack/incidents.py` | Incident, Report and Assignment model and the in-memory store. Every change publishes. |
| `src/codex_hack/dispatch.py` | Dispatcher: ring or `no_unit`, claim, release after a failed call setup, ring timeout. |
| `src/codex_hack/events.py` | Broadcaster: SSE streams for the dashboard and officers, on-duty roster, and ring and ring_stop derived from state. |
| `src/codex_hack/sideband.py` | One server-side connection per call: transcript lines, tool calls, and queued system messages (never two responses at once). |
| `web/voice.js` | Shared browser WebRTC client: microphone, SDP exchange, data channel and live transcript. |
| `web/call.html` | Caller page at `/`. |
| `web/officer.html` | Responder page at `/officer`, `/police` and `/rescue` (agency locked, own look and ringtone): go on duty, ring, answer, briefing transcript. |
| `web/dashboard.html` | Command dashboard at `/dashboard`: incidents, per-agency status, conversations, roster. |

## HTTP surface

| Route | Purpose |
|---|---|
| `GET /`, `/officer`, `/dashboard` | The three pages; `/police` and `/rescue` serve the officer page with the agency locked. `/web/*` serves their assets. |
| `GET /health` | Models in use. |
| `POST /api/call` | Caller SDP offer → answer. Response header `X-Opening-Instructions` makes the agent greet first. |
| `GET /api/events?role=dashboard` | SSE: `snapshot`, then `incident` and `duty`. |
| `GET /api/events?role=officer&agency=&name=` | SSE: `hello`, `ring`, `ring_stop`. An open stream means on duty. |
| `POST /api/officer/call?incident=&agency=&name=` | Answer a ring: SDP answer, or 404 (unknown), 409 (taken) or 502 (setup failed, rings again). |

Event payloads are specified in `openspec/changes/add-officer-dispatch/design.md`, decision 6.

## Configuration

`.env` holds `OPENAI_API_KEY` and, optionally, `REALTIME_MODEL` (default `gpt-realtime-2.1`), `TRANSCRIBE_MODEL` (default `gpt-live-transcribe`), `RING_TIMEOUT_S` (default 90) and `PORT` (default 8000). Phones need HTTPS for the microphone. Expose the laptop with a cloudflared quick tunnel, as described in [running-the-demo.md](running-the-demo.md).

## Tests

`uv run pytest`. `tests/flow.py` runs the whole app in one event loop with a fake OpenAI client and fake sidebands. HTTP goes through ASGI and tool calls are pushed as Realtime events. No test touches the network.
