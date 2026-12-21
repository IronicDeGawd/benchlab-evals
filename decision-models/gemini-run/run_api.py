# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Hosted arms of the decision test (2026-12-17): Gemini Decision 2 and Liquid d1.3-ultra through OpenRouter's Decisions
API, asked the same 945 requests the local models (Nemotron 3.5 Decision 8B, Clef-Flash) answered on 2026-12-15.

  run_api.py [--smoke]     -> results/<label>/<set>.jsonl

- Same body as the local arms: state = the item's text parts joined with blank lines, same questions, options, order.
- One request at a time. The two models take turns on every item (and swap who goes first), so both see the same
  network conditions. One kept-open connection per model, opened and warmed before the timing starts.
- `seconds` is the successful attempt alone, from sending to the last byte. Retries are recorded, never hidden.
  `reconnected` marks a request that had to open a new connection first.
- Items already answered are skipped on a rerun. Errors are kept and never turned into an answer.
- Key: the file named by OPENROUTER_KEY_FILE. Never printed or logged.
"""
import http.client
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
OLD = HERE.parent / "2026-12-15-nemotron-decision-vs-clef"
DAPI = Path(__file__).resolve().parent.parent / "decision-api"
KEY = Path(os.environ["OPENROUTER_KEY_FILE"]).expanduser().read_text().strip()
HOST, PATH = "openrouter.ai", "/api/alpha/decisions"
ARMS = {
    "gemini-decision-2": {"model": "google/gemini-decision-2",
                          "provider": {"only": [os.environ.get("GEMINI_PROVIDER", "google-ai-studio")]}},
    "d1.3-ultra": {"model": "liquid/d1.3-ultra"},
}
RETRY = (408, 429, 500, 502, 503, 504)
SMOKE = "--smoke" in sys.argv


def routing_questions():
    """The four keeper questions, read out of run_arm.py (importing it would run its loop)."""
    src = (OLD / "run_arm.py").read_text()
    ns = {}
    exec(src[src.index("QUESTIONS = {"):src.index("tasks = [")], ns)
    return ns["QUESTIONS"]


def load_sets():
    q = routing_questions()
    tasks = [json.loads(l) for f in ("tasks-xhigh.jsonl", "tasks-high.jsonl", "tasks-low.jsonl")
             for l in (OLD / f).read_text().splitlines() if l.strip()]
    sets = {"routing": [{"id": t["id"], "questions": q,
                         "text": f"Task: {t['title']}\nDetails: {t['detail']}\nFiles: {t['files']}"} for t in tasks]}
    dirs = {"rag-cache": DAPI / "data/rag-cache", "rag-cache-inj": DAPI / "data/rag-cache-inj"}
    dirs.update({s: OLD / "data" / s for s in ("arc", "csqa", "logiqa", "truthfulqa", "medqa", "boolq")})
    for name, d in dirs.items():
        sets[name] = [{"id": i["id"], "questions": i["questions"],
                       "text": "\n\n".join(p for p in i["state"] if isinstance(p, str))}
                      for i in json.loads((d / "manifest.json").read_text())]
    return sets


class Line:
    """One kept-open HTTPS connection."""

    def __init__(self):
        self.c = None

    def open(self):
        self.c = http.client.HTTPSConnection(HOST, timeout=120)
        self.c.connect()

    def post(self, body):
        data = json.dumps(body).encode()
        tries = []
        for attempt in range(5):
            fresh = self.c is None
            t0 = time.perf_counter()
            try:
                if fresh:
                    self.open()
                self.c.request("POST", PATH, body=data, headers={
                    "Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
                r = self.c.getresponse()
                raw = r.read()
                secs = time.perf_counter() - t0
                if r.status == 200:
                    return json.loads(raw), secs, None, tries, fresh
                err = f"HTTP {r.status}: {raw.decode(errors='replace')[:300]}"
                if r.status not in RETRY:
                    return None, secs, err, tries, fresh
                wait = 5 * (attempt + 1)
            except Exception as e:
                secs, err, wait = time.perf_counter() - t0, f"{type(e).__name__}: {e}", 1
                self.c = None
            tries.append(err)
            time.sleep(wait)
        return None, secs, err, tries, fresh


def main():
    sets = load_sets()
    total = sum(len(v) for v in sets.values())
    print("sets", {k: len(v) for k, v in sets.items()}, "total", total, flush=True)
    assert total == 945, total
    if SMOKE:
        sets = {k: v[:1] for k, v in sets.items() if k in ("routing", "rag-cache", "boolq")}
    outdir = HERE / ("smoke" if SMOKE else "results")
    lines = {a: Line() for a in ARMS}
    warm = sets["routing"][0]
    for a, spec in ARMS.items():      # warm-up calls: not recorded
        for _ in range(2):
            resp, secs, err, _, _ = lines[a].post(dict(spec, state=warm["text"], questions=warm["questions"]))
            print("warm-up", a, round(secs, 3), err or "ok", flush=True)
            if err:
                raise SystemExit("warm-up failed, stopping")
    n = 0
    for name, items in sets.items():
        outs, done = {}, {}
        for a in ARMS:
            p = outs[a] = outdir / a / f"{name}.jsonl"
            p.parent.mkdir(parents=True, exist_ok=True)
            rows = [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []
            done[a] = {r["id"] for r in rows if not r["error"]}
        for it in items:
            order = list(ARMS) if n % 2 == 0 else list(ARMS)[::-1]
            n += 1
            for a in order:
                if it["id"] in done[a]:
                    continue
                resp, secs, err, tries, fresh = lines[a].post(dict(ARMS[a], state=it["text"], questions=it["questions"]))
                resp = resp or {}
                row = {"id": it["id"], "model": resp.get("model"), "provider": resp.get("provider"),
                       "seconds": round(secs, 4), "error": err, "retries": tries, "reconnected": fresh,
                       "answers": resp.get("answers"), "usage": resp.get("usage"), "at": round(time.time(), 1)}
                with open(outs[a], "a") as f:
                    f.write(json.dumps(row) + "\n")
                if err:
                    print("ERROR", a, name, it["id"], err[:200], flush=True)
        print(f"done {name} ({n} items so far)", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
