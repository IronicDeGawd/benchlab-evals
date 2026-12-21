# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Speech-to-text race on the Svarah clips. Arms:
  whisper  faster-whisper `base` with the defaults of a typical local setup (language auto-detect, Silero VAD on)
  lfm3     LFM3-Audio-2B on a llama-server (URL in env LFM3_URL), system prompt "Perform ASR." (auto language)
Usage: python -I run.py <whisper|lfm3> <gpu|cpu> [server pid]  -> results/<arm>-<where>.json"""
import base64, json, os, subprocess, sys, threading, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)                        # -I leaves the script folder off the path
from wer import errors
KEY = json.load(open(os.path.join(HERE, "data", "key.json")))


def mem_watch(where, pid, stop, box):
    while not stop.is_set():
        try:
            if where == "gpu":
                v = int(subprocess.run(["nvidia-smi", "-i", "1", "--query-gpu=memory.used",
                                        "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout)
            else:
                v = int(open("/proc/%s/status" % pid).read().split("VmRSS:")[1].split()[0]) // 1024
            box[0] = max(box[0], v)
        except (OSError, ValueError, IndexError):
            pass
        stop.wait(0.3)


def whisper_fn(where):
    from faster_whisper import WhisperModel
    m = WhisperModel("base", device="cuda" if where == "gpu" else "cpu",
                     compute_type="float16" if where == "gpu" else "int8", cpu_threads=8)

    def run(k):
        segs, _ = m.transcribe(k["wav"], vad_filter=True)
        return " ".join(s.text.strip() for s in segs)
    return run


def lfm3_fn(where):
    def run(k):
        b64 = base64.b64encode(open(k["wav"], "rb").read()).decode()
        body = {"temperature": 0, "max_tokens": 400, "cache_prompt": False,
                "messages": [{"role": "system", "content": "Perform ASR."},
                             {"role": "user", "content": [{"type": "input_audio",
                                                           "input_audio": {"data": b64, "format": "wav"}}]}]}
        r = urllib.request.Request(os.environ.get("LFM3_URL", "http://127.0.0.1:8080/v1/chat/completions"), json.dumps(body).encode(),
                                   {"Content-Type": "application/json"})
        return json.load(urllib.request.urlopen(r, timeout=600))["choices"][0]["message"].get("content") or ""
    return run


def main(arm, where, pid=None):
    pid = pid or os.getpid()
    fn = whisper_fn(where) if arm == "whisper" else lfm3_fn(where)
    fn(KEY[0])                                  # untimed warm-up: first-call setup lands on no one
    stop, peak = threading.Event(), [0]
    threading.Thread(target=mem_watch, args=(where, pid, stop, peak), daemon=True).start()
    rows, t_start = [], time.time()
    for k in KEY:
        t0 = time.time()
        try:
            hyp = fn(k)
        except Exception as ex:
            hyp = "ERROR %r" % ex
        dt = time.time() - t0
        e, n = errors(k["ref"], hyp)
        rows.append({"id": k["id"], "start": round(t0 - t_start, 3), "seconds": round(dt, 3), "audio_s": k["seconds"],
                     "ref": k["ref"], "hyp": hyp, "errors": e, "words": n})
        print("%s %.2fs wer %.0f%%  %s" % (k["id"], dt, 100 * e / max(n, 1), hyp[:70]), flush=True)
    stop.set()
    total = time.time() - t_start
    E, N = sum(r["errors"] for r in rows), sum(r["words"] for r in rows)
    out = {"arm": arm, "where": where, "wer": round(100 * E / N, 2), "errors": E, "words": N,
           "total_seconds": round(total, 1), "audio_seconds": round(sum(k["seconds"] for k in KEY), 1),
           "peak_mem_mib": peak[0], "perfect": sum(r["errors"] == 0 for r in rows), "rows": rows}
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results", "%s-%s.json" % (arm, where)), "w"), indent=1)
    print("%s %s: WER %.2f%% (%d/%d words), %d/60 perfect, %.1fs for %.0fs of audio, peak %d MiB" % (
        arm, where, out["wer"], E, N, out["perfect"], total, out["audio_seconds"], peak[0]))


main(sys.argv[1], sys.argv[2], *sys.argv[3:4])
