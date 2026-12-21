"""A single room's bookings."""
from dataclasses import dataclass

from .intervals import Interval, overlaps, merge, gaps, clipped_length


class Conflict(Exception):
    def __init__(self, wanted, existing):
        super().__init__("%d-%d conflicts with booking #%d" % (wanted.start, wanted.end, existing.id))
        self.wanted = wanted
        self.existing = existing


@dataclass(frozen=True)
class Booking:
    id: int
    title: str
    interval: Interval


class Schedule:
    def __init__(self):
        self._bookings = {}

    def __len__(self):
        return len(self._bookings)

    def _check_free(self, iv):
        for b in self._bookings.values():
            if overlaps(b.interval, iv):
                raise Conflict(iv, b)

    def add(self, title, start, end):
        """Book [start, end). Raises Conflict if it overlaps an existing booking."""
        iv = Interval(start, end)
        self._check_free(iv)
        booking = Booking(len(self._bookings) + 1, title, iv)
        self._bookings[booking.id] = booking
        return booking

    def get(self, booking_id):
        return self._bookings[booking_id]

    def cancel(self, booking_id):
        """Remove and return a booking. Raises KeyError for an unknown id."""
        return self._bookings.pop(booking_id)

    def reschedule(self, booking_id, start, end):
        """Move a booking, keeping its id and title. On Conflict nothing changes."""
        old = self._bookings.pop(booking_id)
        try:
            iv = Interval(start, end)
            self._check_free(iv)
        except Exception:
            self._bookings[old.id] = old
            raise
        new = Booking(old.id, old.title, iv)
        self._bookings[new.id] = new
        return new

    def bookings(self):
        """All bookings ordered by start time (ties by id)."""
        return sorted(self._bookings.values(), key=lambda b: (b.interval.start, b.id))

    def busy_blocks(self):
        return merge(b.interval for b in self._bookings.values())

    def free_slots(self, day_start, day_end, min_length=1):
        window = Interval(day_start, day_end)
        return [g for g in gaps(window, self.busy_blocks()) if g.length >= min_length]

    def booked_minutes(self, day_start, day_end):
        return clipped_length(Interval(day_start, day_end), self.busy_blocks())
