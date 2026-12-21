<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# kit: the stats helper

The Bench Lab run kit (profiles, GPU claim, server start scripts) is specific to the owner's machine and is not published.
`stats.py <arm-dir>` is the generic part: it turns a run folder (llama.cpp, vLLM or Strata server logs, an omp run log, a dataset `meta.json`, GPU/RAM samples) into `stats.json` with prefill and decode tok/s
(total tokens over total time, never a mean of per-request rates), time to first token, tokens in and out, wall time and peak memory, and says where each number came from.
