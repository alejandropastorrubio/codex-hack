# Demo video tooling

How `demo/video/naga-demo.mp4` was made. The shipped app is not changed: `build_site.py` copies `web/` and patches the copy for a recorded tour (`?tour`).

1. `uv run --with edge-tts python tts.py` — narration (Ryan, `en-GB-RyanNeural`) per line in `narration.json`, with word timings.
2. `python build_site.py`, then serve `site/` on port 8765 (`python -m http.server 8765` from `site/`).
3. `python record.py video --fps 30 --dpr 1.7778 --out out/video.mp4` — Playwright records frame by frame on a virtual clock (`clock.js`); `tour.js` places every step of the Asok story on a word of the narration.
4. `python mix.py out/video.mp4 out/naga-demo.mp4` — narration, caller clips, the page's sound cues and a quiet pad, at -15 LUFS.
5. `python srt.py` — English captions.

Paths at the top of the scripts point at the folder they ran from; adjust them before running elsewhere.
