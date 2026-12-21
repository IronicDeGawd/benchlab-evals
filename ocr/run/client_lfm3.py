# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""LFM3-VL-2B via llama.cpp server (OpenAI chat endpoint), plain per-task prompts."""
import json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

PORT = 8413
PROMPTS = {
 "parse": "Transcribe all the text in this image as markdown, in natural reading order (finish one column before starting the next). Keep line breaks and mark headings with #. Output only the transcription.",
 "table": "Convert the table in this image to HTML. Use <table>, <thead>, <tbody>, <tr>, <th> and <td>, with rowspan and colspan for merged cells. Output only the HTML table.",
 "formula": "Transcribe this document as markdown. Write display equations as $$ ... $$ blocks in LaTeX, including the equation number as \\tag{n}, and inline math as $...$. Output only the markdown.",
}

def kie_prompt(pid):
    return ("Extract the key information from this document image and output it as JSON using exactly this schema "
            "(keep the keys and nesting, fill each \"\" with the value from the image; use true/false for checkboxes). "
            "Output only the JSON.\n\n" + json.dumps(gt_schema(pid), indent=2))

def handler(page, warm):
    prompt = kie_prompt(page["id"]) if page["task"] == "kie" else PROMPTS[page["task"]]
    f = DOCS / page["file"]
    mime = "image/jpeg" if f.suffix == ".jpg" else "image/png"
    payload = {"model": "lfm3", "messages": [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": data_url(f.read_bytes(), mime)}},
        {"type": "text", "text": prompt}]}],
        "max_tokens": MAX_TOKENS, "temperature": 0.1, "top_k": 50, "repetition_penalty": 1.1, "repeat_penalty": 1.1,
        "chat_template_kwargs": {"enable_thinking": False}}
    d = post_json(f"http://127.0.0.1:{PORT}/v1/chat/completions", payload)
    ch = d["choices"][0]
    raw = (ch["message"]["content"] or "").strip()
    return {"raw": raw, "final": raw, "completion_tokens": d["usage"]["completion_tokens"], "finish_reason": ch.get("finish_reason")}

if __name__ == "__main__":
    run_pages("lfm3", handler)
