# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Ask the four decision models every question of one set through OpenRouter's Decisions API.

    run.py <set> [--models a,b] [--limit N] [--workers 4]      set = disaster | wildlife

- Key: env OPENROUTER_API_KEY, or the file named by env OPENROUTER_KEY_FILE (one line). Never printed or logged.
- Every model gets the same request: the item's state (text + the same JPEG bytes as data URIs, top-level `state`
  parts, which all four adapters accept) and the same questions. Clef is pinned to Cloudflare's own servers.
- One JSON line per item in results/<model slug>/<set>.jsonl: answers, provider, usage, seconds, error. Items already
  answered are skipped, so a rerun picks up where it stopped. Errors are kept (and retried on the next run), never
  turned into an answer.
"""
import argparse
import base64
import concurrent.futures as cf
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
# Results folder for this round (env DECISION_RESULTS). "results" = the 2026-11-19 post; "results-2026-12" = the d1.3 round
RESULTS = os.environ.get("DECISION_RESULTS", "results")
URL = "https://openrouter.ai/api/alpha/decisions"
MODELS = {
    "d1.2-ultra": {"model": "liquid/d1.2-ultra"},
    "d1.3-ultra": {"model": "liquid/d1.3-ultra"},  # 2026-12-01: on OpenRouter since 2026-11-30 (Liquid only)
    "bison-1": {"model": "baseten/bison-1"},  # Baseten Bison 1 (31B), #2 on the AA Decision Index (2026-11-27)
    "gemini-decision-1": {"model": "google/gemini-decision-1"},
    "clef": {"model": "cloudflare/clef", "provider": {"only": ["cloudflare"]}},
    "gpt-6-luna": {"model": "openai/gpt-6-luna-decisions"},
    "microsoft-decision-1.1": {"model": "microsoft/microsoft-decision-1.1"},
    "drex-max": {"model": "nace-ai/drex-max"},
    "jev-1.14": {"model": "typesafe/jev-1.14"},
}
RETRY = (429, 500, 502, 503, 504)


def key():
    k = os.environ.get("OPENROUTER_API_KEY")
    if not k and os.environ.get("OPENROUTER_KEY_FILE"):
        k = open(os.path.expanduser(os.environ["OPENROUTER_KEY_FILE"])).read().strip()
    if not k:
        sys.exit("run.py: set OPENROUTER_API_KEY or OPENROUTER_KEY_FILE")
    return k


def data_uri(path):
    return "data:image/jpeg;base64," + base64.b64encode(open(path, "rb").read()).decode()


def state(set_dir, item):
    """item["state"] is a list of strings and {"image": <file in images/>}; images become image_url parts."""
    out = []
    for part in item["state"]:
        if isinstance(part, str):
            out.append(part)
        else:
            out.append({"type": "image_url", "image_url": {"url": data_uri(os.path.join(set_dir, "images", part["image"]))}})
    return out


def ask(k, body):
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + k, "Content-Type": "application/json"})
    for attempt in range(4):
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read()), time.time() - t0, None
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:500]
            if e.code in RETRY and attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            return None, time.time() - t0, f"HTTP {e.code}: {msg}"
        except Exception as e:
            if attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            return None, time.time() - t0, f"{type(e).__name__}: {e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    k = key()
    set_dir = os.path.join(HERE, "data", a.set)
    items = json.load(open(os.path.join(set_dir, "manifest.json")))
    if a.limit:
        items = items[: a.limit]
    for slug in a.models.split(","):
        spec = MODELS[slug]
        out = os.path.join(HERE, RESULTS, slug, a.set + ".jsonl")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        done = set()
        if os.path.exists(out):
            for ln in open(out):
                r = json.loads(ln)
                if not r.get("error"):
                    done.add(r["id"])
        todo = [i for i in items if i["id"] not in done]
        lock = threading.Lock()

        def one(item):
            body = dict(spec, state=state(set_dir, item), questions=item["questions"])
            resp, secs, err = ask(k, body)
            row = {"id": item["id"], "model": spec["model"], "seconds": round(secs, 3), "error": err,
                   "provider": resp.get("provider") if resp else None,
                   "answers": resp.get("answers") if resp else None, "usage": resp.get("usage") if resp else None}
            with lock, open(out, "a") as f:
                f.write(json.dumps(row) + "\n")
            return err

        errs = 0
        with cf.ThreadPoolExecutor(a.workers) as ex:
            for err in ex.map(one, todo):
                errs += bool(err)
        print(f"{slug}: {len(todo)} asked, {errs} errors, {len(done)} already done -> {out}", flush=True)


if __name__ == "__main__":
    main()
