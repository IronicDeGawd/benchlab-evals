# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
import unittest

from roomsched.intervals import Interval, overlaps, merge, gaps
from roomsched.schedule import Schedule, Conflict
from roomsched.report import day_report

I = Interval


class OverlapTests(unittest.TestCase):
    def test_adjacent_do_not_overlap(self):
        self.assertFalse(overlaps(I(540, 600), I(600, 660)))
        self.assertFalse(overlaps(I(600, 660), I(540, 600)))

    def test_partial_overlap(self):
        self.assertTrue(overlaps(I(540, 610), I(600, 660)))

    def test_contained_and_identical(self):
        self.assertTrue(overlaps(I(500, 700), I(550, 560)))
        self.assertTrue(overlaps(I(500, 700), I(500, 700)))


class MergeTests(unittest.TestCase):
    def test_touching_blocks_still_merge(self):
        self.assertEqual(merge([I(540, 600), I(600, 660)]), [I(540, 660)])

    def test_nested_keeps_outer_end(self):
        self.assertEqual(merge([I(540, 720), I(570, 600)]), [I(540, 720)])

    def test_unsorted_and_separate(self):
        self.assertEqual(merge([I(700, 760), I(540, 600), I(580, 620)]), [I(540, 620), I(700, 760)])

    def test_gaps_basic(self):
        self.assertEqual(gaps(I(480, 600), [I(500, 520), I(520, 540)]), [I(480, 500), I(540, 600)])


class ScheduleTests(unittest.TestCase):
    def test_back_to_back_allowed(self):
        s = Schedule()
        s.add("a", 540, 600)
        b = s.add("b", 600, 660)
        c = s.add("c", 480, 540)
        self.assertEqual([x.title for x in s.bookings()], ["c", "a", "b"])
        self.assertEqual((b.interval, c.interval), (I(600, 660), I(480, 540)))

    def test_real_conflict_still_raises(self):
        s = Schedule()
        a = s.add("a", 540, 600)
        with self.assertRaises(Conflict) as cm:
            s.add("b", 599, 660)
        self.assertEqual(cm.exception.existing, a)
        with self.assertRaises(Conflict):
            s.add("inside", 550, 560)
        self.assertEqual(len(s), 1)

    def test_ids_unique_after_cancel(self):
        s = Schedule()
        s.add("a", 540, 600)
        s.add("b", 600, 660)
        s.add("c", 660, 720)
        s.cancel(1)
        d = s.add("d", 720, 780)
        self.assertEqual(len(s), 3)
        self.assertEqual(sorted(b.title for b in s.bookings()), ["b", "c", "d"])
        self.assertEqual(s.get(3).title, "c")
        self.assertNotIn(d.id, (2, 3))

    def test_ids_never_reused(self):
        s = Schedule()
        a = s.add("a", 540, 600)
        s.cancel(a.id)
        b = s.add("b", 540, 600)
        self.assertNotEqual(a.id, b.id)
        self.assertEqual([x.id for x in (a, b)], [1, 2])

    def test_cancel_unknown(self):
        s = Schedule()
        with self.assertRaises(KeyError):
            s.cancel(7)

    def test_reschedule_to_touch_neighbour(self):
        s = Schedule()
        s.add("a", 540, 600)
        b = s.add("b", 660, 720)
        moved = s.reschedule(b.id, 600, 660)
        self.assertEqual(moved.id, b.id)
        self.assertEqual(s.get(b.id).interval, I(600, 660))

    def test_reschedule_conflict_restores_same_id(self):
        s = Schedule()
        s.add("a", 540, 600)
        b = s.add("b", 660, 720)
        with self.assertRaises(Conflict):
            s.reschedule(b.id, 590, 650)
        self.assertEqual(s.get(b.id), b)
        self.assertEqual(len(s), 2)

    def test_reschedule_over_itself(self):
        s = Schedule()
        a = s.add("a", 540, 600)
        s.reschedule(a.id, 570, 630)
        self.assertEqual(s.get(a.id).interval, I(570, 630))

    def test_reschedule_after_cancel_keeps_ids_distinct(self):
        s = Schedule()
        s.add("a", 540, 600)
        s.add("b", 600, 660)
        s.cancel(1)
        c = s.add("c", 700, 760)
        s.reschedule(c.id, 800, 860)
        self.assertEqual(sorted(b.title for b in s.bookings()), ["b", "c"])


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.s = Schedule()
        self.s.add("standup", 540, 570)
        self.s.add("review", 570, 660)
        self.s.add("long", 780, 960)

    def test_busy_blocks_merge_touching(self):
        self.assertEqual(self.s.busy_blocks(), [I(540, 660), I(780, 960)])

    def test_free_slots(self):
        self.assertEqual(self.s.free_slots(480, 1020), [I(480, 540), I(660, 780), I(960, 1020)])

    def test_free_slots_min_length(self):
        self.assertEqual(self.s.free_slots(480, 1020, min_length=70), [I(660, 780)])

    def test_booked_minutes_clipped(self):
        self.assertEqual(self.s.booked_minutes(600, 800), 60 + 20)

    def test_booked_minutes_touching_not_double_counted(self):
        self.assertEqual(self.s.booked_minutes(480, 1020), 120 + 180)


class ReportTests(unittest.TestCase):
    def test_report_exact(self):
        s = Schedule()
        s.add("standup", 540, 570)
        s.add("review", 570, 660)
        text = day_report(s, 480, 720)
        self.assertEqual(text, "Schedule 08:00-12:00\n"
                               "09:00-09:30  #1 standup\n"
                               "09:30-11:00  #2 review\n"
                               "Free: 08:00-09:00, 11:00-12:00\n"
                               "Booked: 120 min (50%)\n")

    def test_report_after_cancel_and_add(self):
        s = Schedule()
        s.add("a", 540, 600)
        s.add("b", 600, 660)
        s.cancel(1)
        s.add("c", 660, 720)
        text = day_report(s, 540, 720)
        self.assertIn("#2 b", text)
        self.assertIn("#3 c", text)
        self.assertTrue(text.endswith("Free: 09:00-10:00\nBooked: 120 min (66%)\n"))

    def test_report_full_day_free_none(self):
        s = Schedule()
        s.add("all", 480, 720)
        self.assertIn("Free: none\n", day_report(s, 480, 720))


if __name__ == "__main__":
    unittest.main()
