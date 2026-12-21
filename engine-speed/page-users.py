#!/usr/bin/env python3
# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""turboderp's shape (x.com/turboderp_/status/2117949950839427117): 1 / 2 / 8 users at once, each writing the same
4,000-token bakery page (speed.LONG), greedy, thinking off. Total tok/s = all output tokens / wall.
usage: [WARM=n] page-users.py <base_url> <model> <out.json>"""
import json, sys, threading, time
out = sys.argv[3]
sys.argv = ["speed.py", sys.argv[1], sys.argv[2], "/dev/null"]
import speed

def batch(n):
    res = [None] * n
    def run(i):
        res[i] = speed.chat(speed.LONG, 4000)
    t0 = time.time()
    th = [threading.Thread(target=run, args=(i,)) for i in range(n)]
    [t.start() for t in th]; [t.join() for t in th]
    wall = time.time() - t0
    toks = sum(r["completion_tokens"] or 0 for r in res)
    return {"n": n, "wall_s": round(wall, 2), "output_tokens": toks, "total_tok_s": round(toks / wall, 1),
            "mean_ttft_s": round(sum(r["ttft_s"] or 0 for r in res) / n, 2), "each": res}

import os
WARM = int(os.environ.get("WARM", "0"))  # pages written (one user) before measuring, so the sparse draft head has seen the text
speed.chat("Say hi.", 8)
warm = [batch(1)["total_tok_s"] for _ in range(WARM)]
r = {"started": time.strftime("%F %T"), "prompt": speed.LONG, "max_tokens": 4000, "warm_pages": WARM, "warm_tok_s": warm,
     "runs": [batch(n) for n in (1, 2, 8)]}
r["finished"] = time.strftime("%F %T")
json.dump(r, open(out, "w"), indent=1)
print("warm", warm, json.dumps([(x["n"], x["total_tok_s"], x["output_tokens"], x["wall_s"]) for x in r["runs"]]), flush=True)
