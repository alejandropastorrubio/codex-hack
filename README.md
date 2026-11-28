<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="web/img/brand/logo-naga-white.png">
    <img src="web/img/brand/logo-naga.png" alt="naga" width="260">
  </picture>
</p>

<p align="center"><b>naga</b> · นาค, the river guardian of Thai legend</p>

<h3 align="center">From a citizen's voice to a coordinated rescue: flood calls become one incident, police are briefed by voice, and the rescue center is rung when police ask.</h3>

<p align="center">TSIN × OpenAI Codex Hackathon · London, 28 Nov 2026 · Track: Smart Cities and Global Connectivity · <a href="docs/hackathon.md">Context</a></p>

<p align="center">
  <a href="demo/">▶ Demo</a> ·
  <a href="#quick-start">Run it</a> ·
  <a href="docs/architecture.md">Architecture</a>
</p>

---

## Why

In a Bangkok flood, many people call about the same street at once, with overlapping and partial details. Call-takers repeat the same questions, and responders hear the same emergency several times before anyone sends a boat. naga answers every call with an AI call-taker, links the calls into one incident, and briefs each responder by voice from all the callers' words. A second agency joins only when a responder asks for it.

It is a **simulation**: teammates play the callers and responders, and no real emergency number is ever called. It works in **English and Thai** (the live demo is in English).

## How it works

Three roles, each on a web page, no app to install:

- **Callers** (`/`): talk to the AI call-taker from a browser.
- **Police 191** (`/police`) and the **rescue center 199** (`/rescue`, rescue and fire): responders on their own phones. A page rings when an incident is sent to their agency.
- **Command dashboard** (`/dashboard`): every incident, each agency's status and every conversation, live.

### Architecture

```mermaid
flowchart LR
    subgraph Browsers
        C["Caller page /"]
        P["Police phone /police"]
        R["Rescue center phone /rescue"]
        D["Dashboard /dashboard"]
    end
    subgraph Laptop["Laptop: one FastAPI process, state in memory"]
        S["Server: tools, incidents, dispatch"]
    end
    O["OpenAI Realtime: intake and briefing agents"]

    C <-->|"voice (WebRTC)"| O
    P <-->|"voice (WebRTC)"| O
    R <-->|"voice (WebRTC)"| O
    S -->|"creates each call, sideband gets transcripts and tool calls"| O
    S -->|"SSE: rings"| P
    S -->|"SSE: rings"| R
    S -->|"SSE: incidents, roster"| D
    T["cloudflared HTTPS tunnel"] --- P
    T --- R
```

- **Voice goes straight between each browser and OpenAI.** The server creates every call, so the API key never reaches a browser.
- **The server attaches a sideband to each call.** It receives the transcripts and the agent's tool calls (`report_incident`, `record_response`, `request_agency`), applies them to the incident, and pushes every change to the pages over Server-Sent Events.
- **AI for conversation, plain code for decisions.** The routing rule, linking, who may answer a ring, timeouts and every status change are deterministic server code. The model can only propose an action through a tool.

### Workflow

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

    C1->>AI: "Asok junction is flooded, knee-high, nobody hurt"
    AI->>S: report_incident(flood, Asok junction, police)
    S-->>D: INC-1 created
    S-->>P: ring
    C2->>AI: "Water rising at Asok, an elderly woman is stuck in her car"
    AI->>C2: "Are you calling about the flood at Asok junction already reported?"
    C2->>AI: "Yes"
    AI->>S: report_incident(same_incident_id = INC-1)
    S-->>D: INC-1: 2 reports, trapped woman added (no second dispatch)
    P->>AI: answers: briefed from both callers' words
    P->>AI: "Send the rescue center with a boat"
    AI->>S: request_agency(rescue, "boat"), after confirming with police
    S-->>R: ring, "requested by Somchai of Police"
    R->>AI: answers: "Accept, 5 minutes"
    AI->>S: record_response(accept, 5)
    S-->>D: Rescue center: accepted, Niran, 5 min
    S->>AI: update for callers still on the line
    AI->>C2: "The rescue center accepted, about 5 minutes away"
