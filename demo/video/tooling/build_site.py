"""Copy web/ into site/web and patch the command page for the recorded tour (?tour).

The shipped app is untouched. Patches:
- command.js: TOUR flag; main() hands the scenario to tour.js instead of drawing the still snapshot; the map opens on the
  globe; camera moves from new calls can be locked by the director.
- fleet.js: the story plays (camera, sound) in the tour; the director can lock the camera.
- index.html: loads tour.css and tour.js.
"""
import shutil
from pathlib import Path

HERE = Path(__file__).parent
REPO = Path("/Users/alonso/.t3/worktrees/codex-hack/t3-a2542df8-b8176916572f455b")
SITE = HERE / "site"
if SITE.exists():
    shutil.rmtree(SITE)
shutil.copytree(REPO / "web", SITE / "web")
cmd = SITE / "web/command"


def patch(path, pairs):
    text = path.read_text()
    for old, new in pairs:
        assert text.count(old) == 1, (path.name, old[:80], text.count(old))
        text = text.replace(old, new)
    path.write_text(text)


patch(cmd / "command.js", [
    ('const STATIC_SITE = location.hostname.endsWith("github.io");',
     'const STATIC_SITE = location.hostname.endsWith("github.io");\nconst TOUR = params.has("tour");'),
    # Opening on the globe for the tour.
    ('center: MODE === "replay" ? [100.5585, 13.7315] : [100.55, 13.75], zoom: MODE === "replay" ? 14.4 : reduceMotion ? 10.4 : 1.7,',
     'center: TOUR ? [100.55, 13.75] : MODE === "replay" ? [100.5585, 13.7315] : [100.55, 13.75], zoom: TOUR ? 1.55 : MODE === "replay" ? 14.4 : reduceMotion ? 10.4 : 1.7,'),
    ('if (MODE === "replay") { if (typeof fleet !== "undefined") fleet.init().then(() => fleet.overview()); else fitCity(0); return; }',
     'if (TOUR) { fleet.init(); window.__mapReady = true; return; }\n      if (MODE === "replay") { if (typeof fleet !== "undefined") fleet.init().then(() => fleet.overview()); else fitCity(0); return; }'),
    ('function flyToFocus(incident) {\n  if (!state.mapReady) return;',
     'function flyToFocus(incident) {\n  if (!state.mapReady || window.__camLock) return;'),
    ('if (MODE === "replay") loadSnapshot(scenario);',
     'if (TOUR) { state.grid = scenario.grid; state.onDuty = structuredClone(scenario.on_duty || []); window.__scenario = scenario; }\n    else if (MODE === "replay") loadSnapshot(scenario);'),
])

patch(cmd / "command.js", [
    # Before the first alert, the response list says so instead of showing "Police alerted" as in progress.
    ('if (!police) pending.push({state: "todo", b: "Police alerted", s: ""});',
     'if (!police) pending.push({state: "todo", b: "Police not alerted yet", s: "", optional: true});'),
    # Room around the incident so it never sits under the top controls or the bottom strip.
    ('return {top: gap * 2.5, bottom: strip + gap * 2, left: width("--calls-w") + gap * 2.5, right: width("--sit-w") + gap * 2.5 + 2.6 * r};',
     'return {top: gap * 6, bottom: strip + gap * 4.5, left: width("--calls-w") + gap * 3.5, right: width("--sit-w") + gap * 3.5 + 2.6 * r};'),
])

patch(cmd / "fleet.js", [
    ('const still = MODE === "replay";', 'const still = MODE === "replay" && !TOUR;'),
    ('  function cue(shots) {\n    if (still) return;', '  function cue(shots) {\n    if (still || window.__camLock) return;'),
    ('if (still || !d?.unit || busy()', 'if (still || window.__camLock || !d?.unit || busy()'),
    # Slower station close-ups: no whip pans.
    ('const closeUp = (lngLat) => () => map.flyTo({center: lngLat, zoom: CLOSE_ZOOM, padding: mapPadding(), duration: reduceMotion ? 0 : 2600, curve: 1.5, essential: true});',
     'const closeUp = (lngLat) => () => map.flyTo({center: lngLat, zoom: CLOSE_ZOOM, padding: mapPadding(), duration: reduceMotion ? 0 : 3400, curve: 1.3, essential: true});'),
])

patch(cmd / "index.html", [
    ('<script defer src="flood.js?v=202611281815"></script>',
     '<script defer src="flood.js?v=202611281815"></script>\n  <link rel="stylesheet" href="tour.css">\n  <script defer src="tour.js"></script>'),
])

for name in ("tour.js", "tour.css"):
    src = HERE / name
    if src.exists():
        shutil.copy(src, cmd / name)
shutil.copy(HERE / "tts/timings.json", cmd / "timings.json")
print("site ready", SITE)
