#!/usr/bin/env python3
# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Fail if any published file lacks the canary.

A file passes when it contains the canary string, or when its own folder holds a
CANARY.txt. Skipped: .git, caches, gitignored local notes, .gitignore itself.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CANARY = "BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora."
SKIP_FILES = {".gitignore", "STAGING-NOTES.md", "LICENSE-PROPOSAL.md"}
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache"}


def main():
    missing = []
    for root, dirs, files in os.walk(HERE):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        has_folder_canary = os.path.isfile(os.path.join(root, "CANARY.txt"))
        for name in files:
            if name in SKIP_FILES or name.endswith(".pyc"):
                continue
            path = os.path.join(root, name)
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            if CANARY not in text and not (has_folder_canary and name != "CANARY.txt"):
                missing.append(os.path.relpath(path, HERE))
    if missing:
        print("missing canary in %d file(s):" % len(missing))
        for path in sorted(missing):
            print("  " + path)
        return 1
    print("canary check: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
