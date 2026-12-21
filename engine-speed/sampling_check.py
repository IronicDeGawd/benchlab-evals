# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Does the server apply per-request sampling? Same prompt, no prompt cache, several times at temperature 1.0 (plain
sampling, different seeds) and at temperature 0. Prints whether the texts differ.
  sampling_check.py <port> <label> <out.jsonl> ['<extra json>']"""
import json, sys, urllib.request

port, label, out = sys.argv[1:4]
extra = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
URL = f"http://127.0.0.1:{port}/v1/chat/completions"
PROMPT = "Write a 120-word story about a lighthouse keeper who finds something odd on the beach."


def ask(**kw):
    body = {"messages": [{"role": "user", "content": PROMPT}], "max_tokens": 160, "cache_prompt": False, **extra, **kw}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=600).read())["choices"][0]["message"]["content"]


hot = [ask(temperature=1.0, top_p=1.0, top_k=0, min_p=0, seed=s) for s in (1, 2, 3)]
cold = [ask(temperature=0, seed=s) for s in (1, 2)]
r = {"label": label, "mode": "sampling",
     "temp1_distinct_texts": len(set(hot)), "temp1_runs": len(hot),
     "temp0_distinct_texts": len(set(cold)), "temp0_runs": len(cold),
     "temp1_equals_temp0": hot[0] == cold[0],
     "temp1_starts": [t[:60] for t in hot], "temp0_starts": [t[:60] for t in cold]}
with open(out, "a") as f:
    f.write(json.dumps(r) + "\n")
print("   ", json.dumps(r), flush=True)
