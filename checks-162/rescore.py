# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Rescore the saved logic and planted-fact answers of a results file with the current scorer and print every row
whose verdict changes (coding verdicts are kept: they came from running the code).
  rescore.py <results.jsonl> <tasks module> [--write]     --write rewrites the file with the new verdicts"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
path, module = sys.argv[1:3]
os.environ["QSET_MODULE"] = module
import run_quality as rq  # noqa: E402

accepted = {t[0]: t[2] for t in rq.tasks.LOGIC}
gate = [rq.tasks.GATES["east"]] if getattr(rq.tasks, "NEEDLES", None) else None
rows, changed = [json.loads(l) for l in open(path)], 0
for r in rows:
    if r["kind"] == "coding" or r.get("error"):
        continue
    ok, note = rq.score_logic(r["answer"], accepted[r["task"]] if r["kind"] == "logic" else gate)
    if ok != r["pass"]:
        changed += 1
        print(f"{r['label']} {r['task']} seed {r['seed']}: {r['pass']} -> {ok}  ({r['note']!r} -> {note!r})")
    r["pass"], r["note"] = bool(ok), note
print(f"{changed} verdicts changed in {len(rows)} rows")
if "--write" in sys.argv:
    with open(path, "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
