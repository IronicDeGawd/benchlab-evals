# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Score the four arms on the same 945 requests (2026-12-17). Local rows come from the 2026-12-15 run, unchanged.
Grading: decision-api/score.py generic() for the eight sets, run_arm.py's rule for the 45 routing tasks.
Writes scores.json and prints the tables."""
import json
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).parent
OLD = HERE.parent / "2026-12-15-nemotron-decision-vs-clef"
DAPI = Path(__file__).resolve().parent.parent / "decision-api"
sys.path.insert(0, str(DAPI))
import score  # noqa: E402

PUBLIC = ("arc", "csqa", "logiqa", "truthfulqa", "medqa", "boolq")
DIRS = {"rag-cache": DAPI / "data/rag-cache", "rag-cache-inj": DAPI / "data/rag-cache-inj",
        **{s: OLD / "data" / s for s in PUBLIC}}
ARMS = {"gemini-decision-2": HERE / "results/gemini-decision-2", "d1.3-ultra": HERE / "results/d1.3-ultra",
        "nemotron-nvfp4": OLD / "results/nemotron-nvfp4", "clef-flash-q8": OLD / "results/clef-flash-q8"}
TASKS = {json.loads(l)["id"]: json.loads(l) for f in ("tasks-xhigh.jsonl", "tasks-high.jsonl", "tasks-low.jsonl")
         for l in (OLD / f).read_text().splitlines() if l.strip()}


def rows_of(p):
    rows = {}
    for l in p.read_text().splitlines():
        r = json.loads(l)
        if r["id"] not in rows or not r.get("error"):
            rows[r["id"]] = r
    return rows


def routing(arm, folder):
    if folder.parent.parent == OLD:     # local arms: run_arm.py already graded them
        rs = [json.loads(l) for l in (OLD / f"results-{arm}.jsonl").read_text().splitlines()]
        ok = {r["id"]: all(r.get(k) for k in ("valid", "role", "think", "research", "review")) for r in rs}
        return ok, [r["s"] for r in rs], 0, 0
    rows, ok = rows_of(folder / "routing.jsonl"), {}
    for i, t in TASKS.items():
        a = (rows.get(i) or {}).get("answers")
        ok[i] = bool(a) and a["think"]["choice"] == t["think"] and a["main"]["choice"] == t["main"] \
            and (a["research"]["noul"] >= .5) == t["research"] and (a["review"]["noul"] >= .5) == t["review"]
    return ok, [r["seconds"] for r in rows.values() if not r["error"]], cost(rows), toks(rows)


def cost(rows):
    return sum((r.get("usage") or {}).get("cost") or 0 for r in rows.values())


def toks(rows):
    return sum((r.get("usage") or {}).get("input_tokens") or 0 for r in rows.values())


out = {}
for arm, folder in ARMS.items():
    s = out[arm] = {"acc": {}, "median_ms": {}, "p90_ms": {}, "n": {}}
    ok, secs, c, tk = routing(arm, folder)
    allsecs, errs, retries, reconn = list(secs), 0, 0, 0
    s["acc"]["routing"] = round(100 * sum(ok.values()) / 45, 1)
    s["routing_wrong"] = [i for i, v in ok.items() if not v]
    s["median_ms"]["routing"] = round(1000 * st.median(secs))
    s["n"]["routing"] = len(ok)
    for name, d in DIRS.items():
        items, rows = json.loads((d / "manifest.json").read_text()), rows_of(folder / f"{name}.jsonl")
        g = score.generic(items, rows)
        s["n"][name] = len(rows)
        if name.startswith("rag"):
            s["acc"][name] = {"reuse": round(100 * g["reuse_cache_accuracy"], 1), "route": round(100 * g["route_accuracy"], 1)}
            s.setdefault("reuse_detail", {})[name] = {k: v for k, v in g.items() if "reuse" in k}
        else:
            s["acc"][name] = round(100 * next(v for k, v in g.items() if k.endswith("_accuracy")), 1)
        sec = sorted(r["seconds"] for r in rows.values() if not r.get("error"))
        s["median_ms"][name], s["p90_ms"][name] = round(1000 * st.median(sec)), round(1000 * sec[int(.9 * (len(sec) - 1))])
        allsecs += sec
        c, tk = c + cost(rows), tk + toks(rows)
        errs += sum(1 for r in rows.values() if r.get("error"))
        retries += sum(len(r.get("retries") or []) for r in rows.values())
        reconn += sum(bool(r.get("reconnected")) for r in rows.values())
    s["public_avg"] = round(st.mean(s["acc"][p] for p in PUBLIC), 1)
    s["all_median_ms"], s["total_s"] = round(1000 * st.median(allsecs)), round(sum(allsecs), 1)
    s.update(cost=round(c, 4), input_tokens=tk, errors=errs, retries=retries, reconnected=reconn, answered=len(allsecs))
(HERE / "scores.json").write_text(json.dumps(out, indent=1))
for a, s in out.items():
    print("\n##", a)
    for k, v in s.items():
        print("  ", k, v)
