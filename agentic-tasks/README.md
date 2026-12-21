<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# agentic-tasks: four repo tasks for coding agents

The questions, hidden tests and reference answers in this folder are public on purpose, so anyone can reproduce or check the posted results. They are for evaluating models, not for training them: see the top-level LICENSE.

## What it measures
A coding agent gets a small repository and a brief (`<task>/BRIEF.md`) and works in it with its own tools. A hidden unittest suite then grades the result.
- `bugfix`: a room-scheduling library with bugs to find (24 hidden tests)
- `feature`: a small query tool that needs a new feature (25 hidden tests)
- `refactor`: a billing module to restructure without changing behaviour, graded against golden outputs (20 hidden tests)
- `cli`: build a ledger command-line tool from `repo/SPEC.md` (25 hidden tests)

## How it is scored
`python score.py <task> <path to the agent's finished copy of repo/>` copies the repo and `hidden/` side by side, runs the hidden suite with
`python -I -B -m unittest` (120 s limit) and prints one JSON line: tests, passed, failed, errors, duration. Tests that never ran count as errors.
`python selftest.py` checks every task: the untouched repo scores well below full, repo plus `reference.patch` scores 100%, and the visible tests pass.
Self-test (CPU only): `python selftest.py` (expect `selftest: PASS`).

## How to run an agent on it
Copy `<task>/repo/` to an empty work folder, give the agent `BRIEF.md` and that folder, let it finish, then score the folder. Do not show the agent `hidden/` or `reference.patch`.

## Posts that used it
None yet (the 2026-12-20/21 runs are not posted): definitions only, no results.
