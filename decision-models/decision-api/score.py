# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Score every model's answers against the gold labels; writes results/scores.json and prints a table.

Rules
- A missing answer, an error or a refusal counts as wrong (and is counted separately), never skipped.
- score question: the grade is the most likely grade in `probabilities` (falls back to round(score)).
- noul question: yes when the probability (`noul`) is >= 0.5. Brier = mean (p - truth)^2, lower is better.
- choice question: the `choice` key.
- Seconds: wall time of each request (one request answers all questions of an item), median and p90.
"""
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.environ.get("DECISION_RESULTS", "results")  # same as run.py: "results-2026-12" = the d1.3 round
ORDER = ["d1.3-ultra", "d1.2-ultra", "bison-1", "gemini-decision-1", "clef", "gpt-6-luna", "microsoft-decision-1.1", "drex-max", "jev-1.14"]


def load(slug, set_name):
    p = os.path.join(HERE, RESULTS, slug, set_name + ".jsonl")
    rows = {}
    if os.path.exists(p):
        for ln in open(p):
            r = json.loads(ln)
            if r["id"] not in rows or not r.get("error"):     # a later success replaces an earlier error
                rows[r["id"]] = r
    return rows


def ans(row, q):
    a = (row or {}).get("answers") or {}
    a = a.get(q)
    return None if not a or a.get("type") == "refusal" else a


def grade(a):
    if a is None:
        return None
    pr = a.get("probabilities")
    if pr:
        return int(max(pr, key=lambda k: pr[k]))
    return round(a["score"]) if a.get("score") is not None else None


def secs(rows):
    s = sorted(r["seconds"] for r in rows.values() if not r.get("error"))
    if not s:
        return None, None
    return round(st.median(s), 2), round(s[int(0.9 * (len(s) - 1))], 2)


def cost(rows):
    return round(sum(((r.get("usage") or {}).get("cost") or 0) for r in rows.values()), 5)


def generic(items, rows):
    """Round 2 sets (rag-cache, sec-news, pcb): every question scored by its type. noul: accuracy, Brier, false
    yes / false no. choice: accuracy, plus a per-class count of right answers and the top confusions."""
    out = {"items": len(items)}
    missing = 0
    for q, spec in items[0]["questions"].items():
        n = len(items)
        ok = brier = 0.0
        fyes = fno = 0
        per, wrong = {}, {}
        for it in items:
            truth = it["gold"][q]
            a = ans(rows.get(it["id"]), q)
            if a is None:
                missing += 1
                if spec["type"] == "noul":
                    brier += 1.0
                per.setdefault(str(truth), [0, 0])[1] += 1
                continue
            if spec["type"] == "noul":
                yes = a["noul"] >= 0.5
                ok += yes == truth
                fyes += yes and not truth
                fno += truth and not yes
                brier += (a["noul"] - truth) ** 2
                per.setdefault(str(truth), [0, 0])
                per[str(truth)][0] += yes == truth
                per[str(truth)][1] += 1
            else:
                pick = a.get("choice")
                ok += pick == truth
                per.setdefault(truth, [0, 0])
                per[truth][0] += pick == truth
                per[truth][1] += 1
                if pick != truth:
                    k = f"{truth}->{pick}"
                    wrong[k] = wrong.get(k, 0) + 1
        out[q + "_accuracy"] = round(ok / n, 3)
        out[q + "_per_class"] = {k: f"{v[0]}/{v[1]}" for k, v in sorted(per.items())}
        if spec["type"] == "noul":
            out.update({q + "_brier": round(brier / n, 4), q + "_false_yes": fyes, q + "_false_no": fno})
        else:
            out[q + "_top_mistakes"] = dict(sorted(wrong.items(), key=lambda kv: -kv[1])[:6])
    out["no_answer"] = missing
    return out


def disaster(items, rows):
    n = len(items)
    exact = within = brier_n = 0
    brier = 0.0
    first_ok = missing = 0
    abs_err = []
    conf = [[0] * 5 for _ in range(4)]                  # truth x predicted (col 4 = no answer)
    for it in items:
        r = rows.get(it["id"])
        g = it["gold"]["damage"]
        p = grade(ans(r, "damage"))
        if p is None:
            missing += 1
            conf[g][4] += 1
        else:
            conf[g][p] += 1
            exact += p == g
            within += abs(p - g) <= 1
            abs_err.append(abs(p - g))
        f = ans(r, "send_team_first")
        if f is not None and f.get("noul") is not None:
            first_ok += (f["noul"] >= 0.5) == it["gold"]["send_team_first"]
            brier += (f["noul"] - it["gold"]["send_team_first"]) ** 2
            brier_n += 1
    return {"items": n, "grade_exact": round(exact / n, 3), "grade_within_one": round(within / n, 3),
            "grade_mean_abs_error": round(sum(abs_err) / len(abs_err), 3) if abs_err else None,
            "send_first_accuracy": round(first_ok / n, 3), "send_first_brier": round(brier / brier_n, 4) if brier_n else None,
            "no_answer": missing, "confusion_truth_x_pred": conf}


def wildlife(items, rows):
    n = len(items)
    pres_ok = brier_n = 0
    brier = 0.0
    fn = fp = 0
    animals = [i for i in items if i["gold"]["animal_present"]]
    sp_ok = sp_none = missing = 0
    wrong = {}
    for it in items:
        r = rows.get(it["id"])
        a = ans(r, "animal_present")
        truth = it["gold"]["animal_present"]
        if a is None or a.get("noul") is None:
            missing += 1
        else:
            yes = a["noul"] >= 0.5
            pres_ok += yes == truth
            fn += truth and not yes
            fp += yes and not truth
            brier += (a["noul"] - truth) ** 2
            brier_n += 1
        if truth:
            c = ans(r, "species")
            pick = c.get("choice") if c else None
            sp_ok += pick == it["gold"]["species"]
            sp_none += pick == "no_animal"
            if pick != it["gold"]["species"]:
                wrong[it["gold"]["species"] + "->" + str(pick)] = wrong.get(it["gold"]["species"] + "->" + str(pick), 0) + 1
    return {"items": n, "animal_present_accuracy": round(pres_ok / n, 3), "missed_animals": fn,
            "false_animals": fp, "animal_present_brier": round(brier / brier_n, 4) if brier_n else None,
            "species_accuracy": round(sp_ok / len(animals), 3), "species_said_no_animal": sp_none,
            "no_answer": missing, "species_mistakes": dict(sorted(wrong.items(), key=lambda kv: -kv[1]))}


def main():
    sets = sys.argv[1:] or ["disaster", "wildlife"]
    out = {}
    for s in sets:
        mf = os.path.join(HERE, "data", s, "manifest.json")
        if not os.path.exists(mf):
            continue
        items = json.load(open(mf))
        for slug in ORDER:
            rows = load(slug, s)
            if not rows:
                continue
            sub = [i for i in items if i["id"] in rows] if len(rows) < len(items) else items
            res = {"disaster": disaster, "wildlife": wildlife}.get(s, generic)(sub, rows)
            med, p90 = secs(rows)
            res.update({"errors": sum(bool(r.get("error")) for r in rows.values()), "median_s": med, "p90_s": p90,
                        "cost_usd": cost(rows), "providers": sorted({r.get("provider") or "?" for r in rows.values()})})
            out.setdefault(s, {})[slug] = res
            print(s, slug, json.dumps({k: v for k, v in res.items() if k not in ("confusion_truth_x_pred", "species_mistakes")
                                       and not k.endswith(("_per_class", "_top_mistakes"))}))
    json.dump(out, open(os.path.join(HERE, RESULTS, "scores.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
