# benchlab-evals

The tests behind [Bench Lab](https://benchlab.ironyaditya.xyz) (by [@0xironyAditya](https://x.com/0xironyAditya)): local model tests and duels on home hardware, published one post at a time.
This repository holds the questions, prompts, hidden tests, reference answers and scoring scripts, so you can see exactly what was tested and run the same tests on your own models.

**Evaluation and reproduction are welcome. Using this repository to train a model is not allowed.** The licence is a custom one (see [`LICENSE`](LICENSE)), not an OSI open-source licence.

## Canary

`BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.`

This string is in this README, `LICENSE` and `CANARY.txt`, in a comment at the top of every script, prompt and doc file, and in a `CANARY.txt` in each folder holding data or task-fixture files (where adding a comment would change the files being scored). `python3 check_canary.py` checks that no published file is missing it.
Evaluation sets carry such a marker so that training-data filters can find and exclude them, and so that anyone can check whether a model has seen the set.
If a model can complete this string, the set has leaked into its training data and its scores on it should not be trusted.

## Hidden tests are public on purpose

Hidden tests, reference solutions and gold answers are published here deliberately, for reproducibility: a result you cannot check is only a claim. That is also why the tests must stay out of training data: a model that has learned the answers proves nothing.

## What is in it

| Folder | What it is | Posts that used it |
|---|---|---|
| [`checks-162/`](checks-162/) | 162 program-checked answers: 54 coding, logic and planted-fact tasks, 3 seeds each | [2026-11-30](https://benchlab.ironyaditya.xyz/posts/2026-11-30-inkling-2-mini-one-card-vs-flash-next/), [2026-12-04](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-kimi-glm-minimax-pagoda-checks/), [2026-12-04](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-vs-glm-5-3-pagoda-questions/), [2026-12-04](https://benchlab.ironyaditya.xyz/posts/2026-12-04-kimi-k3-1-pro-vs-minimax-m4-pagoda-questions/), [2026-12-05](https://benchlab.ironyaditya.xyz/posts/2026-12-05-qwen4-35b-quants-noise-floor/), [2026-12-06](https://benchlab.ironyaditya.xyz/posts/2026-12-06-qwen4-ista-iq3s-vs-unsloth-q4-strata/) |
| [`hard-algorithms/`](hard-algorithms/) | 8 hard algorithm tasks with size tests | [2026-12-22](https://benchlab.ironyaditya.xyz/posts/2026-12-22-four-local-models-hard-code-algorithms-repos-3d/) |
| [`agentic-tasks/`](agentic-tasks/) | 4 repo tasks for coding agents (bug fix, feature, refactor, CLI), hidden unittest suites | [2026-12-22](https://benchlab.ironyaditya.xyz/posts/2026-12-22-four-local-models-hard-code-algorithms-repos-3d/) |
| [`decision-models/`](decision-models/) | picture and text decisions: documents, parts, frames, disasters, wildlife, PCBs, news, questions, agent routing | [2026-11-01](https://benchlab.ironyaditya.xyz/posts/2026-11-01-d1-decision-model/), [2026-11-19](https://benchlab.ironyaditya.xyz/posts/2026-11-19-decision-models-liquid-d1-2-ultra/), [2026-12-01](https://benchlab.ironyaditya.xyz/posts/2026-12-01-decision-models-liquid-d1-3-ultra/), [2026-12-15](https://benchlab.ironyaditya.xyz/posts/2026-12-15-nemotron-3-5-decision-vs-clef-flash/), [2026-12-17](https://benchlab.ironyaditya.xyz/posts/2026-12-17-gemini-decision-2-vs-d1-3-ultra-vs-local/) |
| [`3d-builds/`](3d-builds/) | the build prompts (pagoda, kite, lighthouse...) and the page load check | [2026-10-30](https://benchlab.ironyaditya.xyz/posts/2026-10-30-strata-flash-next/), [2026-10-30](https://benchlab.ironyaditya.xyz/posts/2026-10-30-voxel-island-qwen-27b-vs-flash-next/), [2026-11-01](https://benchlab.ironyaditya.xyz/posts/2026-11-01-strata-flash-next-3bit/), [2026-11-01](https://benchlab.ironyaditya.xyz/posts/2026-11-01-voxel-pagoda-v6-27b-vs-iq3s/), [2026-11-04](https://benchlab.ironyaditya.xyz/posts/2026-11-04-four-harnesses-27b/), [2026-11-11](https://benchlab.ironyaditya.xyz/posts/2026-11-11-runaway-kite-fable-vs-qwen/), [2026-11-17](https://benchlab.ironyaditya.xyz/posts/2026-11-17-voxel-pagoda-deepseek-plans-27b-builds/), [2026-11-22](https://benchlab.ironyaditya.xyz/posts/2026-11-22-inkling-2-mini-vs-qwen-27b-pagoda/), [2026-12-04](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-kimi-glm-minimax-pagoda-checks/), [2026-12-04](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-vs-glm-5-3-pagoda-questions/), [2026-12-04](https://benchlab.ironyaditya.xyz/posts/2026-12-04-kimi-k3-1-pro-vs-minimax-m4-pagoda-questions/) |
| [`ocr/`](ocr/) | 8 real pages: receipts and old scans | [2026-10-31](https://benchlab.ironyaditya.xyz/posts/2026-10-31-ocr-xiaomi-vs-lfm3/) |
| [`speech/`](speech/) | 60 Indian-accented English clips, word error rate | [2026-10-28](https://benchlab.ironyaditya.xyz/posts/2026-10-28-stt-lfm3-audio-vs-whisper/) |
| [`engine-speed/`](engine-speed/) | speed and memory probes for engines | [2026-10-30](https://benchlab.ironyaditya.xyz/posts/2026-10-30-strata-flash-next/), [2026-11-03](https://benchlab.ironyaditya.xyz/posts/2026-11-03-engines-27b-3090/), [2026-11-18](https://benchlab.ironyaditya.xyz/posts/2026-11-18-deepseek-v4-1-flash-763b-rtx-3090/), [2026-11-22](https://benchlab.ironyaditya.xyz/posts/2026-11-22-inkling-2-mini-vs-qwen-27b-pagoda/), [2026-11-28](https://benchlab.ironyaditya.xyz/posts/2026-11-28-inkling-2-mini-llama-cpp-vs-strata/), [2026-12-02](https://benchlab.ironyaditya.xyz/posts/2026-12-02-inkling-2-mini-strata-vs-maya/), [2026-12-06](https://benchlab.ironyaditya.xyz/posts/2026-12-06-qwen4-ista-iq3s-vs-unsloth-q4-strata/), [2026-12-16](https://benchlab.ironyaditya.xyz/posts/2026-12-16-loyal-6gb-ternary-vs-qwen-27b-3bit/) |
| (helper jobs) | the short helper jobs and tool jobs of [A 27B with its full 256K context on a 16 GB card](https://benchlab.ironyaditya.xyz/posts/2026-12-16-loyal-6gb-ternary-vs-qwen-27b-3bit/) | test not included yet |
| [`kit/`](kit/) | the stats helper | all |

Every folder has a README: what it measures, how it is scored, how to run it against any OpenAI-compatible endpoint, which posts used it, and the results tables exactly as the posts publish them.
Results of runs that are not posted yet are not included. Third-party datasets are not copied: each `DATA.md` names the dataset, the exact subset, the URL, the licence and how to fetch it.

## How scoring works

Where a result can be checked by a program it is: code runs against hidden tests in a sandbox, logic answers are compared with one exact answer, decisions are compared with gold labels, OCR and speech use text and word error rates.
Where it cannot (does a 3D scene look good) the posts show the builds side by side and say so. Each post states the settings of its runs (engine, quantisation, context, sampling, thinking on or off).
Speeds are total tokens over total time, not the average of per-request rates.

## The hardware, as the posts state it

Core Ultra 5 245KF, 64 GB DDR5-5200, an RTX 3090 capped at 280 W (with [gpu-unlock](https://github.com/Zagitta/gpu-unlock)) and an RTX 5060 Ti capped at 180 W in a x4 slot; NVIDIA driver 595.99.02, Ubuntu 26.04, kernel 7.0.0-38 (from [A 17.6 GB Inkling on one 3090 came within 6 checks of an 84 GB Flash-Next](https://benchlab.ironyaditya.xyz/posts/2026-11-30-inkling-2-mini-one-card-vs-flash-next/)). Each post gives its own setup line.

## Self-tests

CPU-only checks that the tests themselves are sound: `checks-162` (`python -m unittest test_tasks.py test_tasks_hard.py`), `hard-algorithms` (`python -m unittest test_tasks_algo.py`), `agentic-tasks` (`python selftest.py`), `speech` (`python -m pytest test_wer.py`). `python3 check_canary.py` checks the canary is present everywhere.

## Licence

Custom licence in [`LICENSE`](LICENSE) (`LicenseRef-BenchLab-NoTrain-1.0`): read, run, copy and modify to evaluate models and reproduce Bench Lab's results; redistribute only under the same terms with attribution, the licence and the canary; no training, fine-tuning, distillation, reinforcement, reward modelling or synthetic-data use, including via outputs or rewrites; do not strip the canary. Third-party datasets keep their own licences.
