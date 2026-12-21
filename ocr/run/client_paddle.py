# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""PaddleOCR-VL-1.6 via the official PaddleOCR pipeline (layout detection on CPU + VLM on the vLLM server).
KIE is not supported by PaddleOCR-VL: the page is still parsed (for timing), but scored n/a."""
import re, sys, urllib.request, os
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from paddleocr import PaddleOCRVL

PORT = 8412
pipeline = PaddleOCRVL(pipeline_version="v1.6", vl_rec_backend="vllm-server",
                       vl_rec_server_url=f"http://127.0.0.1:{PORT}/v1", vl_rec_api_model_name="PaddleOCR-VL-1.6-0.9B")


def gen_tokens():
    txt = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/metrics", timeout=10).read().decode()
    return sum(float(m.group(1)) for m in re.finditer(r"^vllm:generation_tokens_total\{[^}]*\}\s+([0-9.e+]+)", txt, re.M))


def handler(page, warm):
    t0 = gen_tokens()
    out = pipeline.predict(str(DOCS / page["file"]))
    mds = [r.markdown["markdown_texts"] for r in out]
    md = "\n\n".join(mds).strip()
    return {"raw": md, "final": md, "completion_tokens": int(gen_tokens() - t0),
            "note": "KIE not supported; page parsed only" if page["task"] == "kie" else None}

if __name__ == "__main__":
    run_pages("paddle", handler)
