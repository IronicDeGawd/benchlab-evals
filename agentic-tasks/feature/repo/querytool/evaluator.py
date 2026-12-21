"""Evaluates a query tree against one record (a dict of str -> str)."""
import re

from .ast import Compare, And, Or

_NUMBER = re.compile(r"^-?\d+(\.\d+)?$")


def _num(s):
    return float(s) if _NUMBER.match(s) else None


def values_equal(a, b):
    """Numbers compare numerically ("02" equals 2), everything else as exact strings."""
    na, nb = _num(a), _num(b)
    if na is not None and nb is not None:
        return na == nb
    return a == b


def _order(a, b):
    na, nb = _num(a), _num(b)
    if na is not None and nb is not None:
        return (na > nb) - (na < nb)
    return (a > b) - (a < b)


def _compare(op, left, right):
    if op == "=":
        return values_equal(left, right)
    if op == "!=":
        return not values_equal(left, right)
    c = _order(left, right)
    return {"<": c < 0, ">": c > 0, "<=": c <= 0, ">=": c >= 0}[op]


def evaluate(node, record):
    """A comparison against a field the record does not have is false (even for !=)."""
    if isinstance(node, Compare):
        if node.field not in record:
            return False
        return _compare(node.op, record[node.field], node.value)
    if isinstance(node, And):
        return all(evaluate(p, record) for p in node.parts)
    if isinstance(node, Or):
        return any(evaluate(p, record) for p in node.parts)
    raise TypeError("unknown node %r" % (node,))
