# AGENTS.md

Rules for every coding agent in this repo (Codex, Claude Code, others). Read this first.

## Hackathon

TSIN x OpenAI Codex Hackathon, 28 Nov 2026, track **Smart Cities and Global Connectivity** (Thailand). Read [docs/hackathon.md](docs/hackathon.md) before proposing anything: brief, judging criteria, the seven submission items, deadline (code freeze 17:30).

- Use of Codex is 20% of the score. After any notable Codex-driven task, add a line to [docs/codex-usage.md](docs/codex-usage.md).
- Users, data and examples are Thai. One working demo flow beats breadth.

## Product: naga (formerly FloodLink)

We are building **naga** (นาค, formerly FloodLink): during a flood, citizens report by voice from a web page and the AI agent turns their calls into one linked incident. The on-duty police officer's phone rings on an officer web page with a voice briefing. When the officer asks for it, the agent rings the rescue center, which accepts with an arrival time. A live dashboard shows every step. Team of 4 humans, several agents.

Read [docs/floodlink-context.md](docs/floodlink-context.md) before proposing or building anything: decisions, product thesis, demo script (stages 0–5), architecture, data model, safety rules and non-goals. Build-level design lives in the OpenSpec changes (`add-browser-voice-intake`, `add-officer-dispatch`).

- Hard rules from that doc: simulation only, consenting teammates only, never call emergency numbers or real responders, a second agency is rung only when a responder asks for it and the server records the request, never invent a unit, an arrival time or a "rescued" status.
- Stack: Python 3.12, uv, FastAPI, static pages in `web/` (see **Project** below). No phone numbers in the demo build; real phone numbers (Twilio) are later work.
- If a decision in the doc changes, update the doc in the same commit.

## Spec-driven workflow (OpenSpec)

This repo uses [OpenSpec](https://github.com/Fission-AI/OpenSpec) (CLI pinned to 2.0.0: `npm i -g @fission-ai/openspec@2.0.0`).

- `openspec/specs/<capability>/spec.md` is the source of truth for what the system does **today**. Read the relevant specs before touching code.
- `openspec/changes/<change-id>/` holds work in progress: `proposal.md` (why, what, out of scope), `design.md` (how), `tasks.md` (checklist), and `specs/` (the delta to the main specs).
- `openspec/changes/archive/` holds finished changes.
- `openspec/config.yaml` holds the project context and artifact rules. Follow them.

The loop:

1. **Propose**: `openspec-propose` skill (`$openspec-propose` in Codex, `/openspec-propose` in Claude Code). Planning only, no code.
2. **Apply**: `openspec-apply-change` works through `tasks.md`, ticking boxes as it goes.
3. **Archive**: `openspec-archive-change` merges the spec delta into `openspec/specs/` and moves the change to `archive/`.

Other skills: `openspec-explore` (think before proposing), `openspec-update-change`, `openspec-sync-specs`. Skills live in `.agents/skills/` (Claude Code reads them via symlinks in `.claude/skills/`).

## Rules

- No feature code without a change folder. Bug fixes under ~20 lines and typos are exempt.
- One agent per change. Before starting, run `openspec list` and pick a change no one else is applying.
- Do not edit another change's files or `openspec/specs/` directly; specs only change through archive.
- If the code and a spec disagree, stop and say so. Do not silently change either.
- Run `openspec validate --all` before committing spec or change files.

## Project

- Python 3.12, uv, package in `src/codex_hack/`. Run with `uv run`. Tests: `uv run pytest`.
- Front end in `web/`, scripts in `scripts/`, replay data in `fixtures/`, demo media in `demo/` (mp4 via Git LFS).
- Secrets only in `.env` (git-ignored). Add new keys to `.env.example` with an empty value.
- Commit small, one change per commit where possible, message prefixed with the change id.
