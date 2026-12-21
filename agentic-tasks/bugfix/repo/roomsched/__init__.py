"""roomsched: a tiny meeting-room schedule library. Times are minutes since midnight."""
from .intervals import Interval, overlaps, merge
from .schedule import Schedule, Booking, Conflict
from .report import day_report
