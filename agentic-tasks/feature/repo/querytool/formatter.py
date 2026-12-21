"""Text output: the canonical form of a query, and the result table."""
from .ast import Compare, And, Or


def quote(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def to_text(node):
    """Canonical query text: values always double-quoted, "and"/"or" lowercase,
    an Or inside an And wrapped in parentheses."""
    if isinstance(node, Compare):
        return "%s %s %s" % (node.field, node.op, quote(node.value))
    if isinstance(node, And):
        return " and ".join(
            "(%s)" % to_text(p) if isinstance(p, Or) else to_text(p) for p in node.parts
        )
    if isinstance(node, Or):
        return " or ".join(to_text(p) for p in node.parts)
    raise TypeError("unknown node %r" % (node,))


def render_table(rows, columns):
    """Header, a line of dashes, then one line per row; cells left-aligned and padded to the
    widest cell of the column, columns joined by two spaces, trailing spaces stripped."""
    widths = [len(c) for c in columns]
    for row in rows:
        for i, c in enumerate(columns):
            widths[i] = max(widths[i], len(row.get(c, "")))

    def line(cells):
        return "  ".join(c.ljust(w) for c, w in zip(cells, widths)).rstrip()

    out = [line(columns), line(["-" * w for w in widths])]
    out.extend(line([row.get(c, "") for c in columns]) for row in rows)
    return "\n".join(out) + "\n"
