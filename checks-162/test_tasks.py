# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Ground-truth checks for the quality set (CPU only):
  python3 -m unittest -v test_tasks.py"""
import unittest

import run_quality as rq
import tasks


class TestCoding(unittest.TestCase):
    def test_reference_solutions_pass(self):
        for tid, _prompt, ref, tests in tasks.CODING:
            ok, note = rq.run_tests(ref, tests)
            self.assertTrue(ok, f"{tid}: {note}")

    def test_wrong_solutions_fail(self):
        for tid, _prompt, _ref, tests in tasks.CODING:
            ok, _ = rq.run_tests(f"def {self.name(tid)}(*a, **k):\n    return None\n", tests)
            self.assertFalse(ok, tid)

    @staticmethod
    def name(tid):
        return {"shortest_path": "shortest_path"}.get(tid, tid)

    def test_function_names_match_prompts(self):
        for tid, prompt, ref, _tests in tasks.CODING:
            self.assertIn(f"`{tid}(", prompt)
            self.assertIn(f"def {tid}(", ref)

    def test_subtly_wrong_solutions_fail(self):
        tests = {t[0]: t[3] for t in tasks.CODING}
        linear = "def first_index(a, x):\n    for i, v in enumerate(a):\n        if v == x: return i\n    return -1\n"
        floor = ("def eval_rpn(tokens):\n    st = []\n    for t in tokens:\n        if t in '+-*/' and len(t) == 1:\n"
                 "            b, a = st.pop(), st.pop()\n            st.append({'+': a+b, '-': a-b, '*': a*b, '/': a//b}[t])\n"
                 "        else: st.append(int(t))\n    return st[0]\n")
        untouched = "def merge_intervals(x):\n    return sorted(x)\n"
        for tid, code in (("first_index", linear), ("eval_rpn", floor), ("merge_intervals", untouched)):
            self.assertFalse(rq.run_tests(code, tests[tid])[0], tid)

    def test_code_extraction(self):
        self.assertEqual(rq.extract_code("text\n```python\nA\n```\nmore\n```python\nB\n```\n"), "B\n")
        self.assertEqual(rq.extract_code("```\nC\n```"), "C\n")
        self.assertEqual(rq.extract_code("def f(): pass"), "def f(): pass")

    def test_sandbox_stops_runaway_code(self):
        ok, note = rq.run_tests("def f():\n    while True: pass\n", "f()")
        self.assertFalse(ok)


class TestLogic(unittest.TestCase):
    def test_answers(self):
        self.assertEqual(17 * 23 + 19 * 31, 980)
        self.assertEqual(sum(1 for n in range(1, 201) if (n % 3 == 0) != (n % 5 == 0)), 80)
        self.assertEqual(sum(int(c) for c in str(2 ** 15)), 26)
        self.assertEqual("".join(str(n) for n in range(1, 101)).count("7"), 20)
        self.assertEqual(sum(1 for n in range(100, 1000) if len(set(str(n))) == 3), 648)
        self.assertEqual("strawberry raspberry".count("r"), 6)
        self.assertEqual(["mon", "tue", "wed", "thu", "fri", "sat", "sun"][(2 + 100) % 7], "fri")
        self.assertEqual((9 * 60 + 40 + 155) // 60, 12)
        self.assertEqual((9 * 60 + 40 + 155) % 60, 15)
        self.assertEqual(0.15 * 240 + 90 * 2 / 3, 96)
        self.assertEqual(6 * 12, 72)   # perimeter 36, l = 2w -> w 6, l 12
        self.assertEqual(6 * 7, 42)    # n(n+1): 2 6 12 20 30 42
        got = {t[0]: t[2] for t in tasks.LOGIC}
        for tid, want in (("arith_mix", "980"), ("div_3_or_5", "80"), ("digit_sum", "26"), ("count_sevens", "20"),
                          ("distinct_digits", "648"), ("count_letters", "6"), ("weekday", "friday"),
                          ("train_time", "12:15"), ("percent_mix", "96"), ("rectangle", "72"), ("sequence", "42"),
                          ("heights", "alice")):
            self.assertEqual(got[tid], [want])

    def test_scoring(self):
        self.assertTrue(rq.score_logic("so...\nANSWER: 980", ["980"])[0])
        self.assertTrue(rq.score_logic("ANSWER: 1\nwait\n**ANSWER: Friday.**", ["friday"])[0])
        self.assertTrue(rq.score_logic("answer: 12:15", ["12:15"])[0])
        self.assertFalse(rq.score_logic("it is 980", ["980"])[0])
        self.assertFalse(rq.score_logic("ANSWER: 981", ["980"])[0])
        self.assertFalse(rq.score_logic("ANSWER: 80 or 81", ["80"])[0])


class TestNeedle(unittest.TestCase):
    def test_prompt_holds_three_codes_and_asks_for_east(self):
        for _tid, depth, pos in tasks.NEEDLES:
            p = tasks.needle_prompt(depth, pos)
            for gate, code in tasks.GATES.items():
                self.assertEqual(p.count(f"the {gate} gate is {code}"), 1)
            at = p.index(tasks.GATES["east"]) / len(p)
            self.assertAlmostEqual(at, pos, delta=0.03)
            self.assertTrue(p.rstrip().endswith("ANSWER: <code>"))


if __name__ == "__main__":
    unittest.main()
