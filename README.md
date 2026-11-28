<h1 align="center">Thailand Flood Atlas</h1>

<h3 align="center">Explore satellite flood observations across Hat Yai and nearby districts.</h3>

<p align="center">TSIN × OpenAI Codex Hackathon · London, 28 Nov 2026 · Track: Smart Cities and Global Connectivity · <a href="docs/hackathon.md">Context</a></p>

<p align="center">
  <a href="demo/flood-replay.md">Demo walkthrough</a> ·
  <a href="#quick-start">Run it</a> ·
  <a href="docs/architecture.md">Architecture</a>
</p>

---

## Why

Thai municipal response staff need a quick way to see where flooding was detected and when the observation was made. The beta demonstrates this with the November 2025 Hat Yai flood.

## How it works

Switch between the 2025 and 2024 observations. Select a district on the map or in the ranking to see the likely flooded area within the analysis extent. The map shows the source, observation date, and limits of the satellite detection. One local Python process serves the dashboard and both replays.

## Potential impact and scale

Keeping each observation beside its date and source gives municipal staff a common map to review alongside field reports. Additional snapshots can use the same area calculation and observation selector after verification. A later emergency-event layer can use the same district and time filters. See the [integration contract](docs/emergency-events.md).

## Built on Codex

How we used Codex during the build: [docs/codex-usage.md](docs/codex-usage.md).

## Quick start

Install uv and curl. From the repo root, prepare both observations once and start the dashboard.

```bash
uv sync
uv run python scripts/import_hat_yai.py
uv run python scripts/import_hat_yai.py --date 2024-12-04
uv run python scripts/prepare_flood_dashboard.py
uv run python -m codex_hack
```

Open [the local dashboard](http://127.0.0.1:8000). Select **World view** to zoom out and **Reset map** to return to Hat Yai. The worldwide OpenStreetMap tiles add detail when online. To avoid network requests, turn off **Online basemap** or use the [offline dashboard](http://127.0.0.1:8000/?basemap=offline). Use `--port 8001` if port 8000 is occupied.

The imports record the checksums, dates, licenses, and analysis extent. If you have a pinned archive, add `--source /path/to/archive.zip` to the corresponding import command. The EOS-RS DOI records list CC BY-NC 4.0, and the prepared flood data stays in the ignored `_local/` directory. Road, waterway, and district context are included as small, separately licensed [map fixtures](fixtures/map-context/README.md). [2025 EOS-RS observation](https://sentinel-asia.org/EO/2025/article20251119TH.html) · [2024 EOS-RS observation](https://sentinel-asia.org/EO/2024/article20241126TH.html)

The dashboard runs in historical replay mode. The seven-day GISTDA feed requires an authorized key and still needs a live response check. See the [integration findings](docs/architecture.md#gistda-recent-observations).

## Contributor handoff

This branch contains the standalone Atlas prototype. Start with the [Atlas design and data flow](docs/architecture.md), the [completed implementation checklist](openspec/changes/add-flood-situation-dashboard/tasks.md), and the [demo walkthrough](demo/flood-replay.md). The browser and map live in `web/`. Replay imports, preparation, and the browser check live in `scripts/`. The local HTTP server and area calculation live in `src/codex_hack/`.

For work on the next integration, read the [FloodLink team context](docs/floodlink-context.md) and the [emergency-event contract](docs/emergency-events.md). FloodLink's dispatch demo is a simulation in Bangkok. The Atlas replays are historical satellite observations in Songkhla, with a separate date and geographic extent.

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

With Chrome installed and the dashboard running, check both observations at desktop and phone widths while the browser blocks external requests.

```bash
uv run --no-project --python 3.12 --with playwright==1.65.2 python scripts/smoke_flood_map.py
```
