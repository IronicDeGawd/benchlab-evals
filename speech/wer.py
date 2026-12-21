# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Word error rate with one normalisation for every model: lowercase, punctuation dropped, spaces collapsed."""
import re


def norm(s):
    s = re.sub(r"[^a-z0-9' ]", " ", (s or "").lower().replace("-", " "))
    return re.sub(r"\s+", " ", s.replace("'", "")).strip().split()


def errors(ref, hyp):
    """(word edits, reference words): Levenshtein distance over words."""
    r, h = norm(ref), norm(hyp)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
            prev, d[j] = d[j], cur
    return d[len(h)], len(r)
