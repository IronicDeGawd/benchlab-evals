"""Plain-text day report."""
from .intervals import Interval
from .timefmt import format_time


def _span(iv):
    return "%s-%s" % (format_time(iv.start), format_time(iv.end))


def day_report(schedule, day_start, day_end):
    window = Interval(day_start, day_end)
    lines = ["Schedule %s" % _span(window)]
    for b in schedule.bookings():
        if b.interval.end > day_start and b.interval.start < day_end:
            lines.append("%s  #%d %s" % (_span(b.interval), b.id, b.title))
    free = schedule.free_slots(day_start, day_end)
    lines.append("Free: " + (", ".join(_span(g) for g in free) if free else "none"))
    booked = schedule.booked_minutes(day_start, day_end)
    lines.append("Booked: %d min (%d%%)" % (booked, booked * 100 // window.length))
    return "\n".join(lines) + "\n"
