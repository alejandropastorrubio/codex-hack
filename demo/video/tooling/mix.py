"""Mix the soundtrack from out/audio_events.json and mux it with the recorded video.

Narration (Ryan), the two caller clips (phone-band EQ), the page's own sound cues rendered offline with the same Web Audio
synthesis as sound.js, a soft cursor click, and a quiet ambient pad ducked under speech. Loudness: -14 LUFS, -1.5 dBTP.

python mix.py out/video_v1.mp4 out/naga-demo.mp4
"""
import asyncio, base64, json, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
SITE = HERE / "site/web/command"
SR = 48000
ev = json.loads((HERE / "out/audio_events.json").read_text())
TOTAL = ev["total"]
N = int(TOTAL * SR)


def decode(path, start=None, end=None, filters=None):
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{start}", "-to", f"{end}"]
    cmd += ["-i", str(path)]
    if filters:
        cmd += ["-af", filters]
    cmd += ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


def fade(x, a=0.015, b=0.03):
    na, nb = int(a * SR), int(b * SR)
    x = x.copy()
    if na: x[:na] *= np.linspace(0, 1, na)
    if nb: x[-nb:] *= np.linspace(1, 0, nb)
    return x


voice = np.zeros(N, np.float32)
fx = np.zeros(N, np.float32)


def put(buf, x, t, gain=1.0):
    i = int(round(t * SR))
    j = min(N, i + len(x))
    if j > i:
        buf[i:j] += x[: j - i] * gain


# ---- narration and caller clips ----
VOICE_DB = -19.0
for p in ev["plan"]:
    if p["kind"] == "voice":
        x = decode(HERE / p["file"])
        put(voice, fade(x, 0.005, 0.04), p["t"], 10 ** ((VOICE_DB - rms_db(x)) / 20))
    else:
        # A phone line: band-limited, a touch of compression, so the caller is heard as a call, not as the narrator.
        x = decode(SITE / p["file"], p["from"], p["to"], "highpass=f=320,lowpass=f=3300,acompressor=threshold=-20dB:ratio=3:attack=5:release=80")
        put(voice, fade(x, 0.02, 0.06), p["t"], 10 ** ((VOICE_DB - 0.5 - rms_db(x)) / 20))

# ---- sound cues: the page's own Web Audio synthesis, rendered offline ----
SFX_JS = r"""
async ([name, args, sr]) => {
  const dur = name === "siren" ? (args[0] || 6) * 1.0 + 1.2 : 3.2;
  const ctx = new OfflineAudioContext(1, Math.ceil(dur * sr), sr);
  const master = ctx.createGain(); master.gain.value = 0.55; master.connect(ctx.destination);
  function tone({freq, type = "sine", start = 0, dur = 0.2, gain = 0.3, to = null, attack = 0.01}) {
    const t0 = start, osc = ctx.createOscillator(), g = ctx.createGain();
    osc.type = type; osc.frequency.setValueAtTime(freq, t0);
    if (to) osc.frequency.linearRampToValueAtTime(to, t0 + dur);
    g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(gain, t0 + attack);
    g.gain.setValueAtTime(gain, t0 + Math.max(attack, dur - 0.05)); g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    osc.connect(g).connect(master); osc.start(t0); osc.stop(t0 + dur + 0.02);
  }
  const cues = {
    ring() { for (const s of [0, 0.5, 1.4, 1.9]) { tone({freq: 440, start: s, dur: 0.38, gain: 0.16}); tone({freq: 480, start: s, dur: 0.38, gain: 0.16}); } },
    police() { tone({freq: 1800, to: 2400, start: 0, dur: 0.09, gain: 0.12, type: "square"});
      for (let i = 0; i < 4; i++) { tone({freq: 960, start: 0.2 + i * 0.32, dur: 0.15, gain: 0.2, type: "triangle"}); tone({freq: 760, start: 0.36 + i * 0.32, dur: 0.15, gain: 0.2, type: "triangle"}); } },
    alarm() { for (let i = 0; i < 16; i++) { tone({freq: 1180, start: i * 0.13, dur: 0.11, gain: 0.18, type: "square"}); tone({freq: 2360, start: i * 0.13, dur: 0.08, gain: 0.05}); } },
    siren(seconds = 6) { const cycles = Math.max(1, Math.round(seconds / 1.6));
      for (let i = 0; i < cycles; i++) { tone({freq: 620, to: 1250, start: i * 1.6, dur: 0.8, gain: 0.14, type: "sawtooth", attack: 0.05}); tone({freq: 1250, to: 620, start: i * 1.6 + 0.8, dur: 0.8, gain: 0.14, type: "sawtooth", attack: 0.02}); } },
    blip() { tone({freq: 2200, to: 1500, start: 0, dur: 0.07, gain: 0.1, type: "square"}); tone({freq: 1320, start: 0.1, dur: 0.12, gain: 0.14, type: "triangle"}); },
    chime() { [784, 988, 1319].forEach((f, i) => tone({freq: f, start: i * 0.14, dur: 0.5, gain: 0.16})); },
  };
  cues[name](...args);
  const buf = await ctx.startRendering();
  const f = buf.getChannelData(0);
  const bytes = new Uint8Array(f.buffer.slice(0));
  let s = ""; for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(s);
}
"""


