# Design

## Context

Static page in `web/command/` (`index.html`, `command.css`, `command.js`, `scenario.json`, `clips/`). No build step. MapLibre GL 5.6.0 from unpkg with the CARTO dark-matter basemap (OpenStreetMap data), tinted at runtime to the page palette. Fonts: Sarabun (Thai government standard face, Latin and Thai) and Chivo Mono for times, grid references and measurements.

## Decisions

1. **Grid references as the concentration encoding.** A fixed 14 × 12 grid over Bangkok (100.44–100.80 E, 13.64–13.94 N, about 2.8 km squares). The same reference appears on the map margins, in queue rows, in the ranking and in the top bar. Alternative: a heatmap. Rejected because a heat blob has no name an officer can say on the radio.
2. **Replay first, live when available.** `scenario.json` holds 32 fictional calls (25 in the last hour, 7 arriving 7–140 s after load) and agency updates that follow demo stages 1–4. When the page is served by the FloodLink server, `EventSource('/api/events?role=dashboard')` adds live incidents; each report becomes a call, located with a small gazetteer of Bangkok landmarks. Unmatched locations stay off the map. `?feed=replay` disables the live stream. Update (28 Nov 2026): the simulated data no longer plays; it opens as a still snapshot taken just after the scenario's last event, with every call, agency step, station beacon and the rescue route already drawn, and the camera left to the user.
3. **Clips.** Demo clips are synthetic speech from macOS `say`, built by `scripts/build_command_scenario.py`, with line timings for transcript sync and precomputed waveform peaks. Live clips need the caller page to record the caller's own microphone (MediaRecorder, first 20 s) and upload it; the report then carries `clip_url`. Until then live calls show "No clip recorded".
4. **Honesty rules in the UI.** A Replay/Live feed label in the top bar and no "Simulation" label (team decision, 28 Nov 2026), "AI extract · check the clip" on facts, "Unknown" shown as unknown, landmark precision stated, arrival times labelled as the responder's estimate, no "rescued" status, unanswered lines say they are not re-dispatched.

5. **Live labels are deterministic.** The page labels a call from the caller's own transcript lines with a small set of rules (trapped, inside, outside, water level, rising, cannot walk, elderly, child, injury and its negation, hazards, confirmation of the same incident). The rules are explainable and never invent facts; the agent's summary, when the server sends one, is shown with them. Alternative: a second model call per line. Rejected for latency and cost during the demo.
6. **Situation panel is derived, not written.** Headline, key points, unknowns and the public message are composed from the labels of the incident's calls; response steps come from recorded agency statuses and their times. The public message is a draft until the officer approves it, and nothing is broadcast.
7. **Layout.** Full-screen MapLibre map; panels float over it (calls 18.5rem, situation 21.5rem, strip between them). Map padding keeps the focus pins in the visible area. Under 900px the panels stack below the map.

## Risks

- Basemap tiles and fonts need internet → the queue and evidence still work; the map shows a status line.
- Names and clips are personal data → only fictional names and synthetic voices in the repo; live clips only from consenting teammates.

## Public copy on GitHub Pages

The workflow `.github/workflows/pages.yml` publishes only `web/command/` and `web/img/brand/` to https://alejandropastorrubio.github.io/codex-hack/, with a root page that redirects to `command/`. There is no server there, so on a `github.io` host the page opens the simulated data by default, and the Live button shows the offline screen that points to the local server. The call, officer and dispatch pages are not published: they need the server and its API key. The site is public even though the repository is private.
