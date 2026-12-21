"""Amounts are integers: whole cents."""
import re

_AMOUNT = re.compile(r"^[+-]?\d+(\.\d{1,2})?$")


def parse_cents(text):
    """'-45.2' -> -4520. Raises ValueError for anything that is not a valid amount."""
    if not _AMOUNT.match(text):
        raise ValueError(text)
    sign = -1 if text.startswith("-") else 1
    whole, _, frac = text.lstrip("+-").partition(".")
    return sign * (int(whole) * 100 + int((frac + "00")[:2]))


def format_cents(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return "%s%d.%02d" % (sign, cents // 100, cents % 100)
