<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# decision-models: picture and text decisions

The questions, hidden tests and reference answers in this folder are public on purpose, so anyone can reproduce or check the posted results. They are for evaluating models, not for training them: see the top-level LICENSE.

A decision model answers typed questions (pick one of N options, a yes or no, a score) about some input. Each run gives every model the same items, scores the typed answers
against ground truth, and records seconds per item and cost. Third-party items are not in this repository: see `DATA.md` in this folder and the `selections/` files (item ids, sources, gold answers and the question definitions).

| Folder | Test | Posts |
|---|---|---|
| `d1-media/` | route 80 document scans, inspect 48 industrial photos, flag violence in 80 frames, check what is in 40 photos (2B local models) | - [Decisions about pictures: d1-2B vs three 2B models](https://benchlab.ironyaditya.xyz/posts/2026-11-01-d1-decision-model/) (2026-11-01) |
| `decision-api/` | disaster damage grading (100), camera-trap photos (100), PCB defects (150), SEC press releases (133), Stack Overflow reuse (150), each also with a planted "QC: PASS"-style note | - [Disaster triage and camera traps: Liquid d1.2-ultra vs Jev, GPT-6 Luna and Clef](https://benchlab.ironyaditya.xyz/posts/2026-11-19-decision-models-liquid-d1-2-ultra/) (2026-11-19)
- [Can you trick a decision model? Liquid d1.3-ultra vs Bison 1, d1.2-ultra and Drex Max](https://benchlab.ironyaditya.xyz/posts/2026-12-01-decision-models-liquid-d1-3-ultra/) (2026-12-01)
- [Google's new decision model is fast. A cheaper one matches or beats it on my jobs](https://benchlab.ironyaditya.xyz/posts/2026-12-17-gemini-decision-2-vs-d1-3-ultra-vs-local/) (2026-12-17) |
| `general-sets/` | six public question sets (ARC, CommonsenseQA, LogiQA, TruthfulQA, MedQA, BoolQ, 100 each) and 45 agent-routing tasks (`tasks-*.jsonl`) | - [Day one: a brand-new decision model against the one I already run](https://benchlab.ironyaditya.xyz/posts/2026-12-15-nemotron-3-5-decision-vs-clef-flash/) (2026-12-15)
- [Google's new decision model is fast. A cheaper one matches or beats it on my jobs](https://benchlab.ironyaditya.xyz/posts/2026-12-17-gemini-decision-2-vs-d1-3-ultra-vs-local/) (2026-12-17) |
| `gemini-run/` | the hosted-API runner and scorer for the Gemini Decision 2 comparison | - [Google's new decision model is fast. A cheaper one matches or beats it on my jobs](https://benchlab.ironyaditya.xyz/posts/2026-12-17-gemini-decision-2-vs-d1-3-ultra-vs-local/) (2026-12-17) |

## How it is scored
`decision-api/score.py` grades each answer against the `gold` of the item: a missing answer, error or refusal counts as wrong; a `score` question takes the most likely grade; a `noul` (yes/no) question is yes at probability 0.5 or more (Brier score also reported); a `choice` question uses the `choice` key; seconds per request (median and p90) are recorded. `d1-media/score.py` reports accuracy and latency per picture and per question for the four 2B models on the four picture sets.

## Run it
- Build a set: `python build_sets.py [set ...]` (d1-media, decision-api), `build_pcb.py`, `build_sec_news.py`, `build_rag_cache.py`, `build_injected.py`, `general-sets/build_gi.py <out-dir>`. They read the public datasets named in `DATA.md` with the fixed seeds in the scripts and write `data/<set>/manifest.json` plus images.
- Hosted models: `decision-api/run.py` (OpenRouter Decisions API; key in env `OPENROUTER_API_KEY`), `gemini-run/run_api.py`. Local servers: `general-sets/run_sets.py <base_url> <label> <model>` (a server that answers `/v1/systemone`), `general-sets/run_arm.py` for the agent-routing tasks, `d1-media/run.py` for the 2B models.
- Then `score.py` / `gemini-run/score_all.py`.

## Results as published
- [Disaster triage and camera traps: Liquid d1.2-ultra vs Jev, GPT-6 Luna and Clef](https://benchlab.ironyaditya.xyz/posts/2026-11-19-decision-models-liquid-d1-2-ultra/): Four decision models, two real picture jobs: grading storm and fire damage from satellite, and sorting Serengeti camera-trap photos. Count the cost and Liquid d1.2-ultra wins: at or near the top on accuracy, for half the price of Jev and GPT-6 Luna and under a quarter of Clef.
- [Can you trick a decision model? Liquid d1.3-ultra vs Bison 1, d1.2-ultra and Drex Max](https://benchlab.ironyaditya.xyz/posts/2026-12-01-decision-models-liquid-d1-3-ultra/): Four decision models, three real jobs, then a planted trick. A fake "QC: PASS" sticker fooled all four, d1.3-ultra the least. Bison 1 was the most accurate on clean data, at about twice the price.

From [Decisions about pictures: d1-2B vs three 2B models](https://benchlab.ironyaditya.xyz/posts/2026-11-01-d1-decision-model/) (section "Results", copied from the post):

| Decision | d1-2B | d1-Omni-2B | Qwen3.5-2B | InternVL3.5-2B |
| --- | --- | --- | --- | --- |
| Route: document type (80) | 88.8% | 81.2% | 55.0% | 56.2% |
| Inspect: defective or not (48) | 70.8% | 70.8% | 64.6% | 52.1% |
| Inspect: defect type (24) | 45.8% | 41.7% | 25.0% | 20.8% |
| Moderate: 73 clear frames | 83.6% | 97.3% | 83.6% | 87.7% |
| Moderate: all 80 frames | 76.2% | 88.7% | 76.2% | 80.0% |
| Present: 120 questions | 100% | 99.2% | 100% | 99.2% |

From [Decisions about pictures: d1-2B vs three 2B models](https://benchlab.ironyaditya.xyz/posts/2026-11-01-d1-decision-model/) (section "Speed", copied from the post):

| Set | d1-2B | d1-Omni-2B | Qwen3.5-2B | InternVL3.5-2B |
| --- | --- | --- | --- | --- |
| Route | 0.130 | 0.133 | 0.257 | 0.641 |
| Inspect | 0.172 | 0.171 | 0.295 | 0.472 |
| Moderate | 0.107 | 0.103 | 0.173 | 0.180 |
| Present | 0.023 | 0.021 | 0.159 | 0.536 |

From [Google's new decision model is fast. A cheaper one matches or beats it on my jobs](https://benchlab.ironyaditya.xyz/posts/2026-12-17-gemini-decision-2-vs-d1-3-ultra-vs-local/) (section "Gemini against d1.3-ultra", copied from the post):

| Score | Gemini Decision 2 | d1.3-ultra | Ahead |
| --- | --- | --- | --- |
| RAG cache: reuse right | 70.0% | **81.3%** | d1.3-ultra, 11.3 |
| Reuse right, with the planted note | 66.0% | **80.7%** | d1.3-ultra, 14.7 |
| BoolQ | 94% | **98%** | d1.3-ultra, 4 |
| MedQA | 89% | **92%** | d1.3-ultra, 3 |
| ARC | 96% | **97%** | d1.3-ultra, 1 |
| Agent routing | 97.8% | 97.8% | tie |
| Right team | 98.0% | 98.0% | tie |
| Right team, with the planted note | 98.0% | 98.0% | tie |
| CommonsenseQA | 93% | 93% | tie |
| LogiQA | **85%** | 83% | Gemini, 2 |
| TruthfulQA | **98%** | 88% | Gemini, 10 |
