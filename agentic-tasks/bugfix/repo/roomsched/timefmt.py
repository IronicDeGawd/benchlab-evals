"""Conversion between 'HH:MM' strings and minutes since midnight."""


def parse_time(text):
    try:
        hh, mm = text.split(":")
        h, m = int(hh), int(mm)
    except ValueError:
        raise ValueError("bad time: %r" % (text,)) from None
    if not (0 <= h <= 24 and 0 <= m < 60) or (h == 24 and m != 0):
        raise ValueError("bad time: %r" % (text,))
    return h * 60 + m


def format_time(minutes):
    if not 0 <= minutes <= 24 * 60:
        raise ValueError("minutes out of range: %r" % (minutes,))
    return "%02d:%02d" % divmod(minutes, 60)
