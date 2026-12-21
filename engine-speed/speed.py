#!/usr/bin/env python3
# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Engine speed test against an OpenAI-compatible endpoint (same prompts for every engine).
Thinking off, temperature 0, streamed, usage from the final chunk.
  short:   3 answers, max 512 tokens each, one at a time
  long:    one ~3K-token page, max 4000 tokens
  prefill: 12K / 38K / 60K-token prompts (unique nonce each, so no prefix cache), max 16 tokens; TTFT = read time
  users:   1 / 8 / 64 requests at once, max 256 tokens each; total tok/s = all output tokens / wall
usage: speed.py <base_url> <model> <out.json>"""
import glob
import json
import sys
import threading
import time
import urllib.request
import uuid

BASE, MODEL, OUT = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]

SHORT = [
    "Explain how a hash map handles collisions, in about 250 words.",
    "Describe the water cycle for a ten-year-old, in about 250 words.",
    "Compare TCP and UDP and say when to use each, in about 250 words.",
]
LONG = ("Write a complete single-file HTML page for a small bakery: a header with a logo and navigation, a hero section, "
        "a menu grid of 12 items with names, prices and descriptions, an about section, opening hours as a table, a "
        "contact form, and a footer. Include all CSS inline in a <style> tag. Output only the HTML.")
USERS = [f"Write a short story of about 200 words about a lighthouse keeper who finds object number {i}." for i in range(64)]


def corpus():
    text = ""
    for f in sorted(glob.glob("/usr/lib/python3.14/*.py")):
        text += open(f, encoding="utf-8", errors="ignore").read()
        if len(text) > 400_000:
            break
    return text


def chat(prompt, max_tokens):
    body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens,
            "temperature": 0, "stream": True, "stream_options": {"include_usage": True},
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(BASE + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer x"})
    t0 = time.time()
    ttft, usage, chars, reasoning = None, None, 0, 0
    with urllib.request.urlopen(req, timeout=3600) as r:
        for raw in r:
            line = raw.decode("utf-8", "ignore").strip()
            if not line.startswith("data:") or line == "data: [DONE]":
                continue
            d = json.loads(line[5:])
            if d.get("usage"):
                usage = d["usage"]
            for c in d.get("choices") or []:
                delta = c.get("delta") or {}
                txt = delta.get("content") or ""
                rc = delta.get("reasoning_content") or delta.get("reasoning") or ""
                if (txt or rc) and ttft is None:
                    ttft = time.time() - t0
                chars += len(txt)
                reasoning += len(rc)
    t1 = time.time()
    out = (usage or {}).get("completion_tokens")
    inp = (usage or {}).get("prompt_tokens")
    dec = out / (t1 - t0 - ttft) if out and ttft is not None and out > 1 else None
    return {"wall_s": round(t1 - t0, 3), "ttft_s": round(ttft, 3) if ttft else None, "prompt_tokens": inp,
            "completion_tokens": out, "decode_tok_s": round(dec, 1) if dec else None, "content_chars": chars,
            "reasoning_chars": reasoning}


def users(n):
    res = [None] * n
    def run(i):
        try:
            res[i] = chat(USERS[i], 256)
        except Exception as e:  # noqa: BLE001 - record and keep the other users going
            res[i] = {"error": str(e)}
    t0 = time.time()
    th = [threading.Thread(target=run, args=(i,)) for i in range(n)]
    for t in th:
        t.start()
    for t in th:
        t.join()
    wall = time.time() - t0
    ok = [r for r in res if r and "error" not in r]
    toks = sum(r["completion_tokens"] or 0 for r in ok)
    return {"n": n, "ok": len(ok), "errors": [r["error"] for r in res if r and "error" in r][:3],
            "wall_s": round(wall, 2), "output_tokens": toks, "total_tok_s": round(toks / wall, 1),
            "mean_ttft_s": round(sum(r["ttft_s"] or 0 for r in ok) / max(len(ok), 1), 2),
            "mean_per_user_tok_s": round(sum(r["decode_tok_s"] or 0 for r in ok) / max(len(ok), 1), 1)}


def main():
    res = {"base": BASE, "model": MODEL, "started": time.strftime("%F %T")}
    chat("Say hi.", 8)  # warm-up
    res["short"] = [chat(p, 512) for p in SHORT]
    res["long"] = chat(LONG, 4000)
    text = corpus()
    res["prefill"] = []
    for target in (12_000, 38_000, 60_000):
        chunk = text[: int(target * 3.2)]  # ~3.2 chars per token for Python source on this tokenizer; real count below
        prompt = f"[{uuid.uuid4()}]\n{chunk}\n\nIn one sentence, what is the first function defined above?"
        res["prefill"].append(chat(prompt, 16))
        p = res["prefill"][-1]
        p["prefill_tok_s"] = round(p["prompt_tokens"] / p["ttft_s"], 1) if p.get("prompt_tokens") and p.get("ttft_s") else None
    res["users"] = [users(n) for n in (1, 8, 64)]
    res["finished"] = time.strftime("%F %T")
    json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps({"short_dec": [s["decode_tok_s"] for s in res["short"]], "long_dec": res["long"]["decode_tok_s"],
                      "prefill": [(p["prompt_tokens"], p["ttft_s"], p["prefill_tok_s"]) for p in res["prefill"]],
                      "users": [(u["n"], u["ok"], u["total_tok_s"]) for u in res["users"]]}))


if __name__ == "__main__":
    main()
