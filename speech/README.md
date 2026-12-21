<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# speech: 60 clips of Indian-accented English

The questions, hidden tests and reference answers in this folder are public on purpose, so anyone can reproduce or check the posted results. They are for evaluating models, not for training them: see the top-level LICENSE.

## What it measures
Word error rate of speech-to-text models on 60 clips (6.2 minutes) picked from the Svarah test set with a fixed seed, language auto-detect, on GPU and on CPU.

## How it is scored
`wer.py` normalises reference and hypothesis (lowercase, punctuation dropped) and counts substitutions, insertions and deletions; word error rate is errors over reference words. The post also reports the rate on clips without numbers.
Self-test: `python -m pytest test_wer.py`.

## Run it
`python prep.py` (needs the Svarah parquet, see `DATA.md`) writes the 16 kHz clips and `key.json`. `python run.py <whisper|lfm3> <gpu|cpu>` runs one arm: `whisper` is faster-whisper `base`; `lfm3` calls an LFM3-Audio server whose URL is in env `LFM3_URL`, with the system prompt "Perform ASR.".

## Posts that used it
- [Speech to text: LFM3-Audio 2B vs Whisper](https://benchlab.ironyaditya.xyz/posts/2026-10-28-stt-lfm3-audio-vs-whisper/) (2026-10-28)

## Results as published
From [Speech to text: LFM3-Audio 2B vs Whisper](https://benchlab.ironyaditya.xyz/posts/2026-10-28-stt-lfm3-audio-vs-whisper/) (section "What the numbers say", copied from the post):

- LFM3-Audio made fewer word errors on both GPU and CPU. The gap is widest on clips without numbers: 6.3% against 10.9%.
- On the GPU, LFM3-Audio read the 370 s of audio in 13.5 s and Whisper in 17.2 s. On the CPU the order flips: 98 s against 67 s.
- LFM3-Audio needs more memory: 2.2 GB of video memory and 2.9 GB of RAM, against 0.5 GB for Whisper.
- LFM3-Audio sometimes spells long numbers as words.
