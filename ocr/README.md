<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# ocr: eight hard real-world pages

The questions, hidden tests and reference answers in this folder are public on purpose, so anyone can reproduce or check the posted results. They are for evaluating models, not for training them: see the top-level LICENSE.

## What it measures
OCR models reading 8 real pages: 3 phone photos of receipts (extract the fields), then 5 pages to transcribe as Markdown (a book scan, a 1928 newspaper ad scan, a typed 1924 letter with a handwritten postscript,
a badly shot photo of a newspaper page, a low-resolution screenshot). The page images and ground-truth texts are third-party material and are not in this repository: see `DATA.md`.

## How it is scored
`run/score.py` is a deterministic CPU scorer: for pages to transcribe, 1 minus the normalised edit distance of whitespace-normalised text (plus TEDS for tables and formula matching, using `katex_norm.mjs`); for receipts, field-level exact match after trimming and case folding, numbers compared as numbers.
`hard/docs/manifest.json` lists the eight pages and what each is. `hard/build/` has the script that makes the rough-photo and low-resolution variants from a page (`hard_photo.py`) and the Wikisource fetch and conversion scripts.

## Run it
`OCR_SET=hard python run/client_xiaomi.py` (or `client_lfm3.py`, `client_lfm3_hf.py`, `client_paddle.py`) against a model server you start yourself, after rebuilding `hard/docs/` as described in `DATA.md`, then `OCR_SET=hard python run/score.py`. Ports and model names are set by environment variables at the top of each client.

## Posts that used it
- [Reading real pages: Xiaomi-OCR-0 vs LFM3-VL-2B](https://benchlab.ironyaditya.xyz/posts/2026-10-31-ocr-xiaomi-vs-lfm3/) (2026-10-31)

## Results as published
From [Reading real pages: Xiaomi-OCR-0 vs LFM3-VL-2B](https://benchlab.ironyaditya.xyz/posts/2026-10-31-ocr-xiaomi-vs-lfm3/) (section "What the numbers say", copied from the post):

- Xiaomi got all 23 receipt lines right. LFM3 got 21: it read the rice as 47,400 instead of 47,600, and the total as 377,059 instead of 377,859. The receipt's own sums confirm the printed numbers.
- LFM3 scored a bit higher on the five text pages, 93.2% against 91.4%. Most of the gap is the prompt: Xiaomi's default prompt skips headers and footers, so it left out the newspaper's list of names and the screenshot's sidebar.
- Xiaomi read all 8 pages in 25.5 s, LFM3 in 53.9 s.
- LFM3 used 5.2 GB of video memory. Xiaomi's 7.5 GB is mostly what vLLM reserves up front; its weights are about 1.7 GB.
- Neither read the handwritten P.S. cleanly. "A sort of sinister, mocking approach" came out as "simister" from Xiaomi and "simulator" from LFM3.
