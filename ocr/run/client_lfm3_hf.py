# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""LFM3-VL-2B via Liquid's own Transformers code (reference implementation), same prompts and sampling as client_lfm3.py.
Run with a Python venv that has transformers>=5.21, on one GPU:
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=<gpu idx> HF_HUB_CACHE=<hf cache dir> HF_HUB_OFFLINE=1 \
  OCR_SET=hard python run/client_lfm3_hf.py
"""
import json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor
from common import DOCS, RESULTS, run_pages
from client_lfm3 import PROMPTS, kie_prompt

MODEL = "LiquidAI/LFM3-VL-2B"
processor = AutoProcessor.from_pretrained(MODEL, trust_remote_code=True)
model = AutoModelForImageTextToText.from_pretrained(MODEL, trust_remote_code=True, dtype=torch.bfloat16, device_map="cuda:0")
prompt_tokens = {}


def handler(page, warm):
    prompt = kie_prompt(page["id"]) if page["task"] == "kie" else PROMPTS[page["task"]]
    image = Image.open(DOCS / page["file"])
    msgs = [{"role": "user", "content": [{"type": "image", "image": image}, {"type": "text", "text": prompt}]}]
    inputs = processor.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True, return_dict=True,
                                           return_tensors="pt", enable_thinking=False).to(model.device)
    n_in = inputs["input_ids"].shape[1]
    with torch.inference_mode():
        out = model.generate(**inputs, do_sample=True, temperature=0.1, top_p=1.0, top_k=50, min_p=0.0,
                             repetition_penalty=1.1, max_new_tokens=8192)
    gen = out[0, n_in:]
    raw = processor.decode(gen, skip_special_tokens=True).strip()
    if not warm:
        prompt_tokens[page["id"]] = n_in
    finish = "length" if len(gen) >= 8192 else "stop"
    return {"raw": raw, "final": raw, "completion_tokens": int(len(gen)), "finish_reason": finish}


if __name__ == "__main__":
    run_pages("lfm3-hf", handler)
    (RESULTS / "lfm3-hf" / "prompt_tokens.json").write_text(json.dumps(prompt_tokens, indent=2))
    print("peak VRAM GiB", round(torch.cuda.max_memory_allocated() / 2**30, 2))
