# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Keeper decision test, Clef-Flash arm (2026-12-13): Cloudflare's Clef-Flash decision model, run locally by llama.cpp
on the RTX 5060 Ti, asked exactly what Jev was asked in run_jev.py (same four typed questions, same state text, same
45 tasks). llama.cpp's /v1/systemone answers in Jev's shape, so the scoring is run_jev.py's.

  run_clef.py <base_url> [label]   e.g. http://127.0.0.1:8099   -> results-<label>.jsonl + a line in summary.jsonl
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
# Copied from run_jev.py (importing it would run its loop against the hosted API).
QUESTIONS = {
    "think": {"type": "choice",
              "instructions": "The thinking level the coding agent should use for the main phase of this task",
              "criteria": {
                  "low": "Lookups, summaries and plain documentation: nothing to design or debug",
                  "high": "Ordinary application code: pages, endpoints, scripts, config, refactors",
                  "xhigh": "Contracts, security, auth, payments, secrets, concurrency, or debugging an unknown cause"}},
    "main": {"type": "choice",
             "instructions": "The kind of work the main phase of this task is",
             "criteria": {"code": "Writing or fixing code, tests or build/config files",
                          "doc": "Writing or editing documentation only, with no code change"}},
    "research": {"type": "noul",
                 "instructions": "The task adds a new package or dependency, so its current version must be researched first"},
    "review": {"type": "noul",
               "instructions": "The task touches smart contracts, wallets or keys, authentication or permissions, payments, or stored secrets, so it needs a separate security review phase"},
}
tasks = [json.loads(l) for f in ("tasks-xhigh.jsonl", "tasks-high.jsonl", "tasks-low.jsonl")
         for l in (HERE / f).read_text().splitlines() if l.strip()]
URL = sys.argv[1].rstrip("/") + "/v1/systemone"
LABEL = sys.argv[2] if len(sys.argv) > 2 else "clef-flash-q8"
MODEL = sys.argv[3] if len(sys.argv) > 3 else "clef-flash"   # 2026-12-15: served model name, for the Nemotron arm
LAYOUT = sys.argv[4] if len(sys.argv) > 4 else ""            # Nemotron only: state_sees_no_questions = packed mode
out = HERE / f"results-{LABEL}.jsonl"
out.write_text("")
rows, model = [], None
for t in tasks:
    state = f"Task: {t['title']}\nDetails: {t['detail']}\nFiles: {t['files']}"
    req_body = {"state": state, "model": MODEL, "questions": QUESTIONS}
    if LAYOUT:
        req_body["read_kwargs"] = {"decision_attention_layout": LAYOUT}
    body = json.dumps(req_body).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    t0, rec = time.time(), {"id": t["id"], "expect": {k: t[k] for k in ("think", "main", "research", "review")}}
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            d = json.load(r)
        model = d.get("model", model)
        a = d["answers"]
        think, main = a["think"]["choice"], a["main"]["choice"]
        research, review = a["research"]["noul"], a["review"]["noul"]
        rec.update(valid=True, main_asked=think, got={"think": think, "main": main, "research": round(research, 3),
                                                      "review": round(review, 3),
                                                      "think_conf": a["think"].get("confidence")},
                   role=main == t["main"], think=think == t["think"],
                   research=(research >= 0.5) == t["research"], review=(review >= 0.5) == t["review"])
    except Exception as e:
        detail = ""
        if hasattr(e, "read"):
            try:
                detail = e.read().decode()[:300]
            except Exception:
                pass
        rec.update(valid=False, role=False, think=False, research=False, review=False, error=f"{e} {detail}"[:400])
    rec["s"] = round(time.time() - t0, 2)
    rows.append(rec)
    with open(out, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(rec["id"], "ok" if rec["valid"] else "INVALID " + rec.get("error", "")[:160], rec.get("main_asked"), f"{rec['s']}s", flush=True)
    if not rec["valid"] and len(rows) == 1:
        raise SystemExit("first call failed: stopping before sending the rest")

n = len(rows)
pct = lambda k: round(sum(1 for r in rows if r.get(k)) / n * 100, 1)
by = {lvl: [r for r in rows if r["expect"]["think"] == lvl] for lvl in ("xhigh", "high", "low")}
summary = {"label": f"{LABEL} (local, 5060 Ti)", "model": model, "tasks": n, "valid": pct("valid"), "role": pct("role"),
           "think": pct("think"),
           "think_by_level": {lvl: f"{sum(1 for r in rs if r.get('think'))}/{len(rs)}" for lvl, rs in by.items()},
           "research": pct("research"), "review": pct("review"),
           "all_correct": round(sum(1 for r in rows if all(r.get(k) for k in ("valid", "role", "think", "research", "review"))) / n * 100, 1),
           "s_median": sorted(r["s"] for r in rows)[n // 2], "s_total": round(sum(r["s"] for r in rows), 1)}
with open(HERE / "summary.jsonl", "a") as f:
    f.write(json.dumps(summary) + "\n")
print("SUMMARY", json.dumps(summary), flush=True)
