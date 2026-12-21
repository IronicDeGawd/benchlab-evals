<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# hard-algorithms: eight hard algorithm tasks

The questions, hidden tests and reference answers in this folder are public on purpose, so anyone can reproduce or check the posted results. They are for evaluating models, not for training them: see the top-level LICENSE.

## What it measures
Eight Python functions, each needing two ideas combined or a non-obvious reduction (suffix automaton with window counting, segment tree over time with a
rollback DSU, binary search on a wrapped pair count, min-cut closure, broken-profile DP with two tile shapes, digit DP with a coupled modulus,
Aho-Corasick with a matrix power, the Aliens trick on a squared-sum split). Each task has a size test that a naive method cannot finish within the sandbox's 20 s,
plus hidden tests that compare the function with a brute force on random small inputs.

## How it is scored
Same shape and scorer as the 162 checks: the model's code runs with the hidden tests in the sandbox, pass or fail. Only `coding` tasks exist.

## Run it
```
PYTHONPATH=../hard-algorithms QSET_MODULE=tasks_algo python ../checks-162/run_quality.py <port | URL> <label> <out.jsonl> '<extra json>' --only coding
python -m unittest test_tasks_algo.py        # references pass, stubs and naive methods fail (CPU only, about 30 s)
```

## Posts that used it
None yet: the Nano vs Glimmer vs Qwen4 runs that used this set are not posted, so this folder has the test definitions and no results.
