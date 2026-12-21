<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# checks-162: the 162 checks

The questions, hidden tests and reference answers in this folder are public on purpose, so anyone can reproduce or check the posted results. They are for evaluating models, not for training them: see the top-level LICENSE.

## What it measures
Whether a model writes correct code, reasons to one exact answer and finds a planted fact, with every answer checked by a program.
Each task is asked three times with seeds 1, 2 and 3, so 162 checks are 54 tasks times 3 seeds.

- `tasks.py`, the easy set (90 checks, 30 tasks): 12 Python functions with hidden tests, 12 logic and arithmetic questions with one
  right answer, 6 find-the-planted-fact prompts at about 100K and 150K tokens.
- `tasks_hard.py`, the harder set (72 checks, 24 tasks): 12 coding tasks that need a real algorithm (several with a large size test) and
  12 counting and number questions whose answers are recomputed by a program.
- Every task has its reference solution and hidden tests in the file. `test_tasks.py` and `test_tasks_hard.py` prove that the references pass
  and that stub, slow and subtly wrong solutions fail.

## How it is scored
- Coding: the model's last ```python block runs together with the hidden tests in a child Python (isolated mode, its own temp dir, no network when
  `unshare` allows it, 20 s CPU, 2 GB). Pass means every assert holds.
- Logic and planted fact: the text after the last `ANSWER:` must equal an accepted answer after normalising case, spaces and punctuation.
- Sampling: temperature 0.6, top-p 0.95 (local servers). Thinking off or on is chosen with the extra JSON you pass (the posts state which).

## Run it against any OpenAI-compatible endpoint
```
python run_quality.py <port | full chat-completions URL> <label> <out.jsonl> '<extra json>' [--only coding,logic,needle]
QSET_MODULE=tasks_hard python run_quality.py ...     # the harder set (default module: tasks)
QSET_SEEDS=4,5,6 ...                                 # a repeat run with other seeds
python rescore.py <out.jsonl> tasks_hard             # rescore saved answers with the current scorer
```
A bare port means `http://127.0.0.1:<port>/v1/chat/completions`. `QSET_BACKEND=openrouter` (key in `QSET_API_KEY`) or `bedrock` (AWS CLI, `AWS_PROFILE`,
`AWS_REGION`) call an API instead. `QSET_CODE_MAX`, `QSET_LOGIC_MAX`, `QSET_NEEDLE_MAX` raise the answer-length limits (they matter when thinking is on).
Self-tests (CPU only): `python -m unittest test_tasks.py test_tasks_hard.py`.

