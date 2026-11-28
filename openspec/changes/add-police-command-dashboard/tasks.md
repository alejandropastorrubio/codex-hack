# Tasks

## 1. Command page

- [x] 1.1 Build `scripts/build_command_scenario.py` and generate `web/command/scenario.json` and `web/command/clips/` (fictional callers, synthetic voices).
- [x] 1.2 Build `web/command/` (queue, survey-grid map, evidence panel with clip and synced transcript, timeline, busiest squares, window filter, keyboard J/K/Space/R).
- [x] 1.3 Live adapter for `/api/events?role=dashboard` with the landmark gazetteer.
- [x] 1.4 Check at 1440 × 900, 1920 × 1080 and 390 wide: no horizontal scroll, globe intro, Asok sequence, clip playback with line highlight.
- [x] 1.5 Redesign: full-screen map with floating panels, light theme (night toggle), desk calls classified live, situation panel distilled from the calls, compact city strip. Replay the two demo calls (inside the house, on the street). Check at 1440 × 900 and 390 wide.
- [x] 1.6 Polish pass with three agents: replay follows the team's Asok demo script (police + rescue center), classify tested on every script line (`node scripts/test_classify.mjs`), live mode tested against `scripts/fake_floodlink_events.py`, Apple-style system type and calmer map, every control tested at 1280, 1366, 1440, 1920 and 390 wide.
- [x] 1.7 Live by default: the page connects to `/api/events` and plays no simulated call; "Demo replay" (`?mode=replay`) runs the simulation and "Go live" returns. Offline state retries every 4 s. `/command` on the server redirects to the page. Tested against the real server (empty snapshot), the fake event server and a static server.
- [x] 1.8 Restart in Live demo starts a new run: `POST /api/reset` clears incidents, calls and ring timers on the server (numbering restarts at INC-1), dashboards get an empty snapshot and ringing officer pages stop ("Cleared for a new run"). The button asks for confirmation. Covered by `tests/test_server.py::test_reset_clears_incidents`.
- [x] 1.9 Reset also hangs up calls still open (OpenAI `realtime.calls.hangup`), so no agent keeps the old run in its context; the next intake session lists no open incidents. Covered by `tests/test_server.py::test_reset_hangs_up_open_calls_so_the_next_call_starts_fresh`.
- [x] 1.10 Real satellite flood extent on the map (`flood.js`, `flood-extent.json`, rebuilt by `scripts/build_flood_extent.py`): EOS-RS Flood Proxy Map of Bangkok from Copernicus Sentinel-1 radar of 27 Sep 2026 (HDX `eos-rs-thailand-flood-bangkok-sep-2026`, CC BY 4.0), aggregated to 60 m. Drawn under the grid, calls and pins in both data modes and both themes, with a legend entry and a caption that names the source and date and says "past event, not live". A place without blue is "not detected", never "dry". Checked at 1440 × 900, city and street zoom.
- [x] 1.11 The response told on the map, step by step, with sound. Police rung: the camera closes in on the nearest police station (a blue circular beacon with its name, distance and status), then frames it with the incident and a flowing alert line. Rescue requested: the same for the nearest fire station (a red beacon that shakes with its alarm). Accepted: the street route draws itself, the truck leaves with its siren and the camera follows it in; a circular ring above the truck counts down the responder's estimate (the same countdown as the situation panel) and says "Due · estimate" when it runs out, never "arrived". Synthesised sounds (`sound.js`): phone ring for each desk call, police radio tone, station alarm, siren, chime; a speaker button turns them off. Dragging the map pauses the camera for 12 s. The agent's summary on a call card always fits its two lines (smaller size, then whole clauses dropped). Checked by screenshots of each step at 1600 × 900, light and night.
- [x] 1.12 "Simulated data" is a still snapshot, not a replay: the scenario's calls and agency updates are placed in the past and loaded at once, so the page opens on Asok with the police and fire beacons, the route and the truck already there; no camera moves, no sound, no restart button, `?speed` removed. The responder's estimate still counts down in real time. Beacon status text is short and wraps to at most two lines ("Alarm · boat and pump", "On the way · ~5 min"). Checked in the browser: the camera stays still for 7 s after load, both themes.

## 2. Server hooks (after `add-officer-dispatch` is applied)

- [x] 2.1 Serve `/command` from the FastAPI app (redirect to `/web/command/index.html`).
- [ ] 2.2 Ask the intake agent for the caller's name and store it as `caller_name` on the report.
- [ ] 2.3 Caller page records the caller's microphone for the first 20 s and uploads it to `POST /api/calls/{call_id}/clip`; the report exposes `clip_url`.

## 3. Verify

- [x] 3.0 Publish the page with its simulated data on GitHub Pages (`.github/workflows/pages.yml`, on every push to main that touches `web/command` or the brand files). On `*.github.io` the page opens the simulated data by default; `?mode=live` shows the live screen. Verify https://alejandropastorrubio.github.io/codex-hack/ loads the map, the calls and a clip.

- [ ] 3.1 With the server running, make two live calls about Asok: both appear as LIVE rows in square E9 within 2 seconds, linked to one incident, and the agency lines follow the officer pages. Run `uv run pytest`.
