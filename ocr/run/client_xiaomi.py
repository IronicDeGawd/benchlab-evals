# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Xiaomi-OCR-0 whole-page client using the official prompts/post-processing from the cloned repo."""
import io, json, re, sys
sys.path.insert(0, os.environ.get("XIAOMI_REPO", "xiaomi-repo"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
from evaluation_pipeline.cropping import fit_image   # same as mcp_ocr_server._image_png
from postprocess.document import finalize_document   # repeated-tail cleanup, math delimiters, OTSL->HTML
from common import *

PORT = 8411
DOC_PROMPT = ("Extract all information from the main body of the document image and represent it in markdown format, "
              "ignoring headers and footers. Tables should be expressed in OTSL format, formulas in the document should "
              "be represented using LATEX format, and the parsing should be organized according to the reading order.")  # demo/server.py


def image_png(path):  # copy of mcp_ocr_server._image_png
    image = Image.open(path).convert("RGB")
    fit_image(image)
    out = io.BytesIO(); image.save(out, format="PNG"); return out.getvalue()


def schema_prompt(schema):  # mcp_ocr_server._schema_prompt body, schema dict passed (nested) instead of flat field list
    return ("Extract key information in the image\n\nPlease output the key information in JSON format according to the following schema:\n"
            + json.dumps(schema, ensure_ascii=False, indent=4))


def handler(page, warm):
    png = image_png(DOCS / page["file"])
    kie = page["task"] == "kie"
    prompt = schema_prompt(gt_schema(page["id"])) if kie else DOC_PROMPT
    payload = {"model": "xiaomi-ocr", "messages": [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": data_url(png, "image/png")}},
        {"type": "text", "text": prompt}]}],
        "max_tokens": MAX_TOKENS, "temperature": 0, "top_p": 0.8, "presence_penalty": 0.0, "repetition_penalty": 1.0,
        "chat_template_kwargs": {"enable_thinking": False}}
    d = post_json(f"http://127.0.0.1:{PORT}/v1/chat/completions", payload)
    ch = d["choices"][0]
    raw = (ch["message"]["content"] or "").strip()
    if kie:
        final = raw
    else:
        final = finalize_document(raw)
    return {"raw": raw, "final": final, "completion_tokens": d["usage"]["completion_tokens"], "finish_reason": ch.get("finish_reason")}

if __name__ == "__main__":
    run_pages("xiaomi", handler)
