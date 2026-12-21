"""Half-open time intervals [start, end) measured in minutes."""
from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Interval:
    start: int
    end: int

    def __post_init__(self):
        if self.start >= self.end:
            raise ValueError("empty or reversed interval: %r-%r" % (self.start, self.end))

    @property
    def length(self):
        return self.end - self.start


def overlaps(a, b):
    """True if the two intervals share at least one minute."""
    return a.start <= b.end and b.start <= a.end


def merge(intervals):
    """Collapse overlapping or touching intervals into a sorted list of blocks."""
    out = []
    for iv in sorted(intervals):
        if out and overlaps(out[-1], iv):
            last = out[-1]
            out[-1] = Interval(last.start, max(last.end, iv.end))
        else:
            out.append(iv)
    return out


def gaps(window, busy):
    """Free intervals inside `window` that are not covered by any interval in `busy`."""
    free = []
    cursor = window.start
    for block in merge(busy):
        if block.end <= cursor:
            continue
        if block.start >= window.end:
            break
        if block.start > cursor:
            free.append(Interval(cursor, block.start))
        cursor = max(cursor, block.end)
    if cursor < window.end:
        free.append(Interval(cursor, window.end))
    return free


def clipped_length(window, blocks):
    """Total minutes of `blocks` (already merged) that fall inside `window`."""
    total = 0
    for b in blocks:
        lo, hi = max(b.start, window.start), min(b.end, window.end)
        if hi > lo:
            total += hi - lo
    return total
