<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# Data used by the speech test (nothing is copied here)

- Svarah, Indian-accented English speech (AI4Bharat), https://huggingface.co/datasets/ai4bharat/Svarah, CC BY 4.0. The public mirror used: `Bhargav0044/svarah1`.
- Selection (`prep.py`): keep clips with 2 s <= duration <= 30 s, shuffle with `random.Random(2026)`, take the first 60, convert to 16 kHz mono wav with ffmpeg. The reference text is the dataset's `text`.
- Put the parquet under `data/data/` next to `prep.py`, then run `python prep.py`.
- Models: https://huggingface.co/LiquidAI/LFM3-Audio-2B-GGUF and faster-whisper (https://github.com/SYSTRAN/faster-whisper, MIT).
Third-party material stays under its own licence; the repository licence does not cover it.
