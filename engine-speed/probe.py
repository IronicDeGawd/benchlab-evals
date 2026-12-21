# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Speed probes against a llama-server on 127.0.0.1.
  probe.py ctx  <port> <label> <out.jsonl> <depth,depth,...>   decode + prefill speed at prompt depths (chat prompt)
  probe.py code <port> <label> <out.jsonl>                     decode speed on three coding prompts (new / edit / deep edit)
Each prompt is sent 3 times: the first pays the prefill, the next two reuse the server's prompt cache (decode only).
"""
import json, os, sys, time, urllib.request
from pathlib import Path

mode, port, label, out = sys.argv[1:5]
URL = f"http://127.0.0.1:{port}/v1/chat/completions"
DUELS = Path(os.environ.get("PROBE_SRC_DIR", "."))
SRC = ["signal-towers/engine.py", "signal-towers/match.py", "signal-towers/duel.py", "signal-towers/test_engine.py",
       "bench-kit/stats.py", "bench-kit/kitlib.py", "bench-kit/run-set.py", "orbit-courier/fable_relay.py",
       "orbit-courier/oc_check.py"]


def ask(prompt, max_tokens):
    # PROBE_EXTRA: per-request settings an engine cannot take as server flags (Strata: thinking off, sampling), as JSON
    body = {"messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens, "cache_prompt": True,
            **json.loads(os.environ.get("PROBE_EXTRA", "{}"))}
    t0 = time.time()
    try:
        req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
        d = json.loads(urllib.request.urlopen(req, timeout=3600).read())
    except Exception as e:
        return {"error": repr(e)[:300]}
    t, u = d.get("timings", {}), d.get("usage", {})
    return {"prompt_tokens": u.get("prompt_tokens"), "completion_tokens": u.get("completion_tokens"),
            "prefill_tok_s": round(t.get("prompt_per_second", 0), 1), "prefill_n": t.get("prompt_n"),
            "decode_tok_s": round(t.get("predicted_per_second", 0), 2),
            "draft_n": t.get("draft_n"), "draft_n_accepted": t.get("draft_n_accepted"),
            "wall_s": round(time.time() - t0, 1)}


def run(name, prompt, max_tokens):
    for i in range(3):
        r = {"label": label, "mode": mode, "prompt": name, "sample": i + 1, **ask(prompt, max_tokens)}
        with open(out, "a") as f:
            f.write(json.dumps(r) + "\n")
        print("   ", json.dumps(r), flush=True)


ask("Say hello.", 16)  # warm-up
if mode == "ctx":
    for n in [int(x) for x in sys.argv[5].split(",")]:
        filler = "".join(f"Note {i}: the temple log for day {i} records {i*7%97} visitors, {i*3%11} lanterns lit and "
                         f"light rain.\n" for i in range(n // 24))
        run(f"depth~{n}", filler + "\nIn about 200 words, describe a five-storey Japanese pagoda.", 300)
else:
    engine = (DUELS / "signal-towers/engine.py").read_text()
    files = "".join(f"\n### FILE: {p}\n```python\n{(DUELS / p).read_text()}\n```\n" for p in SRC)
    page = (Path(os.environ.get("PROBE_PAGE", "index.html"))).read_text()
    run("new", "Write a Python module `ttl_lru.py`: an LRU cache class with a per-entry time-to-live, a `get`, a `put`, "
               "a `stats()` method, and a `unittest` test class covering eviction order and expiry. Code only.", 700)
    run("edit", f"Here is `engine.py`:\n```python\n{engine}\n```\nReturn the complete file with exactly one change: "
                "every function and method gets a one-line docstring if it has none. Output only the file.", 900)
    run("deep-edit", f"Project files:\n{files}\n### FILE: index.html\n```html\n{page}\n```\n\nIn `signal-towers/engine.py`, "
                     "return the complete file with exactly one change: every function and method gets a one-line "
                     "docstring if it has none. Output only the file.", 900)
