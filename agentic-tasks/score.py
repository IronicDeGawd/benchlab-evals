#!/usr/bin/env python3
# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""score.py <task> <path-to-finished-repo-copy>

Copies the repo and hidden/<task> side by side into a temp dir, runs the hidden unittest suite with
`python -I -B -m unittest` (120 s limit) and prints one JSON line:
{task, tests, passed, failed, errors, duration_s}
Tests that never ran (import error, timeout) count as errors.
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = 120
IGNORE = shutil.ignore_patterns("__pycache__", ".git", "*.pyc", ".pytest_cache")


def count_tests(hidden):
    n = 0
    for name in os.listdir(hidden):
        if name.startswith("test") and name.endswith(".py"):
            with open(os.path.join(hidden, name), encoding="utf-8") as f:
                n += len(re.findall(r"^\s+def test_\w+\(self", f.read(), re.M))
    return n


def score(task, repo, python=sys.executable):
    hidden = os.path.join(HERE, task, "hidden")
    if not os.path.isdir(hidden):
        raise SystemExit("unknown task %r" % task)
    if not os.path.isdir(repo):
        raise SystemExit("not a directory: %s" % repo)
    expected = count_tests(hidden)
    with tempfile.TemporaryDirectory(prefix="score-") as tmp:
        shutil.copytree(repo, os.path.join(tmp, "repo"), ignore=IGNORE)
        shutil.copytree(hidden, os.path.join(tmp, "hidden"), ignore=IGNORE)
        cmd = [python, "-I", "-B", "-m", "unittest", "discover", "-s", "hidden", "-t", "."]
        start = time.time()
        proc = subprocess.Popen(cmd, cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                start_new_session=True)
        try:
            out, _ = proc.communicate(timeout=TIMEOUT)
            timed_out = False
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            out, _ = proc.communicate()
            timed_out = True
        duration = time.time() - start
    ran = failed = errors = 0
    m = re.search(r"^Ran (\d+) tests?", out, re.M)
    if m and not timed_out:
        ran = int(m.group(1))
        f = re.search(r"failures=(\d+)", out)
        e = re.search(r"errors=(\d+)", out)
        failed = int(f.group(1)) if f else 0
        errors = int(e.group(1)) if e else 0
    errors += max(0, expected - ran)
    passed = max(0, expected - failed - errors)
    result = {"task": task, "tests": expected, "passed": passed, "failed": failed, "errors": errors,
              "duration_s": round(duration, 2)}
    if timed_out:
        result["timeout"] = True
    return result


def main(argv):
    if len(argv) != 3:
        print("usage: score.py <task> <path-to-finished-repo-copy>", file=sys.stderr)
        return 2
    print(json.dumps(score(argv[1], os.path.abspath(argv[2]))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
