# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Score every results/<model>/<set>.jsonl against the gold answers. Prints one table per set and writes
results/scores.json. Accuracy = share of questions answered correctly (an unparseable reply counts as wrong);
latency = per picture (all its questions) and per question; Brier = mean (p - truth)^2 for yes/no questions, only
for models that give a probability (the decision models)."""
import json, os, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = ["d1-2b", "d1-omni-2b", "qwen3.5-2b", "internvl3.5-2b"]
SETS = ["route", "inspect", "present", "moderate"]


def score(path):
    rows = [json.loads(l) for l in open(path)]
    right = total = invalid = fails = 0
    by_q, lat, lat_q, brier = {}, [], [], []
    for r in rows:
        if "fail" in r:
            fails += 1
            total += len(r["gold"])
            continue
        lat.append(r["lat"])
        n_q = len(r["gold"])
        lat_q.extend(r["per_q"].values() if r["per_q"] else [r["lat"] / n_q] * n_q)
        for name, g in r["gold"].items():
            a = r["answers"][name]
            ok = a["pred"] == g
            invalid += a["pred"] is None
            right += ok; total += 1
            k = name if name in ("defective", "defect", "doc_type", "violent", "which") else "yes/no"
            by_q.setdefault(k, [0, 0]); by_q[k][0] += ok; by_q[k][1] += 1
            if isinstance(g, bool) and a.get("p") is not None:
                brier.append((a["p"] - float(g)) ** 2)
    return {"n_pictures": len(rows), "questions": total, "accuracy": right / total if total else 0,
            "by_question": {k: v[0] / v[1] for k, v in by_q.items()}, "invalid": invalid, "fails": fails,
            "lat_picture_median": statistics.median(lat) if lat else None,
            "lat_question_median": statistics.median(lat_q) if lat_q else None,
            "brier": statistics.mean(brier) if brier else None}


out = {}
for s in SETS:
    rows = []
    for m in MODELS:
        p = os.path.join(HERE, "results", m, s + ".jsonl")
        if os.path.exists(p):
            out.setdefault(s, {})[m] = r = score(p)
            rows.append(r)
            print("%-9s %-15s acc %.3f (%d q) %s  invalid %d fail %d  lat/pic %.3fs lat/q %.3fs  brier %s" % (
                s, m, r["accuracy"], r["questions"], {k: round(v, 3) for k, v in r["by_question"].items()},
                r["invalid"], r["fails"], r["lat_picture_median"] or 0, r["lat_question_median"] or 0,
                "%.3f" % r["brier"] if r["brier"] is not None else "-"))
json.dump(out, open(os.path.join(HERE, "results", "scores.json"), "w"), indent=1)