## Posts that used it
- [A 17.6 GB Inkling on one 3090 came within 6 checks of an 84 GB Flash-Next](https://benchlab.ironyaditya.xyz/posts/2026-11-30-inkling-2-mini-one-card-vs-flash-next/) (2026-11-30)
- [Four big open MoE models, no eyes of their own](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-kimi-glm-minimax-pagoda-checks/) (2026-12-04)
- [Two open MoE models near 1T, no eyes of their own](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-vs-glm-5-3-pagoda-questions/) (2026-12-04)
- [Two models near 3T, no eyes of their own](https://benchlab.ironyaditya.xyz/posts/2026-12-04-kimi-k3-1-pro-vs-minimax-m4-pagoda-questions/) (2026-12-04)
- [How sensitive is Qwen4-35B to quantization? Less than KL divergence says](https://benchlab.ironyaditya.xyz/posts/2026-12-05-qwen4-35b-quants-noise-floor/) (2026-12-05)
- [A 3.5-bit Qwen4 that matched the 4-bit, wrote faster and used less memory](https://benchlab.ironyaditya.xyz/posts/2026-12-06-qwen4-ista-iq3s-vs-unsloth-q4-strata/) (2026-12-06)
- [A whole AI dev team on two home GPUs: a planner, a keeper, and how many coding agents one 3090 can feed](https://benchlab.ironyaditya.xyz/posts/2026-12-08-local-agent-team-one-two-three-agents/) (2026-12-08)

## Results as published
From [A 17.6 GB Inkling on one 3090 came within 6 checks of an 84 GB Flash-Next](https://benchlab.ironyaditya.xyz/posts/2026-11-30-inkling-2-mini-one-card-vs-flash-next/) (section "Thinking on", copied from the post):

| | Inkling 2 Mini | Flash-Next |
| --- | --- | --- |
| Easy set: coding | 36 of 36 | 36 of 36 |
| Easy set: logic | 36 of 36 | 36 of 36 |
| Easy set: planted fact | 18 of 18 | 18 of 18 |
| Harder set: coding | 30 of 36 | **35 of 36** |
| Harder set: logic | 35 of 36 | **36 of 36** |
| **Both sets** | 155 of 162 | **161 of 162** |
| Time, easy set | 18 min 16 s | 17 min 30 s |
| Time, harder set | **14 min 12 s** | 53 min 05 s |
| Tokens written, easy set | **29,677** | 71,258 |
| Tokens written, harder set | **71,621** | 293,965 |

From [A 17.6 GB Inkling on one 3090 came within 6 checks of an 84 GB Flash-Next](https://benchlab.ironyaditya.xyz/posts/2026-11-30-inkling-2-mini-one-card-vs-flash-next/) (section "Thinking off", copied from the post):

| | Inkling 2 Mini | Flash-Next |
| --- | --- | --- |
| Easy set: coding | 34 of 36 | **36 of 36** |
| Easy set: logic | 34 of 36 | **36 of 36** |
| Easy set: planted fact | 17 of 18 | **18 of 18** |
| Harder set: coding | 21 of 36 | **28 of 36** |
| Harder set: logic | 32 of 36 | **36 of 36** |
| **Both sets** | 138 of 162 | **154 of 162** |
| Time, both sets | 20 min 58 s | 19 min 49 s |
| Tokens written, both sets | 45,020 | 103,321 |

From [How sensitive is Qwen4-35B to quantization? Less than KL divergence says](https://benchlab.ironyaditya.xyz/posts/2026-12-05-qwen4-35b-quants-noise-floor/) (section "Results", copied from the post):

| Version | File (main + n-gram) | GPU, all on the card | KLD vs BF16 | Above the noise floor | Same top token | 162 checks |
|---|---|---|---|---|---|---|
| BF16 | 112.8 GB (71.8 + 41.0) | 65.9 GiB | reference | | | 155 |
| Q8_0 | 60.0 GB (38.2 + 21.8) | 35.8 GiB | 0.029 | +0.006 | 93.2% | 156 |
| UD-Q6_K_XL | 52.3 GB (30.5 + 21.8) | 28.5 GiB | 0.031 | +0.008 | 92.8% | not run |
| UD-Q5_K_XL | 43.2 GB (27.8 + 15.4) | 26.4 GiB | 0.035 | +0.012 | 92.5% | not run |
| UD-Q4_K_XL | 36.2 GB (24.7 + 11.5) | 23.7 GiB | 0.046 | +0.023 | 91.4% | 155 |
| UD-IQ4_XS | 32.0 GB (20.5 + 11.5) | 19.8 GiB | 0.067 | +0.044 | 90.0% | 151 |
| UD-IQ3_XXS | 28.7 GB (17.2 + 11.5) | 16.9 GiB | 0.094 | +0.071 | 87.5% | 154 |
| UD-Q2_K_XL | 27.7 GB (16.2 + 11.5) | 15.9 GiB | 0.116 | +0.093 | 86.2% | 155 |

From [A 3.5-bit Qwen4 that matched the 4-bit, wrote faster and used less memory](https://benchlab.ironyaditya.xyz/posts/2026-12-06-qwen4-ista-iq3s-vs-unsloth-q4-strata/) (section "Results on Strata", copied from the post):

| On one RTX 3090, Strata | Unsloth UD-Q4_K_XL | ISTA IQ3_S |
|---|---|---|
| File (main + n-gram table) | 36.2 GB (24.7 + 11.5) | 38.4 GB (16.6 + 21.8) |
| 162 checks, run 1 (seeds 1-3) | 148 | **151** |
| 162 checks, run 2 (seeds 4-6) | 152 | **153** |
| Average | 150 | **152** |
| Easy set (90 each run) | 88, 89 | **90, 90** |
| Harder set (72 each run) | 60, 63 | 61, 63 |
| Time for one run of the checks | 21 min | **17-18 min** |
| Writing, 8K prompt / code / prose / math | 181 / 216 / 188 / 222 tok/s | **207 / 230 / 210 / 253 tok/s** |
| Reading an 8,003-token prompt | **3,374 tok/s** | 3,037 tok/s |
| Video memory, one agent | 24.7 GB | **21.0 GB** |

From [Two open MoE models near 1T, no eyes of their own](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-vs-glm-5-3-pagoda-questions/) (section "Results", copied from the post):

| | Amazon Ergo | GLM 5.3 |
|---|---|---|
| Round 1: pagoda, my pick | **better** | |
| Round 1: build time | 37 min 36 s | **27 min 30 s** |
| Round 1: turns / tool calls | 95 / 111 | 37 / 37 |
| Round 1: renders checked | 23 | 5 |
| Round 2: easy set (90) | **90** | 89 |
| Round 2: harder set (72) | **69** | 68 |
| Round 2: passed (162) | **159** | 157 |
| Round 2: time | 16 min 35 s | **13 min 44 s** |
| Cost, pagoda + questions | $3.06 | **$2.22** |
