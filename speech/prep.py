# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Pick 60 clips from the Svarah test set (AI4Bharat, Indian-accented English, CC BY 4.0; public mirror
Bhargav0044/svarah1) with a fixed seed, save 16 kHz mono wavs + the reference text.
Usage: <vllm venv python> -I prep.py -> data/wav/<n>.wav, data/key.json"""
import glob, json, os, random, subprocess
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
rows = pq.read_table(glob.glob(os.path.join(HERE, "data", "data", "*.parquet"))[0]).to_pylist()
rows = [r for r in rows if 2 <= r["duration"] <= 30]
random.Random(2026).shuffle(rows)
os.makedirs(os.path.join(HERE, "data", "wav"), exist_ok=True)
key = []
for i, r in enumerate(rows[:60]):
    out = os.path.join(HERE, "data", "wav", "%02d.wav" % i)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "pipe:0", "-ar", "16000", "-ac", "1", out],
                   input=r["audio"]["bytes"], check=True)
    key.append({"id": "%02d" % i, "wav": out, "seconds": round(r["duration"], 2), "ref": r["text"]})
json.dump(key, open(os.path.join(HERE, "data", "key.json"), "w"), indent=1)
print(len(key), "clips,", round(sum(k["seconds"] for k in key) / 60, 1), "minutes of speech")
