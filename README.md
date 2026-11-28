<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="web/img/brand/logo-naga-white.png">
    <img src="web/img/brand/logo-naga.png" alt="naga" width="260">
  </picture>
</p>

<p align="center"><b>naga</b> · นาค, the river guardian of Thai legend</p>

<h3 align="center">From a citizen's voice to a coordinated rescue.</h3>

<p align="center">TSIN × OpenAI Codex Hackathon · London, 28 Nov 2026 · Track: Smart Cities and Global Connectivity · <a href="docs/hackathon.md">Context</a></p>

<p align="center">
  <a href="https://alejandropastorrubio.github.io/codex-hack/">Try it online</a> ·
  <a href="demo/">▶ Demo</a> ·
  <a href="#quick-start">Run it</a> ·
  <a href="docs/architecture.md">Architecture</a>
</p>

---

> naga is a controlled simulation built for a hackathon. It is not an emergency service and it is not affiliated with the Royal Thai Police, any rescue service or any government agency. The emblems on the demo pages are illustrative. No real phone number or emergency service is ever called.

## Why

During a flood, reports reach the authorities in pieces. Several people call about the same street, each with part of the picture, and someone has to work out what happened, where, who is in danger and which agency should go. Thailand already runs flood hotlines and coordinates rescue teams, hospitals and local agencies during floods ([Thai PRD, 27 Nov 2025](https://thailand.prd.go.th/en/content/category/detail/id/43/cid/2078/iid/448197), [IFRC field report](https://go.ifrc.org/field-reports/18599)). The slow part is turning many voices into one shared picture and getting it to the people who can act.

It is a **simulation**: teammates play the callers and responders, and no real emergency number is ever called. It works in **English and Thai** (the live demo is in English).

**Who it is for**

- Residents and visitors who need to report an emergency by voice, with nothing to install.
- Call-takers and command-centre staff, who have to merge overlapping reports without counting the same people twice.
- Police and rescue responders in the field, who need the facts in seconds on the phone they already carry.

## How it works

1. A citizen opens the call page and talks to an AI call-taker, voice to voice, in English or Thai. It asks what happened, where, whether anyone is hurt and the caller's name, then records one incident.
2. The on-duty police officer's phone rings in the browser. A briefing agent tells them by voice what was reported.
3. The officer accepts, declines or passes the incident to the rescue center ("this needs a boat"). Only a responder can bring in the second agency, and the server records who asked and why.
4. The rescue center's phone rings with that reason. They accept with an arrival time, and the caller still on the line hears it.
5. A second citizen reports the same flood. The agent recognises the incident already reported and links the call without asking, instead of dispatching again, and says who is on the way and how many minutes are left.
6. A live dashboard shows every incident, each agency's status, who decided what and when, and the transcripts.

People make every dispatch decision. The AI collects, links and briefs. It never invents a unit, an arrival time or an outcome: alerted is not accepted, and accepted is not arrived.

How the pieces fit: [docs/architecture.md](docs/architecture.md). Product context, demo script and safety rules: [docs/floodlink-context.md](docs/floodlink-context.md).

**What works today.** Two-way voice calls from the browser, incident creation and linking, ringing and answering on responder phones, hand-over between agencies, acceptance with an arrival time relayed to callers, and the live dashboard, with 103 automated tests on the server logic.


Three roles, each on a web page, no app to install:

- **Callers** (`/`): talk to the AI call-taker from a browser.
- **Police 191** (`/police`) and the **rescue center 199** (`/rescue`, rescue and fire): responders on their own phones. A page rings when an incident is sent to their agency.
- **Command dashboard** (`/dashboard`): every incident, each agency's status and every conversation, live.
- **Police command page** (`/web/command/`): the calls on a map of Bangkok, with a summary of the situation. **Try it online with simulated data: [https://alejandropastorrubio.github.io/codex-hack/](https://alejandropastorrubio.github.io/codex-hack/)** (fictional calls and synthetic voices; it runs on its own, without the server). The live mode needs the local server, so it works only on the demo laptop.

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

### Assignment status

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

### Languages

Every agent runs in English (`en`, the default and the live demo), Thai (`th`), or both (`both`, which follows the speaker's language). Set `FLOODLINK_LANGUAGE`, or add `?lang=th` to a page for one call. Incidents are written in English so every responder can read them, and transcripts keep the language spoken.

More detail: [docs/architecture.md](docs/architecture.md) (modules, routes, events), [docs/floodlink-context.md](docs/floodlink-context.md) (product decisions and safety rules), and [docs/demo-script.md](docs/demo-script.md) (the stage script, English and Thai).

## Impact

- **One incident, many voices.** Every call about the same flood lands on one incident with each report attached, so responders are not sent twice and people are not counted twice.
- **The facts travel with the alert.** The responder is briefed by voice as they answer and can ask questions; the answers come only from what callers actually said.
- **Callers are not left guessing.** A caller who stays on the line hears when a unit accepts and when it expects to arrive. They are never told help is coming before someone accepts.
- **A record of every decision.** Who was alerted, who accepted, who handed over to whom and why, with times.

We have not measured response times and do not claim any. The numbers to measure in a pilot are time from first report to first ring, from ring to answer, and from hand-over to acceptance.

## Scalability

| Prototype today | Next step |
|---|---|
| State in memory, one process on a laptop | A database and several workers. The data model (incident, reports, one assignment per agency) is already separate from the voice transport |
| Calls from a web page | A phone number in front of the same agents and tools, with Twilio Media Streams. Groundwork in [docs/twilio-setup.md](docs/twilio-setup.md) |
| English on stage; Thai and bilingual modes built in | Thai evaluated with native speakers and Bangkok place names |
| Two agencies, police and rescue center | Agencies as configuration, each with capabilities and availability: ambulance, volunteer rescue, shelters |
| No map | Flood layers from [GISTDA open APIs](https://disaster.gistda.or.th/services/open-api?type=flood) and a gazetteer of verified landmarks |

Running cost follows call minutes (OpenAI Realtime audio and transcription). This build has no telephony cost.

## Built on Codex

The build log, one line per notable task, is in [docs/codex-usage.md](docs/codex-usage.md). Codex and Claude Code share the same rules ([AGENTS.md](AGENTS.md)) and the same spec-driven workflow (OpenSpec skills in `.agents/skills/`).

| Part | Model / tool |
|---|---|
| Intake and briefing voice agents | OpenAI Realtime (`gpt-realtime-2.1`), WebRTC from the browser with a server-side connection for tools |
| Live transcripts | `gpt-live-transcribe` |
| Specs, tasks and reviews | OpenSpec changes in `openspec/changes/`, worked by the coding agents |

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

A ring stops after 90 seconds if nobody answers, and that agency then stays unanswered for the incident. For the demo add `RING_TIMEOUT_S=600` to `.env`. The address changes every time the tunnel starts. The demo is a simulation: no real phone number or emergency service is ever called.

### Running the demo

- **Who opens what.** Ale and Bernardo call from the laptop at http://localhost:8000 (the switch at the top picks the caller). Roberto opens `<tunnel>/police` and Alonso `<tunnel>/rescue` on their phones. The dashboard at http://localhost:8000/dashboard goes on the projector.
- **Check the phones first.** After **Go on Duty** the dot under the name turns green within a few seconds. If the phone says no live events are arriving, rings will not reach it: Cloudflare documents that [quick tunnels do not support Server-Sent Events](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/), which carry the rings. Use another tunnel in that case.
- **Restart the server before the live run.** Incidents from a rehearsal stay open, and the agent would ask the first caller whether they are calling about them. With phones connected, press Ctrl+C twice.
- **Before the first call**, the dashboard must list both responders on duty. An agency with nobody on duty at the moment of the alert is not rung later for that incident.
- **On the phones.** Sound on (an iPhone on silent does not ring), auto-lock off, earphones in. Press End only after the agent confirms the decision; ending earlier rings the phone again.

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
