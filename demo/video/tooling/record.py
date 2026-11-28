"""Record the tour frame by frame on virtual time.

python record.py video  --fps 30 --dpr 1.7778 --out out/video.mp4      full video (H.264, no audio) + out/audio_events.json
python record.py stills --times 1,5,10 [--every 1.5] --dpr 1 --dir out/stills   review stills
"""
import argparse, asyncio, base64, json, subprocess, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

HERE = Path(__file__).parent
URL = "http://localhost:8765/web/command/?mode=replay&tour=1&theme=night"

ap = argparse.ArgumentParser()
ap.add_argument("mode", choices=["video", "stills"])
ap.add_argument("--fps", type=float, default=30)
ap.add_argument("--dpr", type=float, default=1)
ap.add_argument("--out", default="out/video.mp4")
ap.add_argument("--times", default="")
ap.add_argument("--every", type=float, default=0)
ap.add_argument("--dir", default="out/stills")
ap.add_argument("--start", type=float, default=0)
ap.add_argument("--until", type=float, default=0)
ap.add_argument("--quality", type=int, default=94)
args = ap.parse_args()


async def settle(page, limit=3.0):
    t0 = time.time()
    while time.time() - t0 < limit:
        if await page.evaluate("window.__clock.flush(), window.__clock.settled()"):
            break
        await asyncio.sleep(0.02)
    await page.evaluate("window.__clock.flush()")


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist", "--hide-scrollbars", "--force-color-profile=srgb"])
        ctx = await browser.new_context(viewport={"width": 1440, "height": 810}, device_scale_factor=args.dpr)
        await ctx.add_init_script(path=str(HERE / "clock.js"))
        page = await ctx.new_page()
        page.on("console", lambda m: print("console", m.type, m.text, file=sys.stderr) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: print("pageerror", e, file=sys.stderr))
        await page.goto(URL)
        for _ in range(3000):
            if await page.evaluate("window.__clock.advance(16), !!window.__tourReady"):
                break
            await asyncio.sleep(0.02)
        else:
            raise SystemExit("tour never became ready")
        await settle(page, 15)
        total = await page.evaluate("window.__tourTotal")
        await page.evaluate("window.__tourStart()")
        cdp = await ctx.new_cdp_session(page)

        async def shot(fmt="jpeg"):
            r = await cdp.send("Page.captureScreenshot", {"format": fmt, "quality": args.quality, "optimizeForSpeed": True} if fmt == "jpeg" else {"format": fmt})
            return base64.b64decode(r["data"])

        if args.mode == "stills":
            out = Path(args.dir); out.mkdir(parents=True, exist_ok=True)
            times = sorted({float(x) for x in args.times.split(",") if x} | ({round(i * args.every, 2) for i in range(int(total / args.every) + 1)} if args.every else set()))
            t = 0.0
            step = 0.1
            for target in times:
                while t + step <= target:
                    await page.evaluate(f"window.__clock.advance({step * 1000})"); t += step
                if target - t > 1e-6:
                    await page.evaluate(f"window.__clock.advance({(target - t) * 1000})"); t = target
                await settle(page)
                (out / f"t{target:06.2f}.png").write_bytes(await shot("png"))
                print(f"still {target:.2f}", flush=True)
        else:
            fps = args.fps
            n = int(round((args.until or total) * fps))
            first = int(round(args.start * fps))
            w, h = int(round(1440 * args.dpr)), int(round(810 * args.dpr))
            ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-",
                                   "-vf", f"scale={w - w % 2}:{h - h % 2}:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                                   "-tune", "animation", "-r", str(fps), args.out], stdin=subprocess.PIPE)
            t0 = time.time()
            if first:
                for _ in range(first):
                    await page.evaluate(f"window.__clock.advance({1000 / fps})")
            for i in range(first, n):
                if i > 0:
                    await page.evaluate(f"window.__clock.advance({1000 / fps})")
                await settle(page)
                ff.stdin.write(await shot())
                if i % 60 == 0:
                    el = time.time() - t0
                    print(f"frame {i}/{n}  {i / fps:.1f}s  elapsed {el:.0f}s  eta {el / max(1, i - first + 1) * (n - i):.0f}s", flush=True)
            ff.stdin.close(); ff.wait()
        events = await page.evaluate("({plan: window.__tourAudio, sfx: window.__tourSfx, total: window.__tourTotal})")
        (HERE / "out/audio_events.json").write_text(json.dumps(events, indent=1))
        print("total", total)
        await browser.close()

asyncio.run(main())
