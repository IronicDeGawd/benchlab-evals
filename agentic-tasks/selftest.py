#!/usr/bin/env python3
# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Checks every task: untouched repo scores well below full, repo + reference.patch scores 100%,
and the visible tests in repo/ pass as the brief says (before and after the patch)."""
import os
import shutil
import subprocess
import sys
import tempfile

import score

HERE = score.HERE
TASKS = ["bugfix", "feature", "refactor", "cli"]
MAX_UNTOUCHED = 0.6  # untouched repo must pass fewer than this share of the hidden tests


def visible(repo):
    p = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=repo,
                       capture_output=True, text=True)
    return p.returncode == 0, p.stderr.strip().splitlines()[-1:] or [""]


def main():
    ok = True
    notes = []
    for task in TASKS:
        base = os.path.join(HERE, task)
        with tempfile.TemporaryDirectory(prefix="selftest-") as tmp:
            plain = os.path.join(tmp, "plain")
            patched = os.path.join(tmp, "patched")
            shutil.copytree(os.path.join(base, "repo"), plain, ignore=score.IGNORE)
            shutil.copytree(plain, patched)
            r = subprocess.run(["git", "apply", os.path.join(base, "reference.patch")], cwd=patched,
                               capture_output=True, text=True)
            if r.returncode:
                print("%s: reference.patch does not apply: %s" % (task, r.stderr.strip()))
                ok = False
                continue
            a = score.score(task, plain)
            b = score.score(task, patched)
            va, _ = visible(plain)
            vb, _ = visible(patched)
            checks = {
                "untouched below %d%%" % (MAX_UNTOUCHED * 100): a["passed"] < MAX_UNTOUCHED * a["tests"],
                "untouched not zero": a["passed"] > 0,
                "reference 100%": b["passed"] == b["tests"] and b["failed"] == 0 and b["errors"] == 0,
                "visible pass untouched": va,
                "visible pass patched": vb,
            }
            bad = [k for k, v in checks.items() if not v]
            ok = ok and not bad
            line = "%-8s hidden=%d untouched=%d/%d reference=%d/%d visible(untouched,patched)=%s,%s %s" % (
                task, a["tests"], a["passed"], a["tests"], b["passed"], b["tests"], va, vb,
                "OK" if not bad else "FAIL: " + "; ".join(bad))
            print(line)
    print("selftest: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
