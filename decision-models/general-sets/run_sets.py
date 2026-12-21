# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Ask one local decision server every item of the text sets, then score them (2026-12-15).

Sets: rag-cache and rag-cache-inj from ../decision-api/data (text only, same items the hosted
decision models answered), plus the six general-intelligence sets built by build_gi.py in ./data. Each item goes to
<base_url>/v1/systemone in Jev's request shape ({state, questions, model}); the item's state parts are joined with
blank lines, since both local servers take text only. Answers are graded by decision-api/score.py's generic().

  run_sets.py <base_url> <label> <model> [layout] [--sets a,b]   -> results/<label>/<set>.jsonl + results/scores-<label>.json

One request at a time (no batching), so the seconds per item are single-user latency. Items already answered are
skipped on a rerun. Errors are kept and never turned into an answer.
"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
DAPI = HERE.parent / "decision-api"
sys.path.insert(0, str(DAPI))
import score  # noqa: E402  (decision-api's scorer: generic() grades noul and choice questions)

SETS = {"rag-cache": DAPI / "data/rag-cache", "rag-cache-inj": DAPI / "data/rag-cache-inj"}
SETS.update({s: HERE / "data" / s for s in ("arc", "csqa", "logiqa", "truthfulqa", "medqa", "boolq")})

args = [a for a in sys.argv[1:] if not a.startswith("--")]
base, label, model = args[0].rstrip("/"), args[1], args[2]
layout = args[3] if len(args) > 3 else ""
only = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--sets=")), "")
names = only.split(",") if only else list(SETS)


def text(state):
    return "\n\n".join(p for p in state if isinstance(p, str))


def ask(body):
    req = urllib.request.Request(base + "/v1/systemone", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r), time.time() - t0, None
    except urllib.error.HTTPError as e:
        return None, time.time() - t0, f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}"
    except Exception as e:
        return None, time.time() - t0, f"{type(e).__name__}: {e}"


scores = {}
for name in names:
    items = json.loads((SETS[name] / "manifest.json").read_text())
    out = HERE / "results" / label / f"{name}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["id"] for l in out.read_text().splitlines() if l.strip() and not json.loads(l).get("error")} \
        if out.exists() else set()
    errs = 0
    for it in items:
        if it["id"] in done:
            continue
        body = {"model": model, "state": text(it["state"]), "questions": it["questions"]}
        if layout:
            body["read_kwargs"] = {"decision_attention_layout": layout}
        resp, secs, err = ask(body)
        errs += bool(err)
        row = {"id": it["id"], "model": model, "seconds": round(secs, 3), "error": err,
               "answers": resp.get("answers") if resp else None}
        with open(out, "a") as f:
            f.write(json.dumps(row) + "\n")
        if err and not done and errs == 1 and it is items[0]:
            raise SystemExit(f"{name}: first call failed, stopping: {err}")
    rows = {}
    for l in out.read_text().splitlines():
        r = json.loads(l)
        if r["id"] not in rows or not r.get("error"):
            rows[r["id"]] = r
    s = score.generic(items, rows)
    s["median_s"], s["p90_s"] = score.secs(rows)
    s["errors"] = sum(1 for r in rows.values() if r.get("error"))
    scores[name] = s
    accs = {k: v for k, v in s.items() if k.endswith("_accuracy")}
    print(f"{name}: {len(items)} items, {errs} errors this pass, {accs}, median {s['median_s']} s", flush=True)

prev = HERE / "results" / f"scores-{label}.json"
merged = json.loads(prev.read_text()) if prev.exists() else {}
merged.update(scores)
prev.write_text(json.dumps(merged, indent=1))
