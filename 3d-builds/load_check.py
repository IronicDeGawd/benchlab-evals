# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Headless page load check for the 3D builds (no model, no GPU). Usage: python load_check.py <work dir> <screenshot.png>
Serves the work dir locally, opens index.html (or the one .html file) in headless Chrome through Playwright with software
rendering (SwiftShader), collects console and page errors for 15 s, saves a 1280x720 screenshot at 8 s, and prints one JSON
line: page, canvas present, WebGL available, error counts, first errors, and whether the screenshot is not one flat colour
(pixel std-dev > 2). Needs: playwright, numpy, Pillow, a Chrome (env CHROME, default /usr/bin/google-chrome) and internet
(the pages load three.js from a CDN)."""
import functools, http.server, json, os, sys, threading, time
work, shot = sys.argv[1:3]
W, H, T_SHOT, T_END = 1280, 720, 8, 15
htmls = sorted(f for f in os.listdir(work) if f.lower().endswith(".html"))
page_name = "index.html" if "index.html" in htmls else (htmls[0] if len(htmls) == 1 else None)
if page_name is None:
    print(json.dumps({"page": None, "reason": "no index.html and %d .html files" % len(htmls)})); sys.exit(0)
try:
    from playwright.sync_api import sync_playwright
    import numpy as np
    from PIL import Image
    class Q(http.server.SimpleHTTPRequestHandler):   # quiet; a missing favicon is not a page error
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path.startswith("/favicon.ico") and not os.path.exists(os.path.join(work, "favicon.ico")):
                self.send_response(204); self.end_headers(); return
            super().do_GET()
    h = functools.partial(Q, directory=work)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    cons, perrs = [], []
    r = {"page": page_name}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), headless=True,
                              args=["--disable-gpu", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                    "--ignore-gpu-blocklist"])
        pg = b.new_context(viewport={"width": W, "height": H}).new_page()
        pg.on("console", lambda m: cons.append(m.text[:300]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: perrs.append(str(e)[:300]))
        t0 = time.time()
        try: pg.goto("http://127.0.0.1:%d/%s" % (srv.server_address[1], page_name), wait_until="domcontentloaded", timeout=60000)
        except Exception as e: perrs.append("goto: " + str(e)[:200])
        time.sleep(max(0, T_SHOT - (time.time() - t0)))
        try:
            pg.screenshot(path=shot, timeout=30000); r["screenshot"] = os.path.basename(shot)
        except Exception as e: r["screenshot_error"] = str(e)[:200]
        time.sleep(max(0, T_END - (time.time() - t0)))
        try:
            r["canvas"] = bool(pg.evaluate("() => !!document.querySelector('canvas')"))
            r["webgl_available"] = bool(pg.evaluate("() => !!document.createElement('canvas').getContext('webgl2')"))
        except Exception as e: r["eval_error"] = str(e)[:200]
        b.close()
    srv.shutdown()
    r["console_errors"] = len(cons); r["page_errors"] = len(perrs)
    r["first_errors"] = (cons + perrs)[:3]
    if os.path.isfile(shot):
        a = np.asarray(Image.open(shot).convert("RGB"), dtype="float64")
        r["shot_std"] = round(float(a.std()), 2); r["shot_not_flat"] = bool(a.std() > 2.0)
    print(json.dumps(r))
except Exception as e:
    print(json.dumps({"page": page_name, "load_check_error": str(e)[:300]}))
