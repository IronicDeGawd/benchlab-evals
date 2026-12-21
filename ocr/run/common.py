# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Shared helpers (stdlib only) for the three-way OCR benchmark."""
import base64, json, os, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# OCR_SET=hard switches to the second, harder page set (hard/docs -> hard/results).
_SET = ROOT / "hard" if os.environ.get("OCR_SET") == "hard" else ROOT
DOCS = _SET / "docs"
RESULTS = _SET / "results"
MANIFEST = json.loads((DOCS / "manifest.json").read_text())
MAX_TOKENS = 8192


def gt_schema(page_id):
    """Skeleton of the GT JSON: same keys/nesting, every leaf '' (arrays hold one skeleton object)."""
    def skel(v):
        if isinstance(v, dict):
            return {k: skel(x) for k, x in v.items()}
        if isinstance(v, list):
            return [skel(v[0])] if v else []
        return ""
    return skel(json.loads((DOCS / f"{page_id}.json").read_text()))


def post_json(url, payload, timeout=1800):
    req = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def data_url(raw, mime):
    return f"data:{mime};base64," + base64.b64encode(raw).decode()


def run_pages(model, handler, out_dir=None, warm=True):
    """handler(page, warmup:bool) -> dict(raw=str, final=str, completion_tokens=int|None, error=str|None).
    Times each call (wall). One discarded warm-up first (receipt page)."""
    out = Path(out_dir or RESULTS / model)
    out.mkdir(parents=True, exist_ok=True)
    if warm:
        try:
            handler(MANIFEST[0], True)
        except Exception as e:
            print("warm-up failed:", e, flush=True)
    meta = {}
    for page in MANIFEST:
        t0 = time.perf_counter()
        try:
            r = handler(page, False)
        except Exception as e:
            r = {"raw": "", "final": "", "completion_tokens": None, "error": repr(e)}
        dt = time.perf_counter() - t0
        pid = page["id"]
        (out / f"{pid}.raw.txt").write_text(r.get("raw") or "")
        (out / f"{pid}.final.txt").write_text(r.get("final") or "")
        meta[pid] = {"task": page["task"], "seconds": round(dt, 3), "completion_tokens": r.get("completion_tokens"),
                     "finish_reason": r.get("finish_reason"), "error": r.get("error"), "note": r.get("note")}
        print(pid, meta[pid], flush=True)
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
