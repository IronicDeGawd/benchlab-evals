# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Run one model over one decision set. Usage (5060 Ti, transformers>=5.21 venv):
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 HF_HUB_CACHE=<hf cache dir> HF_HUB_OFFLINE=1 \
  python3 -I run.py <model-key> <set> [limit]
Decision models (d1-2B, d1-Omni-2B): one system_one call per picture with all its questions (their design).
Chat models (Qwen3.5-2B, InternVL3.5-2B): one call per question, greedy decoding, thinking off, the options listed
in the prompt; the reply is matched to an option. Writes results/<model>/<set>.jsonl."""
import json, os, re, sys, time
import torch
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = {"d1-2b": "LiquidAI/d1-2B", "d1-omni-2b": "LiquidAI/d1-Omni-2B",
          "qwen3.5-2b": "Qwen/Qwen3.5-2B", "internvl3.5-2b": "OpenGVLab/InternVL3_5-2B-HF"}
key, setname = sys.argv[1], sys.argv[2]
lim = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
items = json.load(open(os.path.join(HERE, "data", setname, "manifest.json")))[:lim]
decision = key.startswith("d1")

if decision:
    from transformers import AutoModel
    model = AutoModel.from_pretrained(MODELS[key], trust_remote_code=True, dtype=torch.bfloat16).to("cuda").eval()
else:
    from transformers import AutoModelForImageTextToText, AutoProcessor
    proc = AutoProcessor.from_pretrained(MODELS[key])
    model = AutoModelForImageTextToText.from_pretrained(MODELS[key], dtype=torch.bfloat16).to("cuda").eval()


def prompt_for(q):
    if q["type"] == "noul":
        return q["instructions"] + "\nAnswer with only yes or no."
    opts = list(q["criteria"])
    return q["instructions"] + "\nOptions: " + "; ".join(opts) + "\nAnswer with only one option, exactly as written."


def parse(q, text):
    t = text.strip().lower()
    if q["type"] == "noul":
        m = re.search(r"\b(yes|no|true|false)\b", t)
        return None if not m else m.group(1) in ("yes", "true")
    hits = [o for o in sorted(q["criteria"], key=len, reverse=True) if o.lower() in t]
    return hits[0] if hits else None


def ask_chat(image, q):
    msgs = [{"role": "user", "content": [{"type": "image", "image": image}, {"type": "text", "text": prompt_for(q)}]}]
    kw = {"enable_thinking": False} if key.startswith("qwen") else {}
    inputs = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True, return_dict=True,
                                      return_tensors="pt", **kw).to(model.device)
    with torch.inference_mode():
        out = model.generate(**inputs, do_sample=False, max_new_tokens=24)
    return proc.decode(out[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True)


def run_item(it):
    image = Image.open(os.path.join(HERE, "data", setname, it["image"])).convert("RGB")
    ans, per_q = {}, {}
    if decision:
        # Inspect: the "what kind of defect" question exists only on defective parts, so asking it in the same pass
        # would tell the model the part is broken. There every question gets its own call.
        groups = [{n: q} for n, q in it["questions"].items()] if setname == "inspect" else [it["questions"]]
        t0, answers = time.time(), {}
        for g in groups:
            with torch.inference_mode():
                answers.update(model.system_one(None, g, media=[image])["answers"])
        torch.cuda.synchronize()
        dt = time.time() - t0
        for name, q in it["questions"].items():
            a = answers[name]
            if q["type"] == "noul":
                ans[name] = {"pred": a["noul"] >= 0.5, "p": a["noul"]}
            else:
                ans[name] = {"pred": a["choice"], "p": a["probabilities"].get(it["gold"][name]), "probs": a["probabilities"]}
        return ans, dt, {}
    t0 = time.time()
    for name, q in it["questions"].items():
        tq = time.time()
        raw = ask_chat(image, q)
        torch.cuda.synchronize()
        per_q[name] = round(time.time() - tq, 4)
        ans[name] = {"pred": parse(q, raw), "raw": raw}
    return ans, time.time() - t0, per_q


os.makedirs(os.path.join(HERE, "results", key), exist_ok=True)
run_item(items[0])                                   # untimed warm-up
with open(os.path.join(HERE, "results", key, setname + ".jsonl"), "w") as f:
    for it in items:
        try:
            ans, dt, per_q = run_item(it)
            row = {"id": it["id"], "lat": round(dt, 4), "per_q": per_q, "answers": ans, "gold": it["gold"]}
        except Exception as e:
            row = {"id": it["id"], "fail": repr(e)[:300], "gold": it["gold"]}
        f.write(json.dumps(row, default=str) + "\n")
        f.flush()
print(key, setname, len(items), "items; peak VRAM GB %.2f" % (torch.cuda.max_memory_allocated() / 1e9))
