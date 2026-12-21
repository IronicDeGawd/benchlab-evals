<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# engine-speed: tokens per second, reading speed and memory

The questions, hidden tests and reference answers in this folder are public on purpose, so anyone can reproduce or check the posted results. They are for evaluating models, not for training them: see the top-level LICENSE.

## What it measures
How fast an engine writes and reads for the same model and card, and what the speed costs in memory. There is no right answer to grade; every run records tokens, seconds and the settings.

- `speed.py <base_url> <model> <out.json>`: the engine test against any OpenAI-compatible endpoint, thinking off, temperature 0, streamed: 3 short answers, one 4,000-token web page, prefill of 12K/38K/60K-token prompts with a unique nonce (no prefix cache; first-token time is the reading time), and 1 / 8 / 64 users at once.
- `page-users.py`: the 1 / 2 / 8 users shape used for the ExLlamaV3 rerun. `direct-bench.py`: the same in process for ExLlamaV3.
- `probe.py ctx|code`: writing and reading speed at chosen prompt depths for a llama-server style endpoint (the Inkling posts). The `code` mode needs project files of your own (env `PROBE_SRC_DIR`, `PROBE_PAGE`); the files used in the posts are not included.
- `sampling_check.py`: checks that a server really applies per-request sampling.
- `livebench_score.py`: per-task LiveBench scores from judgment files (LiveBench itself is third-party: see `DATA.md`).