```

1. **Intake.** The agent asks what happened, where, whether anyone is hurt or in danger, and the caller's name and callback number, one question at a time. It reads the location back.
2. **Incident.** As soon as it knows what, where and who is in danger, it calls `report_incident`. The server creates the incident and sends it to one agency: the **rescue center** if anyone is trapped, hurt or needs evacuation (or there is a fire), otherwise **police**.
3. **Linking.** Each new call sees the open incidents. If the caller confirms it is the same one, the call is added as a further report. Nothing is dispatched again, two witnesses of the same woman are one woman, and every caller's own report is kept for the briefing.
4. **Ring and briefing.** Every on-duty responder of that agency is rung; the first to answer takes it. A briefing agent speaks first, answers only from the incident and the callers' transcripts, and says "I don't have that information" otherwise.
5. **Escalation.** A responder can ask for the other agency. The agent asks "To confirm: you want …?" and acts only on a yes; the server records who asked and why before ringing it.
6. **Closing the loop.** Accept (with the minutes the responder said) or decline (with the reason) shows on the dashboard and is told to every caller still on the line.

### Assignment status

```mermaid
stateDiagram-v2
    [*] --> ringing: agency dispatched, someone on duty
    [*] --> no_unit: nobody on duty
    ringing --> in_briefing: a responder answers
    ringing --> unanswered: no answer within RING_TIMEOUT_S
    in_briefing --> accepted: "accept, N minutes"
    in_briefing --> declined: "decline, reason"
    accepted --> [*]
    declined --> [*]
```

Accepted is not arrived, and arrived is not rescued: the system never shows "rescued", and nothing is re-dispatched automatically.

### Languages

Every agent runs in English (`en`, the default and the live demo), Thai (`th`), or both (`both`, which follows the speaker's language). Set `FLOODLINK_LANGUAGE`, or add `?lang=th` to a page for one call. Incidents are written in English so every responder can read them, and transcripts keep the language spoken.

More detail: [docs/architecture.md](docs/architecture.md) (modules, routes, events), [docs/floodlink-context.md](docs/floodlink-context.md) (product decisions and safety rules), and [docs/demo-script.md](docs/demo-script.md) (the stage script, English and Thai).

## Built on Codex

How we used Codex during the build: [docs/codex-usage.md](docs/codex-usage.md).

| Step | Model / tool |
|---|---|
| TBD | TBD |

## Quick start

Needs Python 3.12 and [uv](https://docs.astral.sh/uv/) (`brew install uv` on a Mac), and an OpenAI API key with Realtime access in `.env`. Never commit `.env`.

```bash
uv sync
cp .env.example .env   # add your keys
uv run python -m codex_hack
```

Then open http://localhost:8000 and press **Call** to talk to the emergency line agent. Browsers only allow the microphone on `localhost` or HTTPS. `GET /health` shows which models are in use.

The command dashboard is at http://localhost:8000/dashboard. It shows every incident, each agency's status and the conversations live. Reloading it at any point shows the current state.

## Responders' phones

Police and the rescue center answer on their own phones, in the browser. Phones need HTTPS for the microphone, so expose the laptop with a Cloudflare quick tunnel (no account needed):

```bash
brew install cloudflared
```

```bash
cloudflared tunnel --url http://localhost:8000
```

It prints an address like `https://<random-words>.trycloudflare.com`. On each responder's phone, open that address followed by `/police` or `/rescue` (or `/officer` to pick the agency) and tap **Go on Duty**. The name is preset for the demo (Roberto on `/police`, Alonso on `/rescue`) and can be changed. Each agency has its own emblem, colour and ringtone. On the caller page, the switch at the top picks who is calling (Ale or Bernardo). Keep the page open and the screen on. A ring only reaches agencies with someone on duty. Use earphones on the phones so the agent does not hear itself.

A ring stops after 90 seconds if nobody answers. For the demo, where police waits for the second caller before answering, add `RING_TIMEOUT_S=180` to `.env`. The address changes every time the tunnel starts. The demo is a simulation: no real phone number or emergency service is ever called.

## How we build (spec-driven)

We use [OpenSpec](https://github.com/Fission-AI/OpenSpec). Every feature starts as a change in `openspec/changes/` (proposal, design, tasks, spec delta) and, once shipped, is archived into `openspec/specs/`, which describes the system as it is. Rules for agents are in [AGENTS.md](AGENTS.md).

```bash
npm i -g @fission-ai/openspec@2.0.0
openspec list          # changes in progress
openspec view          # dashboard of specs and changes
```

## Repository layout

| Path | What |
|---|---|
| `src/codex_hack/` | Python package |
| `web/` | Front end |
| `scripts/` | One-off and smoke scripts |
| `fixtures/` | Recorded inputs for replay and tests |
| `demo/` | Demo video and assets (mp4 via Git LFS) |
| `docs/` | Architecture and team notes |
| `openspec/` | Specs (current behaviour) and changes (work in progress) |
| `.agents/skills/` | OpenSpec workflows for Codex and other agents (symlinked into `.claude/skills/`) |
| `AGENTS.md` | Rules every agent follows |

## Tests

```bash
uv run pytest
```
