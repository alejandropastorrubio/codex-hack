<h1 align="center">codex-hack</h1>

<h3 align="center">One-line pitch goes here.</h3>

<p align="center">TSIN × OpenAI Codex Hackathon · London, 28 Nov 2026 · Track: Smart Cities and Global Connectivity · <a href="docs/hackathon.md">Context</a></p>

<p align="center">
  <a href="demo/">▶ Demo</a> ·
  <a href="#quick-start">Run it</a> ·
  <a href="docs/architecture.md">Architecture</a>
</p>

---

## Why

TBD.

## How it works

TBD.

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
