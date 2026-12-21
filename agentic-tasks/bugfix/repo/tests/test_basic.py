import unittest

from roomsched import Interval, Schedule, Conflict, merge, overlaps, day_report
from roomsched.timefmt import parse_time, format_time


class TimeFmt(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(parse_time("09:30"), 570)
        self.assertEqual(format_time(570), "09:30")

    def test_bad(self):
        with self.assertRaises(ValueError):
            parse_time("9h")


class Basics(unittest.TestCase):
    def test_disjoint(self):
        self.assertFalse(overlaps(Interval(540, 600), Interval(660, 720)))

    def test_real_overlap(self):
        self.assertTrue(overlaps(Interval(540, 630), Interval(600, 660)))

    def test_merge_overlapping(self):
        self.assertEqual(merge([Interval(10, 30), Interval(20, 40)]), [Interval(10, 40)])

    def test_add_and_conflict(self):
        s = Schedule()
        s.add("standup", 540, 600)
        with self.assertRaises(Conflict):
            s.add("clash", 570, 630)

    def test_report_runs(self):
        s = Schedule()
        s.add("standup", 540, 600)
        self.assertIn("standup", day_report(s, 480, 1020))


if __name__ == "__main__":
    unittest.main()
