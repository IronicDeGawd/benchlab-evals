<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# 3d-builds: the build prompts and the page load check

The questions, hidden tests and reference answers in this folder are public on purpose, so anyone can reproduce or check the posted results. They are for evaluating models, not for training them: see the top-level LICENSE. The prompts below are exactly what the agents were given (see the note on the first line of each file).

## What it measures
One prompt, one agent, one self-contained `index.html` using three.js from a CDN. There is no automatic score for how good the scene looks: the posts show the
builds side by side and state the verdict. What is checked by a program is whether the page loads and runs: console and page errors, a canvas, WebGL, a screenshot that is not one flat colour.

## The prompts (`prompts/`)
| File | What it is | Used by |
|---|---|---|
| `pagoda-v4.md` | voxel pagoda island, prompt v4 (v3.4 plus pagoda, garden, colour and composition detail) | [Voxel pagoda: Qwen 27B split vs Qwen Flash-Next on Strata](https://benchlab.ironyaditya.xyz/posts/2026-10-30-voxel-island-qwen-27b-vs-flash-next/) |
| `pagoda-v6.md` | v5 plus a frame-rate target and a pagoda close-up check | [Voxel pagoda, round 2: Qwen 27B vs Flash-Next 3-bit on Strata](https://benchlab.ironyaditya.xyz/posts/2026-11-01-voxel-pagoda-v6-27b-vs-iq3s/), [DeepSeek V4.1 alone vs DeepSeek plans, Qwen 27B builds](https://benchlab.ironyaditya.xyz/posts/2026-11-17-voxel-pagoda-deepseek-plans-27b-builds/), [Inkling 2 Mini vs Qwen3.8 27B on one RTX 3090: the pagoda build and the speed behind it](https://benchlab.ironyaditya.xyz/posts/2026-11-22-inkling-2-mini-vs-qwen-27b-pagoda/) |
| `pagoda-v6-mini.md` | v6 at about a quarter of the size, for the harness test | [One model, four coding harnesses: omp, Pi, Qwen Code and OpenCode](https://benchlab.ironyaditya.xyz/posts/2026-11-04-four-harnesses-27b/) |
| `pagoda-v6-agent.md` | v6 with a "How to work" section for agents (identical to the prompt in the Ergo, Kimi, GLM and MiniMax runs) | [Four big open MoE models, no eyes of their own](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-kimi-glm-minimax-pagoda-checks/), [Two open MoE models near 1T, no eyes of their own](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-vs-glm-5-3-pagoda-questions/), [Two models near 3T, no eyes of their own](https://benchlab.ironyaditya.xyz/posts/2026-12-04-kimi-k3-1-pro-vs-minimax-m4-pagoda-questions/) |
| `eyes-brief.md`, `eyes-brief-scene.md` | instructions to the picture describer that gives the text-only models a way to see their render | [Four big open MoE models, no eyes of their own](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-kimi-glm-minimax-pagoda-checks/), [Two open MoE models near 1T, no eyes of their own](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-vs-glm-5-3-pagoda-questions/), [Two models near 3T, no eyes of their own](https://benchlab.ironyaditya.xyz/posts/2026-12-04-kimi-k3-1-pro-vs-minimax-m4-pagoda-questions/) |
| `runaway-kite.md` (+ `runaway-kite-scorecard.md`, `kite_check.py`) | "The Runaway Kite", a 60-second animated film in one page, with its 12-point scorecard (items 1 to 6 automatic, 7 to 12 by eye) | [Fable 5.2 alone vs Fable plans, Qwen builds](https://benchlab.ironyaditya.xyz/posts/2026-11-11-runaway-kite-fable-vs-qwen/) |
| `pagoda-v1.md`, `-v2`, `-v3`, `-v4-v3base`, `-v5`, `voxel-island-original.md`, `voxel-island-blind.md` | earlier versions of the pagoda prompt; no post names them | none cited |
| `lighthouse*.md`, `torii-lake*.md` | a lighthouse in a storm, a torii gate on a lake: tested, not posted yet | none yet |

Posts that cover pagoda builds but do not name the prompt version: [Qwen3.8 Flash-Next 2-bit (IQ2_XS) on two GPUs and RAM with Strata](https://benchlab.ironyaditya.xyz/posts/2026-10-30-strata-flash-next/), [Qwen3.8 Flash-Next 3-bit (IQ3_S) on two GPUs and RAM with Strata](https://benchlab.ironyaditya.xyz/posts/2026-11-01-strata-flash-next-3bit/).
Prompt files are plain text; the first line of each is a canary comment, so strip it (`tail -n +2`) if you want the exact bytes the models saw.
`pagoda-v4.md` and `pagoda-v4-v3base.md` originally named the test rig's Python interpreter path; it reads `python` here.

## The page load check
`load_check.py <work dir> <screenshot.png>` serves the folder, opens `index.html` in headless Chrome through Playwright with software rendering for 15 s and prints a JSON line.
Needs `playwright`, `numpy`, `Pillow`, a Chrome (env `CHROME`) and internet for the CDN. `kite_check.py` is the Runaway Kite's automatic checks (console clean, plays 60 s, exact seeking, beats on time, 50 fps, bright).

## Results and verdicts as the posts state them
- [Voxel pagoda: Qwen 27B split vs Qwen Flash-Next on Strata](https://benchlab.ironyaditya.xyz/posts/2026-10-30-voxel-island-qwen-27b-vs-flash-next/): One detailed pagoda prompt through the omp agent, both GPUs each. The dense 27B at 6 bits built the brief; Flash-Next at about 2.3 bits on Strata finished faster, in 80 min against 123, but its island came out rough.
- [Voxel pagoda, round 2: Qwen 27B vs Flash-Next 3-bit on Strata](https://benchlab.ironyaditya.xyz/posts/2026-11-01-voxel-pagoda-v6-27b-vs-iq3s/): The same voxel pagoda task again, now with a frame-rate target, a pagoda close-up check and a render tool. A tie: the 27B wins on quality, finish time and ease of running; Flash-Next at 3 bits wins on depth, detail, terrain and writing speed, even with its experts in RAM.
- [One model, four coding harnesses: omp, Pi, Qwen Code and OpenCode](https://benchlab.ironyaditya.xyz/posts/2026-11-04-four-harnesses-27b/): Same model and pagoda task, two runs in each of four coding agents. Pi was the fastest; all eight pages run at 61 FPS.
- [Fable 5.2 alone vs Fable plans, Qwen builds](https://benchlab.ironyaditya.xyz/posts/2026-11-11-runaway-kite-fable-vs-qwen/): One prompt for a 60-second animated film. Fable alone costs $29.47 in API-priced tokens; writing only the plan costs $13.99, and a local Qwen builds it.
- [DeepSeek V4.1 alone vs DeepSeek plans, Qwen 27B builds](https://benchlab.ironyaditya.xyz/posts/2026-11-17-voxel-pagoda-deepseek-plans-27b-builds/): The voxel pagoda brief on DeepSeek V4.1 Flash at 2.25 bits, which writes at 12 tok/s on my desktop. Alone it took 5 h 35 min. Writing only the plan took 79 minutes, and a local Qwen 27B built from it in 3 h 31 min, two of those hours spent finding a bug that was in the plan.
- [Inkling 2 Mini vs Qwen3.8 27B on one RTX 3090: the pagoda build and the speed behind it](https://benchlab.ironyaditya.xyz/posts/2026-11-22-inkling-2-mini-vs-qwen-27b-pagoda/): Thinking Machines' Inkling 2 Mini against Qwen3.8 27B, both 4-bit on the same llama.cpp build, each whole on one RTX 3090. Inkling finished the voxel pagoda in half the time and wrote faster at every prompt size. Qwen reads prompts faster, and planted its forest in the wrong place.
- [Four big open MoE models, no eyes of their own](https://benchlab.ironyaditya.xyz/posts/2026-12-04-ergo-kimi-glm-minimax-pagoda-checks/): Same agent for all four. Round 1: one voxel pagoda each. Round 2: a 162-question set. MiniMax M4 built the best island, Kimi K3.1 Pro passed the most questions and built fastest, GLM 5.3 was quickest at the questions.
