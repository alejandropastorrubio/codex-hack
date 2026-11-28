"""YouTube captions (SRT) from the narration timeline: each narrator line split into short cues on word timings."""
import json
from pathlib import Path
H = Path(__file__).parent
ev = json.loads((H / "out/audio_events.json").read_text())
tim = json.loads((H / "tts/timings.json").read_text())
cap = {s["id"]: s["caption"] for s in json.loads((H / "narration.json").read_text())["segments"]}
CLIPS = {"C-1066": "[Caller] The road at Asok junction is flooded, the water is knee-high, and cars are stalling everywhere.",
         "C-1068": "[Caller] An elderly woman is stuck in her car, she can't get out!"}
def ts(t):
    ms = int(round(t * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
cues = []
for p in ev["plan"]:
    if p["kind"] == "clip":
        cues.append((p["t"], p["t"] + p["to"] - p["from"], CLIPS[p["id"]])); continue
    words = cap[p["id"]].split()
    times = tim[p["id"]]["words"]
    # Caption words map 1:1 onto TTS words except "1669" (spoken as one-six-six-nine): fall back to proportional timing.
    def at(i):
        if len(times) == len(words): return times[i][1]
        return tim[p["id"]]["duration"] * i / len(words)
    start = 0
    while start < len(words):
        end = start; chars = 0
        while end < len(words) and chars + len(words[end]) < 84:
            chars += len(words[end]) + 1; end += 1
            if words[end - 1][-1] in ".,:;" and chars > 42: break
        t0 = p["t"] + at(start); t1 = p["t"] + (at(end) if end < len(words) else p["dur"])
        cues.append((t0, t1, " ".join(words[start:end]))); start = end
out = "\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues, 1))
(H / "out/naga-demo.en.srt").write_text(out)
print(out[:600])
