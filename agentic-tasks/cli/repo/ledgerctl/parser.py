"""Ledger text -> (transactions, errors). errors is a list of (line_number, message)."""
import re

from .model import Posting, Transaction
from .money import parse_cents

_SEP = re.compile(r"\t|\s{2,}")


def parse_text(text):
    txns = []
    errors = []
    cur = None

    def finish():
        nonlocal cur
        if cur is not None:
            # TODO: validate the transaction before keeping it (see "Errors" in SPEC.md):
            # fewer than two postings, more than one posting without an amount,
            # filling in the one missing amount, and the sum-to-zero check.
            txns.append(cur)
        cur = None

    for lineno, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            finish()
            continue
        if raw.lstrip().startswith(";"):
            continue
        if raw[0] in " \t":
            if cur is None:
                # TODO: report "unexpected line"
                continue
            parts = _SEP.split(raw.strip(), maxsplit=1)
            cents = None
            if len(parts) == 2:
                # TODO: an invalid amount must be reported as an error, not crash
                cents = parse_cents(parts[1].strip())
            cur.postings.append(Posting(parts[0], cents, lineno))
        else:
            finish()
            words = raw.split(None, 1)
            # TODO: the first word must be a valid YYYY-MM-DD calendar date
            cur = Transaction(words[0], words[1].strip() if len(words) > 1 else "", lineno)
    finish()
    return txns, errors