async def render_cues(keys):
    from playwright.async_api import async_playwright
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page()
        await pg.goto("about:blank")
        for k in keys:
            name, args = k
            data = await pg.evaluate(SFX_JS, [name, list(args), SR])
            out[k] = np.frombuffer(base64.b64decode(data), np.float32).copy()
        await b.close()
    return out


def click_sound():
    t = np.arange(int(0.05 * SR)) / SR
    x = (np.sin(2 * np.pi * 1900 * t) * 0.5 + np.random.default_rng(1).normal(0, 0.25, t.size)) * np.exp(-t * 140)
    return (x * 0.35).astype(np.float32)


cues = [s for s in ev["sfx"] if s["name"] != "click"]
keys = sorted({(s["name"], tuple(s["args"])) for s in cues})
rendered = asyncio.run(render_cues(keys))
rings = 0
# Per-cue level (dB) under the narration. Desk rings for the two Asok calls are heard; later desk rings are softer.
LEVEL = {"ring": -9, "police": -11, "alarm": -14, "siren": -21, "blip": -12, "chime": -10}
for s in cues:
    x = rendered[(s["name"], tuple(s["args"]))]
    db = LEVEL.get(s["name"], -12)
    if s["name"] == "ring":
        rings += 1
        if rings > 2:
            db = -19 if rings == 3 else None
    if s["name"] == "siren" and (not s["args"] or s["args"][0] < 9):
        continue  # only the departure siren; the periodic reminder would clash with the narration
    if s["name"] == "siren":
        # The first siren: let it wail for about 5 s, then fade out.
        n = min(len(x), int(5.2 * SR)); x = x[:n].copy(); x[-int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR))
    if db is None:
        continue
    put(fx, x, s["t"], 10 ** (db / 20))
for s in ev["sfx"]:
    if s["name"] == "click":
        put(fx, click_sound(), s["t"], 10 ** (-12 / 20))

# ---- ambient pad: slow chords, low-passed, ducked under speech ----
def pad():
    t = np.arange(N) / SR
    chords = [[146.83, 220.0, 261.63, 349.23], [116.54, 174.61, 233.08, 293.66], [130.81, 196.0, 261.63, 329.63], [110.0, 164.81, 220.0, 277.18]]
    seg = 5.6
    out = np.zeros(N, np.float32)
    rng = np.random.default_rng(7)
    for k in range(int(TOTAL / seg) + 2):
        notes = chords[k % len(chords)]
        a, b = max(0, (k * seg - 1.5)), min(TOTAL, (k + 1) * seg + 1.5)
        i, j = int(a * SR), int(b * SR)
        if j <= i: continue
        tt = t[i:j]
        env = np.clip(np.minimum((tt - a) / 1.5, (b - tt) / 1.5), 0, 1) ** 1.5
        x = np.zeros(j - i)
        for f in notes:
            for det in (-0.12, 0.0, 0.13):
                ph = rng.uniform(0, 2 * np.pi)
                x += np.sin(2 * np.pi * f * (1 + det / 100) * tt + ph) + 0.25 * np.sin(2 * np.pi * 2 * f * (1 + det / 100) * tt + ph)
        x += 1.6 * np.sin(2 * np.pi * notes[0] / 2 * tt)
        out[i:j] += (x * env).astype(np.float32)
    out /= np.max(np.abs(out)) + 1e-9
    return out

music = pad()
# Duck: follow the speech envelope (50 ms window), -9 dB under speech, eased.
env = np.sqrt(np.convolve(voice ** 2, np.ones(2400) / 2400, mode="same"))
speech = (env > 10 ** (-45 / 20)).astype(np.float32)
speech = np.convolve(speech, np.ones(int(0.35 * SR)) / int(0.35 * SR), mode="same")
duck = 10 ** ((-9 * np.clip(speech * 1.6, 0, 1)) / 20)
MUSIC_DB = -31.0  # RMS of the pad before ducking; speech sits at -19 dB
mix = voice + fx + music * duck * (10 ** (MUSIC_DB / 20) / (np.sqrt(np.mean(music ** 2)) + 1e-9))
# Start and end: fade in from silence, fade out with the picture.
mix[: int(0.5 * SR)] *= np.linspace(0, 1, int(0.5 * SR))
mix[-int(0.9 * SR):] *= np.linspace(1, 0, int(0.9 * SR))

raw = HERE / "out/mix_raw.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_f32le", str(raw)], input=mix.astype(np.float32).tobytes(), check=True)
# Two-pass loudness to -14 LUFS for YouTube.
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
js = json.loads(m[m.rindex("{"): m.rindex("}") + 1])
final = HERE / "out/mix.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
                f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true,aresample=48000",
                "-ac", "2", "-c:a", "pcm_s16le", str(final)], check=True)
print("loudness in", js["input_i"], "LUFS; cues", len(cues), "rings", rings)

if len(sys.argv) > 2:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", sys.argv[1], "-i", str(final), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", "-shortest", sys.argv[2]], check=True)
    print("wrote", sys.argv[2])
