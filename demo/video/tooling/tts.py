"""Generate each narration segment with edge-tts (Ryan) and keep word timings.

Writes tts/<id>.mp3, tts/<id>.wav (48 kHz mono, leading/trailing silence trimmed) and tts/timings.json:
{id: {"duration": s, "words": [[word, start_s, end_s], ...]}} with times relative to the trimmed wav.
"""
import asyncio, json, subprocess, sys
from pathlib import Path
import edge_tts

HERE = Path(__file__).parent
OUT = HERE / "tts"
OUT.mkdir(exist_ok=True)
cfg = json.loads((HERE / "narration.json").read_text())
only = set(sys.argv[1:])


async def one(seg):
    comm = edge_tts.Communicate(seg["text"], cfg["voice"], rate=seg.get("rate", cfg["rate"]), boundary="WordBoundary")
    audio = bytearray()
    words = []
    async for chunk in comm.stream():
        if chunk["type"] == "audio":
            audio += chunk["data"]
        elif chunk["type"] == "WordBoundary":
            start = chunk["offset"] / 1e7
            words.append([chunk["text"], start, start + chunk["duration"] / 1e7])
    mp3 = OUT / f"{seg['id']}.mp3"
    mp3.write_bytes(audio)
    # Trim the TTS lead-in so word times line up with the wav: measure leading silence first.
    lead = words[0][1] - 0.03 if words else 0
    lead = max(0.0, lead)
    wav = OUT / f"{seg['id']}.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{lead:.3f}", "-i", str(mp3), "-af",
                    "areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse",
                    "-ar", "48000", "-ac", "1", str(wav)], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
                               capture_output=True, text=True, check=True).stdout)
    return seg["id"], {"duration": round(dur, 3), "words": [[w, round(a - lead, 3), round(b - lead, 3)] for w, a, b in words]}


async def main():
    segs = [s for s in cfg["segments"] if not only or s["id"] in only]
    results = await asyncio.gather(*(one(s) for s in segs))
    path = OUT / "timings.json"
    timings = json.loads(path.read_text()) if path.exists() else {}
    timings.update(dict(results))
    path.write_text(json.dumps(timings, indent=1))
    total = sum(v["duration"] for k, v in timings.items())
    for k, v in timings.items():
        print(f"{k:4} {v['duration']:6.2f}s  {len(v['words'])} words")
    print(f"total {total:.1f}s")


asyncio.run(main())
