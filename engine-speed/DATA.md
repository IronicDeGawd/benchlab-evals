<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# Third-party material used by the engine-speed tests

- LiveBench (questions and judgments): https://github.com/LiveBench/LiveBench, questions on https://huggingface.co/livebench; paper https://arxiv.org/abs/2406.19314. Used for the quality row of the engine post (180 questions); run LiveBench itself and point `LIVEBENCH_ROOT` at its `data/live_bench`.
- HumanEval+ (evalplus), https://github.com/evalplus/evalplus, named in the first Flash-Next post.
- `speed.py` builds its long prompts from files on disk (see its `corpus()`); nothing third-party is bundled.
Third-party material stays under its own licence; the repository licence does not cover it.
