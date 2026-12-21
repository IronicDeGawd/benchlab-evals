# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""stats.py <arm-dir>   -> <arm-dir>/stats.json
prefill_tok_s, decode_tok_s, ttft_s, tokens_in, tokens_out, calls, wall_s, peak_vram_mib per card, peak_ram_mib, plus
"source": where each number came from. Speeds are totals (total tokens / total time), never a mean of per-request rates.

Parsers (each returns None when its log has no matching lines):
  llama.cpp  server.log   "prompt eval time = X ms / N tokens", "eval time = X ms / N tokens"
  vLLM       server.log   "Avg prompt throughput: X tokens/s, Avg generation throughput: Y tokens/s" (10 s windows)
  Strata     server.log   "done: N tokens in S s", "reading the prompt: A of B tokens, S s so far"
  omp        run.jsonl    assistant message_end: usage, duration, ttft (what exl3 relies on: it has no speed log)
  dataset    meta.json    per-item seconds + completion_tokens (run-set.py / ocr-three-way)
  gpu.csv / vram.csv      peak VRAM per card, peak RAM
"""
import csv, json, os, re, sys

LLAMA_PROMPT = re.compile(r"prompt eval time\s*=\s*([\d.]+) ms /\s*(\d+) tokens")
LLAMA_EVAL = re.compile(r"(?<!prompt )eval time\s*=\s*([\d.]+) ms /\s*(\d+) (?:tokens|runs)")
VLLM = re.compile(r"Avg prompt throughput:\s*([\d.]+) tokens/s, Avg generation throughput:\s*([\d.]+) tokens/s")
STRATA_DONE = re.compile(r"\[strata\] done: (\d+) tokens in (\d+) s")
STRATA_READ = re.compile(r"\[strata\] reading the prompt: ([\d,]+) of ([\d,]+) tokens, (\d+) s so far")


def _rate(tokens, seconds):
    return round(tokens / seconds, 2) if seconds > 0 else None


def parse_llamacpp(text):
    pt = pm = et = em = n = 0
    for line in text.splitlines():
        m = LLAMA_PROMPT.search(line)
        if m:
            pm += float(m[1]); pt += int(m[2]); n += 1
            continue
        m = LLAMA_EVAL.search(line)
        if m:
            em += float(m[1]); et += int(m[2])
    if not n:
        return None
    return {"prefill_tok_s": _rate(pt, pm / 1000), "decode_tok_s": _rate(et, em / 1000),
            "tokens_in": pt, "tokens_out": et, "calls": n,
            "note": "llama.cpp slot timings: total tokens / total ms over %d requests (includes any cold first request)" % n}


def parse_vllm(text):
    rows = [(float(a), float(b)) for a, b in VLLM.findall(text)]
    if not rows:
        return None
    pa = [a for a, _ in rows if a > 0]
    ga = [b for _, b in rows if b > 0]
    return {"prefill_tok_s": round(sum(pa) / len(pa), 2) if pa else None,
            "decode_tok_s": round(sum(ga) / len(ga), 2) if ga else None,
            "note": "vLLM 10 s windows: mean over windows with activity (%d prompt, %d generation); a window only "
                    "partly busy pulls it down, so this is a floor" % (len(pa), len(ga))}


def parse_strata(text):
    tok = sec = n = 0
    for m in STRATA_DONE.finditer(text):
        tok += int(m[1]); sec += int(m[2]); n += 1
    # "A of B tokens, S s so far": A counts tokens already in the KV cache, so a warm prompt shows A near B after 1 s.
    # Use the slope inside prompts that print several progress lines (cold reads): (last A - first A) / (last S - first S).
    groups, cur = [], None
    for m in STRATA_READ.finditer(text):
        a, b, s = int(m[1].replace(",", "")), int(m[2].replace(",", "")), int(m[3])
        if cur and cur["b"] == b and a >= cur["last"][0]:
            cur["last"] = (a, s)
        else:
            cur = {"b": b, "first": (a, s), "last": (a, s)}
            groups.append(cur)
    cold = [g for g in groups if g["last"][1] - g["first"][1] >= 4]
    pt = sum(g["last"][0] - g["first"][0] for g in cold)
    ps = sum(g["last"][1] - g["first"][1] for g in cold)
    reads = cold
    if not n and not reads:
        return None
    return {"prefill_tok_s": _rate(pt, ps) if reads else None,
            "decode_tok_s": _rate(tok, sec) if n else None,
            "tokens_out": tok if n else None, "calls": n or None,
            "note": "Strata reply lines: decode = sum tokens / sum seconds over %d replies (whole seconds); prefill = "
                    "slope of the progress lines inside %d cold prompts (whole seconds, approximate; warm prompts excluded)" % (n, len(reads))}


def parse_omp(path):
    rows, first_ts, last_ts = [], None, None
    with open(path, errors="replace") as f:
        for line in f:
            if not line.startswith('{"type":"message_end"'):
                continue
            try:
                m = json.loads(line)["message"]
            except (ValueError, KeyError):
                continue
            if m.get("role") != "assistant" or not m.get("usage") or m.get("duration") is None:
                continue
            u = m["usage"]
            rows.append((u.get("input", 0), u.get("cacheRead", 0), u.get("output", 0), m["duration"], m.get("ttft") or 0))
            first_ts = first_ts or m.get("timestamp")
            last_ts = m.get("completedAt") or last_ts
    if not rows:
        return None
    tin = sum(r[0] for r in rows); cache = sum(r[1] for r in rows); out = sum(r[2] for r in rows)
    gen_s = sum(r[3] - r[4] for r in rows) / 1000
    ttft_s = sum(r[4] for r in rows) / 1000
    return {"decode_tok_s": _rate(out, gen_s), "prefill_tok_s": _rate(tin, ttft_s),
            "ttft_s": round(rows[0][4] / 1000, 2), "ttft_mean_s": round(ttft_s / len(rows), 2),
            "tokens_in": tin, "tokens_cached": cache, "tokens_out": out,
            "calls": len(rows), "wall_s": round((last_ts - first_ts) / 1000, 2) if first_ts and last_ts else None,
            "note": "omp message_end: decode = output tokens / (duration - ttft) summed over %d calls; prefill = uncached "
                    "input tokens / ttft summed (an estimate: ttft also holds queueing and the first token)" % len(rows)}


def parse_meta(path):
    with open(path) as f:
        meta = json.load(f)
    if not isinstance(meta, dict) or not meta or not all(isinstance(v, dict) and "seconds" in v for v in meta.values()):
        return None
    toks = [v.get("completion_tokens") for v in meta.values() if v.get("completion_tokens") is not None]
    wall = sum(v["seconds"] for v in meta.values())
    out = {"calls": len(meta), "wall_s": round(wall, 2), "tokens_out": sum(toks) if toks else None,
           "note": "dataset meta.json: wall = sum of per-item seconds"}
    if toks:
        out["decode_tok_s"] = _rate(sum(toks), wall)
        out["note"] += "; decode here is tokens out / wall including prefill, a floor"
    return out


def parse_gpu_csv(path):
    peaks, ram = {}, 0
    with open(path) as f:
        for r in csv.DictReader(f):
            try:
                key = "%s %s" % (r["gpu"], r["name"])
                peaks[key] = max(peaks.get(key, 0), int(float(r["mem_used_mib"])))
                ram = max(ram, int(float(r["ram_used_mib"])))
            except (KeyError, ValueError, TypeError):
                continue
    return peaks, ram


def parse_vram_csv(path):
    vals = []
    with open(path) as f:
        for r in csv.reader(f):
            try:
                vals.append(float(r[1]))
            except (IndexError, ValueError):
                pass
    return int(max(vals)) if vals else None


def read_wall(arm):
    p = os.path.join(arm, "time.txt")
    if os.path.isfile(p):
        with open(p) as f:
            m = re.search(r"([\d.]+) s wall", f.read())
        if m:
            return float(m[1])
    return None


def stats(arm):
    j = lambda n: os.path.join(arm, n)
    src, out = {}, {}
    cands = {}      # field -> [(source, value)] in priority order
    add = lambda field, source, value: value is not None and cands.setdefault(field, []).append((source, value))

    log = None
    if os.path.isfile(j("server.log")):
        with open(j("server.log"), errors="replace") as f:
            text = f.read()
        for name, fn in (("llama.cpp server.log", parse_llamacpp), ("vLLM server.log", parse_vllm),
                         ("Strata server.log", parse_strata)):
            log = fn(text)
            if log:
                log["source"] = name
                break
    omp = parse_omp(j("run.jsonl")) if os.path.isfile(j("run.jsonl")) else None
    meta = None
    if os.path.isfile(j("meta.json")):
        try:
            meta = parse_meta(j("meta.json"))
        except ValueError:
            meta = None

    notes = {}
    for label, d in (("server_log", log), ("omp", omp), ("meta", meta)):
        if not d:
            continue
        s = d.get("source") or {"omp": "omp run.jsonl", "meta": "meta.json"}[label]
        for field in ("prefill_tok_s", "decode_tok_s", "ttft_s", "ttft_mean_s", "tokens_in", "tokens_out", "calls", "wall_s"):
            add(field, s, d.get(field))
        notes[s] = d["note"]
    wall = read_wall(arm)
    if wall is not None:
        cands.setdefault("wall_s", []).insert(0, ("time.txt", wall))
    # speeds prefer the server's own log; counts, ttft and wall prefer omp (it sees every call)
    order = {"prefill_tok_s": ("server", "omp", "meta"), "decode_tok_s": ("server", "omp", "meta")}
    for field in ("prefill_tok_s", "decode_tok_s", "ttft_s", "ttft_mean_s", "tokens_in", "tokens_out", "calls", "wall_s"):
        c = cands.get(field)
        if not c:
            out[field], src[field] = None, None
            continue
        if field in order:
            c = sorted(c, key=lambda x: 0 if "server.log" in x[0] else 1)
        elif field in ("tokens_in", "tokens_out", "calls", "ttft_s", "ttft_mean_s"):
            c = sorted(c, key=lambda x: 0 if x[0] == "omp run.jsonl" else 1)
        out[field], src[field] = c[0][1], c[0][0]

    peak = {}
    if os.path.isfile(j("gpu.csv")):
        peak, ram = parse_gpu_csv(j("gpu.csv"))
        out["peak_ram_mib"] = ram or None
        src["peak_ram_mib"] = "gpu.csv (system RAM in use, not per process)"
        src["peak_vram_mib"] = "gpu.csv"
    elif os.path.isfile(j("vram.csv")):
        v = parse_vram_csv(j("vram.csv"))
        peak = {"card": v} if v is not None else {}
        out["peak_ram_mib"] = None
        src["peak_ram_mib"] = None
        src["peak_vram_mib"] = "vram.csv (single card)"
    else:
        out["peak_ram_mib"] = None
        src["peak_ram_mib"] = src["peak_vram_mib"] = None
    out["peak_vram_mib"] = peak
    out["source"] = src
    out["source_notes"] = notes
    # also keep the omp numbers beside a server-log decode so a reader can see both
    if log and omp and omp.get("decode_tok_s"):
        out["decode_tok_s_omp"] = omp["decode_tok_s"]
    ordered = {k: out[k] for k in ("prefill_tok_s", "decode_tok_s", "ttft_s", "ttft_mean_s", "tokens_in", "tokens_out",
                                    "calls", "wall_s", "peak_vram_mib", "peak_ram_mib") if k in out}
    ordered.update({k: v for k, v in out.items() if k not in ordered})
    with open(j("stats.json"), "w") as f:
        json.dump(ordered, f, indent=2)
    return ordered


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: stats.py <arm-dir>")
    s = stats(sys.argv[1])
    print(json.dumps({k: v for k, v in s.items() if k not in ("source", "source_notes")}))
