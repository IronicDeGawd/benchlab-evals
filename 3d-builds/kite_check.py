#!/usr/bin/env python3
# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""The Runaway Kite: auto checks (scorecard items 1-6) for one arm's index.html.

Usage (Python with Playwright and a Chrome; see the launch args below):
  python kite_check.py <arm>.html <out-dir>
Writes <out>/check.json, frames-*.png. Items 7-12 (characters, story, camera, kite, sound, charm) are the owner's.

  1 console clean: start screen 3 s, the whole ?autoplay=1 run, and the ?manual seeks
  2 plays the full 60 s: __film.duration == 60, t reaches >= 59 in real time, the film ends (playing false or end card)
  3 seek(t) exact: seek to t, screenshot; seek elsewhere; seek back to t, screenshot: the two match (5 times)
  4 beats on time: seek to the middle of each story beat; __film.beat must be 0..7 in order
  5 >= 50 fps at 1920x1080 in real-time playback (median __film.fps over the run, first 3 s skipped)
  6 bright: one frame per second via seek; mean luminance of every frame >= 0.25 and none mostly dark
"""
import json
import os
import statistics
import sys
import time

from playwright.sync_api import sync_playwright

ARGS = ["--use-angle=gl-egl", "--use-gl=angle", "--enable-gpu", "--ignore-gpu-blocklist", "--no-sandbox",
        "--autoplay-policy=no-user-gesture-required"]
FILM_JS = "() => { const f = window.__film; return f ? JSON.parse(JSON.stringify(f)) : null; }"
SEEK_JS = "async t => { await window.seek(t); await new Promise(r => requestAnimationFrame(() => r())); return true; }"
BEAT_MID = [3, 10, 16, 24, 34, 43, 51.5, 57.5]          # middle of each beat in the prompt's story table
DET_TIMES = [4, 15.5, 27, 41, 56]
# compare two PNGs (base64) in the page: share of pixels that differ by > 30/765
DIFF_JS = """async ([a, b]) => {
  const load = s => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.src = 'data:image/png;base64,' + s; });
  const [ia, ib] = await Promise.all([load(a), load(b)]);
  const w = Math.min(ia.width, ib.width), h = Math.min(ia.height, ib.height);
  const c = new OffscreenCanvas(w, h), x = c.getContext('2d', { willReadFrequently: true });
  x.drawImage(ia, 0, 0); const da = x.getImageData(0, 0, w, h).data;
  x.clearRect(0, 0, w, h); x.drawImage(ib, 0, 0); const db = x.getImageData(0, 0, w, h).data;
  let d = 0; for (let k = 0; k < da.length; k += 4)
    if (Math.abs(da[k]-db[k]) + Math.abs(da[k+1]-db[k+1]) + Math.abs(da[k+2]-db[k+2]) > 30) d++;
  return d / (w * h); }"""
# mean relative luminance (0-1) and share of dark pixels (< 0.15) of a PNG (base64)
LUMA_JS = """async s => {
  const i = await new Promise(r => { const im = new Image(); im.onload = () => r(im); im.src = 'data:image/png;base64,' + s; });
  const w = 320, h = Math.round(320 * i.height / i.width), c = new OffscreenCanvas(w, h), x = c.getContext('2d', { willReadFrequently: true });
  x.drawImage(i, 0, 0, w, h); const d = x.getImageData(0, 0, w, h).data;
  let sum = 0, dark = 0, n = w * h;
  for (let k = 0; k < d.length; k += 4) {
    const l = (0.2126 * d[k] + 0.7152 * d[k+1] + 0.0722 * d[k+2]) / 255; sum += l; if (l < 0.15) dark++; }
  return [sum / n, dark / n]; }"""


def open_page(b, url, w, h, log):
    pg = b.new_page(viewport={"width": w, "height": h})
    pg.on("console", lambda m: log.append({"type": m.type, "text": m.text[:300]})
          if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: log.append({"type": "pageerror", "text": str(e)[:300]}))
    pg.goto(url, wait_until="load", timeout=60000)
    return pg


def b64shot(pg, path=None):
    import base64
    png = pg.screenshot(type="png")
    if path:
        with open(path, "wb") as f:
            f.write(png)
    return base64.b64encode(png).decode()


def main(html, out):
    os.makedirs(out, exist_ok=True)
    url = "file://" + os.path.abspath(html)
    res, log = {"file": html, "checks": {}}, []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=ARGS)
        try:
            pg = open_page(b, url, 1280, 720, log)               # start screen
            pg.wait_for_timeout(3000)
            res["start"] = pg.evaluate(FILM_JS)
            b64shot(pg, os.path.join(out, "start.png"))
            pg.close()

            # 2 + 5: real-time autoplay at 1920x1080
            pg = open_page(b, url + "?autoplay=1", 1920, 1080, log)
            samples, t0 = [], time.time()
            while time.time() - t0 < 75:
                f = pg.evaluate(FILM_JS)
                if f:
                    samples.append({"wall": round(time.time() - t0, 1), **{k: f.get(k) for k in
                                                                          ("t", "playing", "beat", "duration", "fps")}})
                    if (f.get("t") or 0) >= 59 and not f.get("playing"):
                        break
                pg.wait_for_timeout(500)
            b64shot(pg, os.path.join(out, "autoplay-end.png"))
            pg.close()
            tmax = max([s["t"] or 0 for s in samples] or [0])
            ended = any((s["t"] or 0) >= 59 for s in samples) and (not samples[-1]["playing"] or tmax >= 59.5)
            res["checks"]["2_full_60s"] = {"pass": bool(samples) and samples[0].get("duration") == 60 and ended,
                                           "t_max": tmax, "duration": samples[0].get("duration") if samples else None,
                                           "wall_s": samples[-1]["wall"] if samples else None}
            fps = [s["fps"] for s in samples if isinstance(s.get("fps"), (int, float)) and s["wall"] > 3]
            res["checks"]["5_fps"] = {"pass": bool(fps) and statistics.median(fps) >= 50,
                                      "median": statistics.median(fps) if fps else None,
                                      "min": min(fps) if fps else None}

            # 3, 4, 6: manual clock
            pg = open_page(b, url + "?manual", 1920, 1080, log)
            pg.wait_for_timeout(1500)
            has_seek = pg.evaluate("() => typeof window.seek === 'function'")
            if not has_seek:
                for k in ("3_seek_exact", "4_beats_on_time", "6_bright"):
                    res["checks"][k] = {"pass": False, "why": "window.seek missing in ?manual"}
            else:
                diffs = []
                for t in DET_TIMES:
                    pg.evaluate(SEEK_JS, t)
                    a = b64shot(pg)
                    pg.evaluate(SEEK_JS, 30 if t < 30 else 8)
                    pg.evaluate(SEEK_JS, t)
                    c = b64shot(pg)
                    diffs.append(round(pg.evaluate(DIFF_JS, [a, c]), 4))
                res["checks"]["3_seek_exact"] = {"pass": max(diffs) <= 0.002, "diff_per_time": dict(zip(DET_TIMES, diffs))}
                beats = []
                for t in BEAT_MID:
                    pg.evaluate(SEEK_JS, t)
                    beats.append((pg.evaluate(FILM_JS) or {}).get("beat"))
                res["checks"]["4_beats_on_time"] = {"pass": beats == list(range(8)), "beat_at_mid": dict(zip(BEAT_MID, beats))}
                lumas = []
                for t in range(0, 61):
                    pg.evaluate(SEEK_JS, min(t, 59.9))
                    s = b64shot(pg, os.path.join(out, f"frame-{t:02d}.png") if t % 5 == 0 else None)
                    m, dark = pg.evaluate(LUMA_JS, s)
                    lumas.append({"t": t, "mean": round(m, 3), "dark": round(dark, 3)})
                worst = min(lumas, key=lambda x: x["mean"])
                res["checks"]["6_bright"] = {"pass": all(x["mean"] >= 0.25 and x["dark"] < 0.5 for x in lumas),
                                             "darkest": worst, "mean_all": round(statistics.mean(x["mean"] for x in lumas), 3)}
                res["luma"] = lumas
            pg.close()
        finally:
            b.close()
    res["checks"]["1_console_clean"] = {"pass": not log, "count": len(log), "first": log[:8]}
    with open(os.path.join(out, "check.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: v.get("pass") for k, v in res["checks"].items()}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
