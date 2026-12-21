# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Run the quick quality set (tasks.py) against one OpenAI-compatible server and score every answer.
  run_quality.py <port> <label> <out.jsonl> ['<extra json>'] [--only coding,logic,needle]
Each coding and logic task is asked 3 times with seeds 1..3 (prompt cache off); each planted-fact prompt 3 times
(seeds 1..3, cache on, so the long prompt is read once). Thinking is off; the models may reason in the visible answer.
Model code runs in a child Python (-I, own temp dir, no network when `unshare` allows it, 20 s, 2 GB)."""
import json, os, re, resource, shutil, subprocess, sys, tempfile, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
tasks = __import__(os.environ.get("QSET_MODULE", "tasks"))  # QSET_MODULE=tasks_hard: the harder set (2026-11-30)

SEEDS = tuple(int(s) for s in os.environ.get("QSET_SEEDS", "1,2,3").split(","))  # QSET_SEEDS=4,5,6: a repeat run (2026-12-06)
SAMPLING = {"temperature": 0.6, "top_p": 0.95}
UNSHARE = ["unshare", "-rn"] if shutil.which("unshare") and subprocess.run(
    ["unshare", "-rn", "true"], capture_output=True).returncode == 0 else []


def extract_code(text):
    """The last ```python block (or the last ``` block), else the whole text."""
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", text or "", re.S)
    return blocks[-1] if blocks else (text or "")


def run_tests(code, tests):
    """(passed, short reason). The candidate and the hidden tests run together in a restricted child process."""
    d = tempfile.mkdtemp(prefix="qset-")
    try:
        with open(os.path.join(d, "t.py"), "w") as f:
            f.write(code + "\n\n" + tests + "\nprint('ALL_OK')\n")

        def limits():
            resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
            resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
        try:
            p = subprocess.run(UNSHARE + [sys.executable, "-I", "t.py"], cwd=d, capture_output=True, text=True,
                               timeout=30, preexec_fn=limits, env={"PATH": "/usr/bin:/bin"})
        except subprocess.TimeoutExpired:
            return False, "timeout"
        if p.returncode == 0 and p.stdout.strip().endswith("ALL_OK"):
            return True, "ok"
        err = (p.stderr.strip().splitlines() or ["no output"])[-1]
        return False, err[:160]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def norm(s):
    return re.sub(r"[\s,*`'\"]", "", (s or "").lower()).rstrip(".")


def final_answer(text):
    """What follows the last 'ANSWER:' in the reply, or None."""
    parts = re.split(r"ANSWER\s*:", text or "", flags=re.I)   # split, so "ANSWER: 5ANSWER: 5" on one line gives "5"
    return (parts[-1].strip().splitlines() or [""])[0].strip() if len(parts) > 1 else None


def score_logic(text, accepted):
    a = final_answer(text)
    return (a is not None and norm(a) in [norm(x) for x in accepted]), (a if a is not None else "no ANSWER line")[:60]


def ask_bedrock(prompt, max_tokens, extra):
    """QSET_BACKEND=bedrock (Ergo duel, 2026-12-02): one Converse call through the AWS CLI (no boto3 here).
    extra: {"model": <Bedrock model or inference profile id>, "reasoning_effort": ...}; AWS_PROFILE picks the account.
    No temperature / top_p: Ergo refuses them; the reasoning is returned redacted but counted in outputTokens."""
    req = {"modelId": extra["model"], "messages": [{"role": "user", "content": [{"text": prompt}]}],
           "inferenceConfig": {"maxTokens": max_tokens}}
    if extra.get("reasoning_effort"):
        req["additionalModelRequestFields"] = {"reasoning_effort": extra["reasoning_effort"]}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(req, f)
    try:
        p = subprocess.run(["aws", "bedrock-runtime", "converse", "--region", os.environ.get("AWS_REGION", "us-east-1"),
                            "--cli-input-json", "file://" + f.name, "--output", "json",
                            "--cli-read-timeout", "3600"], capture_output=True, text=True, timeout=3700)
    finally:
        os.unlink(f.name)
    if p.returncode:
        raise RuntimeError(p.stderr.strip()[:300])
    r = json.loads(p.stdout)
    blocks = r["output"]["message"]["content"]
    u = r.get("usage", {})
    return {"text": "".join(b.get("text", "") for b in blocks),
            "finish": {"end_turn": "stop", "max_tokens": "length"}.get(r.get("stopReason"), r.get("stopReason")),
            "reasoning_chars": sum(len(json.dumps(b["reasoningContent"])) for b in blocks if "reasoningContent" in b),
            "prompt_tokens": (u.get("inputTokens") or 0) + (u.get("cacheReadInputTokens") or 0)
                             + (u.get("cacheWriteInputTokens") or 0),
            "cached_tokens": u.get("cacheReadInputTokens"), "completion_tokens": u.get("outputTokens")}


def ask(url, prompt, max_tokens, seed, extra, cache):
    # QSET_BACKEND (Ergo duel, 2026-12-02): unset = the local server as before; "openrouter" = an API (url is the full
    # chat/completions URL, key in QSET_API_KEY, no seed / cache_prompt / sampling fields: each model's own defaults);
    # "bedrock" = Amazon Bedrock Converse (ask_bedrock).
    backend = os.environ.get("QSET_BACKEND", "")
    t0 = time.time()
    try:
        if backend == "bedrock":
            return {**ask_bedrock(prompt, max_tokens, extra), "wall_s": round(time.time() - t0, 1)}
        if backend == "openrouter":
            body = {"messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens, "usage": {"include": True},
                    **extra}
            headers = {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["QSET_API_KEY"]}
        else:
            body = {"messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens, "seed": seed,
                    "cache_prompt": cache, **SAMPLING, **extra}
            headers = {"Content-Type": "application/json"}
        req = urllib.request.Request(url, json.dumps(body).encode(), headers)
        d = json.loads(urllib.request.urlopen(req, timeout=3600).read())
        msg, u = d["choices"][0]["message"], d.get("usage", {})
        return {"text": msg.get("content") or "", "finish": d["choices"][0].get("finish_reason"),
                "reasoning_chars": len(msg.get("reasoning_content") or msg.get("reasoning") or ""),
                "prompt_tokens": u.get("prompt_tokens"), "completion_tokens": u.get("completion_tokens"),
                "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens"), "cost": u.get("cost"),
                "wall_s": round(time.time() - t0, 1)}
    except Exception as e:
        return {"text": "", "error": repr(e)[:300], "wall_s": round(time.time() - t0, 1)}


def main():
    port, label, out = sys.argv[1:4]
    rest = sys.argv[4:]
    only = set(rest[rest.index("--only") + 1].split(",")) if "--only" in rest else {"coding", "logic", "needle"}
    extra = json.loads(rest[0]) if rest and not rest[0].startswith("--") else {}
    # a full URL instead of a port: an API endpoint (QSET_BACKEND=openrouter)
    url = port if port.startswith("http") else f"http://127.0.0.1:{port}/v1/chat/completions"

    def record(kind, tid, seed, r, ok, note):
        row = {"label": label, "kind": kind, "task": tid, "seed": seed, "pass": bool(ok), "note": note,
               **{k: r.get(k) for k in ("finish", "prompt_tokens", "completion_tokens", "reasoning_chars", "wall_s",
                                        "error", "cached_tokens", "cost")},
               "answer": r["text"]}
        with open(out, "a") as f:
            f.write(json.dumps(row) + "\n")
        print(f"  {kind:6} {tid:22} seed {seed}: {'PASS' if ok else 'FAIL'}  {note}"[:150], flush=True)

    if "coding" in only:
        code_pick = set(filter(None, os.environ.get("QSET_CODE_TASKS", "").split(",")))  # resume: only these ids (2026-12-20)
        for tid, prompt, _ref, tests in tasks.CODING:
            if code_pick and tid not in code_pick:
                continue
            for s in SEEDS:
                # QSET_CODE_MAX / QSET_NEEDLE_MAX: more room when thinking is on (it is counted in max_tokens)
                # QSET_CODE_MAX_TASKS="id=tokens,...": its own room for a task that needs more (2026-12-20)
                per = dict(x.split("=") for x in filter(None, os.environ.get("QSET_CODE_MAX_TASKS", "").split(",")))
                r = ask(url, tasks.CODE_RULES + prompt, int(per.get(tid, os.environ.get("QSET_CODE_MAX", "1500"))), s, extra, False)
                ok, note = (False, r["error"]) if r.get("error") else run_tests(extract_code(r["text"]), tests)
                record("coding", tid, s, r, ok, note)
    if "logic" in only:
        # QSET_LOGIC_MAX / QSET_LOGIC_TASKS: a second pass with more room, for tasks where a model ran out at 700 tokens
        room = int(os.environ.get("QSET_LOGIC_MAX", "700"))
        pick = set(filter(None, os.environ.get("QSET_LOGIC_TASKS", "").split(",")))
        for tid, q, accepted in tasks.LOGIC:
            if pick and tid not in pick:
                continue
            for s in SEEDS:
                r = ask(url, tasks.LOGIC_RULES + q, room, s, extra, False)
                ok, note = (False, r["error"]) if r.get("error") else score_logic(r["text"], accepted)
                record("logic", tid, s, r, ok, note)
    if "needle" in only:
        for tid, depth, pos in tasks.NEEDLES:
            p = tasks.needle_prompt(depth, pos)
            for s in SEEDS:
                r = ask(url, p, int(os.environ.get("QSET_NEEDLE_MAX", "60")), s, extra, True)
                ok, note = (False, r["error"]) if r.get("error") else score_logic(r["text"], [tasks.GATES["east"]])
                record("needle", tid, s, r, ok, note)


if __name__ == "__main__":
    main()