## Posts that used it
- [Qwen3.8 Flash-Next 2-bit (IQ2_XS) on two GPUs and RAM with Strata](https://benchlab.ironyaditya.xyz/posts/2026-10-30-strata-flash-next/) (2026-10-30)
- [Qwen3.8 Flash-Next 3-bit (IQ3_S) on two GPUs and RAM with Strata](https://benchlab.ironyaditya.xyz/posts/2026-11-01-strata-flash-next-3bit/) (2026-11-01)
- [One RTX 3090, one model: four engines serving Qwen3.8-27B](https://benchlab.ironyaditya.xyz/posts/2026-11-03-engines-27b-3090/) (2026-11-03)
- [DeepSeek V4.1 Flash (763B) on an RTX 3090 + 5060 Ti and 64 GB RAM](https://benchlab.ironyaditya.xyz/posts/2026-11-18-deepseek-v4-1-flash-763b-rtx-3090/) (2026-11-18)
- [Inkling 2 Mini vs Qwen3.8 27B on one RTX 3090: the pagoda build and the speed behind it](https://benchlab.ironyaditya.xyz/posts/2026-11-22-inkling-2-mini-vs-qwen-27b-pagoda/) (2026-11-22)
- [Same Inkling 2 Mini file, same RTX 3090: llama.cpp vs Strata](https://benchlab.ironyaditya.xyz/posts/2026-11-28-inkling-2-mini-llama-cpp-vs-strata/) (2026-11-28)
- [Same Inkling 2 Mini file, same RTX 3090, part 2: Strata vs Maya](https://benchlab.ironyaditya.xyz/posts/2026-12-02-inkling-2-mini-strata-vs-maya/) (2026-12-02)
- [A 3.5-bit Qwen4 that matched the 4-bit, wrote faster and used less memory](https://benchlab.ironyaditya.xyz/posts/2026-12-06-qwen4-ista-iq3s-vs-unsloth-q4-strata/) (2026-12-06)
- [A 27B with its full 256K context on a 16 GB card](https://benchlab.ironyaditya.xyz/posts/2026-12-16-loyal-6gb-ternary-vs-qwen-27b-3bit/) (2026-12-16)

## Results as published
From [One RTX 3090, one model: four engines serving Qwen3.8-27B](https://benchlab.ironyaditya.xyz/posts/2026-11-03-engines-27b-3090/) (section "Speed, one user", copied from the post):

| | ExLlamaV3 | HyperQwen | TensorFold | llama.cpp |
| --- | --- | --- | --- | --- |
| Short answers (3 x up to 512 tokens) | 58-68 | **119-130** | 95-102 | 71-73 |
| A 4,000-token web page, over the whole request | 146 | **180** | 170 | 97 |
| Reading a 10K-token prompt | 1,664 | **1,801** | 506 | 1,274 |
| Reading a 50K-token prompt | 1,358 | **1,632** | 478 | 1,171 |
| Wait before the first word, 50K prompt | 36.8 s | **30.7 s** | 104.6 s | 42.7 s |

From [One RTX 3090, one model: four engines serving Qwen3.8-27B](https://benchlab.ironyaditya.xyz/posts/2026-11-03-engines-27b-3090/) (section "Several users at once", copied from the post):

| | ExLlamaV3 | HyperQwen | TensorFold | llama.cpp |
| --- | --- | --- | --- | --- |
| 1 user | 64 | **99** | 85 | 38 |
| 8 users | 181 | **448** | 84 | 129 |
| 64 users | 247 | **445** | 83 | 118 |

From [Same Inkling 2 Mini file, same RTX 3090: llama.cpp vs Strata](https://benchlab.ironyaditya.xyz/posts/2026-11-28-inkling-2-mini-llama-cpp-vs-strata/) (section "Writing speed at 256K", copied from the post):

| Prompt | Context | llama.cpp, q4_0 | Strata, k8v4 | Strata ahead by |
| --- | --- | --- | --- | --- |
| Short chat, 354 tokens | 256K | 51.4 tok/s | **87.1 tok/s** | 69% |
| Chat at 39.1K tokens | 256K | 43.3 tok/s | **71.1 tok/s** | 64% |
| Chat at 77.8K tokens | 256K | 37.3 tok/s | **60.4 tok/s** | 62% |
| Chat at 100.7K tokens | 256K | 34.5 tok/s | **55.7 tok/s** | 61% |
| Chat at 152.7K tokens | 256K | 29.4 tok/s | **47.6 tok/s** | 62% |
| Write a new module | 256K | 51.4 tok/s | **85.9 tok/s** | 67% |
| Edit a 5K-token file | 256K | 48.9 tok/s | **81.4 tok/s** | 66% |
| Edit deep in a project, 67K tokens | 256K | 38.9 tok/s | **62.4 tok/s** | 60% |
| Prompt | Context | llama.cpp, f16 in RAM | Strata, fp16, first 109K tokens on the card |
| --- | --- | --- | --- |
| Short chat, 354 tokens | 256K | 19.4 tok/s | **86.2 tok/s** |
| Chat at 39.1K tokens | 256K | 5.8 tok/s | **70.7 tok/s** |
| Chat at 77.8K tokens | 256K | 3.5 tok/s | **60.7 tok/s** |
| Chat at 100.7K tokens | 256K | 3.0 tok/s | **56.1 tok/s** |
| Chat at 152.7K tokens | 256K | 2.0 tok/s | **14.7 tok/s** |
| Write a new module | 256K | 20.8 tok/s | **85.8 tok/s** |
| Edit a 5K-token file | 256K | 12.9 tok/s | **81.4 tok/s** |
| Edit deep in a project, 67K tokens | 256K | 4.0 tok/s | **62.8 tok/s** |

From [Same Inkling 2 Mini file, same RTX 3090, part 2: Strata vs Maya](https://benchlab.ironyaditya.xyz/posts/2026-12-02-inkling-2-mini-strata-vs-maya/) (section "Writing speed at 256K", copied from the post):

| Prompt | Strata, k8v4 | Maya, 8-bit | Maya, 8-bit + DSpark | Maya ahead (no drafter / drafter) |
| --- | --- | --- | --- | --- |
| Short chat, 354 tokens | 87.1 | **121.9** | 117.1 | 40% / 34% |
| Chat at 39.1K tokens | 71.1 | **107.7** | 103.2 | 51% / 45% |
| Chat at 77.8K tokens | 60.4 | 98.0 | **102.9** | 62% / 70% |
| Chat at 100.7K tokens | 55.7 | **91.6** | 89.4 | 64% / 61% |
| Chat at 152.7K tokens | 47.6 | 85.1 | **88.5** | 79% / 86% |
| Write a new module | 85.9 | 121.4 | **217.5** | 41% / 2.5x |
| Edit a 5K-token file | 81.4 | 117.3 | **233.1** | 44% / 2.9x |
| Edit deep in a project, 67K tokens | 62.4 | 99.4 | **204.8** | 59% / 3.3x |

From [DeepSeek V4.1 Flash (763B) on an RTX 3090 + 5060 Ti and 64 GB RAM](https://benchlab.ironyaditya.xyz/posts/2026-11-18-deepseek-v4-1-flash-763b-rtx-3090/) (section "Speed: from 10.7 to 14 tok/s", copied from the post):

| Setting | Writing code | Writing chat |
| --- | ---: | ---: |
| Old settings (drafter off, 6 experts) | 10.7 tok/s | 8.7 tok/s |
| Drafter on | 12.7 tok/s | 8.7 tok/s |
| Faster mode on | 13.2 tok/s | 10.3 tok/s |
| Both on | 14.0 tok/s | 10.3 tok/s |
