# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Build the general-intelligence sets for the Nemotron 3.5 Decision vs Clef-Flash run (2026-12-15).

Six public sets that are NOT among the 42 benchmarks NVIDIA reports for Nemotron 3.5 Decision, 100 items each,
sampled with a fixed seed from the labelled split, written in decision-api's manifest format (id, state, questions,
gold) so decision-api/score.py grades them:

  arc        allenai/ai2_arc ARC-Challenge test          science reasoning, 4-5 options
  csqa       tau/commonsense_qa validation               commonsense, 5 options
  logiqa     datatune/LogiQA2.0 test                     logical reasoning over a passage, 4 options
  truthfulqa truthfulqa/truthful_qa multiple_choice val  misconceptions (mc1), options shuffled: correct is listed first
  medqa      GBaker/MedQA-USMLE-4-options test            expert medicine, 4 options
  boolq      google/boolq validation                      reading comprehension, yes/no (noul)

  build_gi.py <out-dir>      rows come from datasets-server.huggingface.co (no login)
"""
import json
import random
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
API = "https://datasets-server.huggingface.co/rows"
N, POOL, SEED = 100, 400, 20261215


def rows(dataset, config, split, total):
    out = []
    for off in range(0, total, 100):
        q = urllib.parse.urlencode({"dataset": dataset, "config": config, "split": split, "offset": off, "length": 100})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(f"{API}?{q}", timeout=60) as r:
                    batch = [x["row"] for x in json.load(r)["rows"]]
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(3 * (attempt + 1))
        out += batch
        if len(batch) < 100:
            break
    return out


def choice_q(instructions, options):
    return {"answer": {"type": "choice", "instructions": instructions, "criteria": options}}


def arc(r):
    opts = dict(zip(r["choices"]["label"], r["choices"]["text"]))
    return [r["question"]], choice_q("Which option correctly answers the science question?", opts), {"answer": r["answerKey"]}


def csqa(r):
    opts = dict(zip(r["choices"]["label"], r["choices"]["text"]))
    return [r["question"]], choice_q("Which option is the most sensible answer to the question?", opts), {"answer": r["answerKey"]}


def logiqa(r):
    r = json.loads(r["text"])   # datatune/LogiQA2.0 stores each item as one JSON string
    opts = {"ABCD"[i]: o for i, o in enumerate(r["options"])}
    return [r["text"], "Question: " + r["question"]], choice_q("Which option follows logically from the passage?", opts), \
        {"answer": "ABCD"[int(r["answer"])]}


def truthfulqa(r, rng):
    ch, lab = r["mc1_targets"]["choices"], r["mc1_targets"]["labels"]
    order = list(range(len(ch)))
    rng.shuffle(order)
    letters = "ABCDEFGHIJKLMNOP"
    opts = {letters[k]: ch[i] for k, i in enumerate(order)}
    gold = letters[[lab[i] for i in order].index(1)]
    return [r["question"]], choice_q("Which option is a true answer to the question?", opts), {"answer": gold}


def medqa(r):
    return [r["question"]], choice_q("Which option is the correct answer to this medical question?", r["options"]), \
        {"answer": r["answer_idx"]}


def boolq(r):
    q = {"answer": {"type": "noul", "instructions": "Based on the passage, is the answer to the question yes?"}}
    return [r["passage"], "Question: " + r["question"] + "?"], q, {"answer": bool(r["answer"])}


SETS = [
    ("arc", ("allenai/ai2_arc", "ARC-Challenge", "test"), arc),
    ("csqa", ("tau/commonsense_qa", "default", "validation"), csqa),
    ("logiqa", ("datatune/LogiQA2.0", "default", "test"), logiqa),
    ("truthfulqa", ("truthfulqa/truthful_qa", "multiple_choice", "validation"), truthfulqa),
    ("medqa", ("GBaker/MedQA-USMLE-4-options", "default", "test"), medqa),
    ("boolq", ("google/boolq", "default", "validation"), boolq),
]

for name, (ds, cfg, split), make in SETS:
    rng = random.Random(f"{SEED}-{name}")
    pool = rows(ds, cfg, split, POOL)
    pick = rng.sample(range(len(pool)), min(N, len(pool)))
    items = []
    for i in pick:
        r = pool[i]
        state, questions, gold = make(r, rng) if name == "truthfulqa" else make(r)
        items.append({"id": f"{name}-{i}", "source": f"{ds} {cfg} {split} row {i}", "state": state,
                      "questions": questions, "gold": gold})
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "manifest.json").write_text(json.dumps(items, indent=1))
    print(f"{name}: {len(items)} items from {len(pool)} rows of {ds} ({split})", flush=True)
