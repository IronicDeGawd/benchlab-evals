"""The report commands. Each takes valid transactions and returns the output lines."""
from .money import format_cents


def balance(txns, prefix=None):
    # TODO: PREFIX filtering, --all, --from/--to (see SPEC.md); only the plain report works so far
    totals = {}
    for t in txns:
        for p in t.postings:
            totals[p.account] = totals.get(p.account, 0) + p.cents
    rows = sorted((a, c) for a, c in totals.items() if c != 0)
    if not rows:
        return []
    lines = ["%12s  %s" % (format_cents(c), a) for a, c in rows]
    lines.append("-" * 12)
    lines.append("%12s" % format_cents(sum(c for _, c in rows)))
    return lines


def register(txns, account):
    # TODO
    raise NotImplementedError


def check(txns):
    # TODO
    raise NotImplementedError
