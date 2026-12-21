#!/usr/bin/env python3
# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Per-task and per-category LiveBench scores straight from the ground-truth judgment files (mean score x 100 per task,
category = mean of its tasks, overall = mean of categories, as LiveBench averages). usage: score.py <model-id> [...]"""
import glob
import json
import sys
from collections import defaultdict

ROOT = os.environ.get("LIVEBENCH_ROOT", "livebench/livebench/data/live_bench")
for model in sys.argv[1:]:
    tasks = {}
    for f in sorted(glob.glob(f"{ROOT}/*/*/model_judgment/ground_truth_judgment.jsonl")):
        cat, task = f.split("/")[-4], f.split("/")[-3]
        rows = {}
        for line in open(f):
            r = json.loads(line)
            if r.get("model") == model:
                rows[r["question_id"]] = r["score"]
        if rows:
            tasks[(cat, task)] = (100 * sum(rows.values()) / len(rows), len(rows))
    cats = defaultdict(list)
    for (cat, _), (s, _) in tasks.items():
        cats[cat].append(s)
    catavg = {c: sum(v) / len(v) for c, v in cats.items()}
    print(json.dumps({"model": model, "questions": sum(n for _, n in tasks.values()),
                      "overall": round(sum(catavg.values()) / len(catavg), 1),
                      "categories": {c: round(v, 1) for c, v in sorted(catavg.items())},
                      "tasks": {f"{c}/{t}": [round(s, 1), n] for (c, t), (s, n) in sorted(tasks.items())}}, indent=1))
