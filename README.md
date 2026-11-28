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

```bash
uv sync
cp .env.example .env   # add your keys
uv run python -m codex_hack
```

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
