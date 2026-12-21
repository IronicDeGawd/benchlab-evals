#!/usr/bin/env python3
# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""ExLlamaV3 in-process page test, no HTTP server: turboderp's shape (2026-11-05 follow-up).

Loads the model with exllamav3.model_init, builds a Generator with the drafting flags (sparse draft head included),
then writes the bakery page (speed.LONG, thinking off, greedy) for 1, 2 and 8 users at once.
Aggregate tok/s = all new tokens / wall time from enqueue to the last job finishing (prefill included; prompt is 85 tokens).
usage: direct-bench.py --out runs/x/direct.json [--max_new 8192] [--bsz 1,2,8] [--warm 1] -- <model_init flags>
"""
import argparse
import json
import sys
import time

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--max_new", type=int, default=8192)
ap.add_argument("--bsz", default="1,2,8")
ap.add_argument("--warm", type=int, default=1)
own, _, init_argv = " ".join(sys.argv[1:]).partition(" -- ")
args = ap.parse_args(own.split())

from exllamav3 import model_init, Generator, Job
from exllamav3.generator.sampler.presets import ArgmaxSampler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["speed.py", "http://unused", "unused", "/dev/null"]
import speed

p = argparse.ArgumentParser()
model_init.add_args(p, add_draft_model_args=True)
a = p.parse_args(init_argv.split())
model, config, cache, tok, draft_model, draft_config, draft_cache = model_init.init(a, progress=True)
gen = Generator(model, cache, tok, draft_model=draft_model, draft_cache=draft_cache,
                num_draft_tokens=a.num_draft_tokens, sparse_draft_head=a.sparse_draft_head)
ids = tok.hf_chat_template([{"role": "user", "content": speed.LONG}], add_generation_prompt=True, enable_thinking=False)
print(f" -- ready: max_batch_size {gen.max_batch_size}, sparse head {'on' if gen.sparse_head else 'off'}, "
      f"prompt {ids.shape[-1]} tokens", flush=True)


def run(n):
    jobs = [Job(input_ids=ids, max_new_tokens=args.max_new, sampler=ArgmaxSampler(),
                stop_conditions=["<|im_end|>", tok.eos_token_id], identifier=i) for i in range(n)]
    t0 = time.perf_counter()
    for j in jobs:
        gen.enqueue(j)
    first, each = {}, {}
    while gen.num_remaining_jobs():
        for r in gen.iterate():
            i = r["identifier"]
            if i not in first and (r.get("text") or r.get("token_ids") is not None):
                first[i] = time.perf_counter() - t0
            if r.get("eos"):
                each[i] = {"new_tokens": int(r.get("new_tokens") or 0), "eos_reason": r.get("eos_reason"),
                           "end_s": round(time.perf_counter() - t0, 3), "first_s": round(first.get(i, 0), 3)}
    wall = time.perf_counter() - t0
    total = sum(e["new_tokens"] for e in each.values())
    out = {"n": n, "wall_s": round(wall, 3), "new_tokens": total, "agg_tok_s": round(total / wall, 2),
           "each": [each[i] for i in sorted(each)]}
    print(f" -- bsz {n}: {total} tokens in {wall:.1f} s = {total / wall:.1f} t/s", flush=True)
    return out


res = {"started": time.strftime("%F %T"), "flags": init_argv, "max_new": args.max_new,
       "sparse_head": gen.sparse_head is not None, "max_batch_size": gen.max_batch_size, "prompt_tokens": int(ids.shape[-1]),
       "warm": [run(1) for _ in range(args.warm)], "runs": [run(int(n)) for n in args.bsz.split(",")]}
res["finished"] = time.strftime("%F %T")
json.dump(res, open(args.out, "w"), indent=1)
