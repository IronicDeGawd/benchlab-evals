# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Ground-truth checks for the harder set (CPU only):
  python3 -m unittest -v test_tasks_hard.py"""
import datetime, itertools, math, unittest

import run_quality as rq
import tasks_hard as th


class TestCoding(unittest.TestCase):
    def test_reference_solutions_pass(self):
        for tid, _prompt, ref, tests in th.CODING:
            ok, note = rq.run_tests(ref, tests)
            self.assertTrue(ok, f"{tid}: {note}")

    def test_stubs_fail(self):
        for tid, _prompt, _ref, tests in th.CODING:
            ok, _ = rq.run_tests(f"def {tid}(*a, **k):\n    return None\n", tests)
            self.assertFalse(ok, tid)

    def test_function_names_match_prompts(self):
        for tid, prompt, ref, _tests in th.CODING:
            self.assertIn(f"`{tid}(", prompt)
            self.assertIn(f"def {tid}(", ref)

    def test_slow_or_subtly_wrong_solutions_fail(self):
        tests = {t[0]: t[3] for t in th.CODING}
        cases = {
            "count_inversions": "def count_inversions(a):\n    return sum(a[i] > a[j] for i in range(len(a)) for j in range(i + 1, len(a)))\n",
            "largest_rectangle": ("def largest_rectangle(h):\n    best = 0\n    for i in range(len(h)):\n        m = h[i]\n"
                                  "        for j in range(i, len(h)):\n            m = min(m, h[j]); best = max(best, m * (j - i + 1))\n    return best\n"),
            "calc": "def calc(expr):\n    if not expr.strip(): raise ValueError\n    try: return int(eval(expr.replace('/', '//')))\n    except Exception: raise ValueError\n",
            "roman_to_int": ("def roman_to_int(s):\n    v = {'I':1,'V':5,'X':10,'L':50,'C':100,'D':500,'M':1000}\n    t = 0\n"
                             "    for i, c in enumerate(s):\n        t += -v[c] if i + 1 < len(s) and v[s[i+1]] > v[c] else v[c]\n    return t\n"),
            "topo_order": ("def topo_order(n, edges):\n    from graphlib import TopologicalSorter, CycleError\n"
                           "    ts = TopologicalSorter({i: set() for i in range(n)})\n    for a, b in edges: ts.add(b, a)\n"
                           "    try: return list(ts.static_order())\n    except CycleError: return None\n"),
            "text_justify": ("def text_justify(words, width):\n    out, cur = [], ''\n    for w in words:\n"
                             "        if cur and len(cur) + 1 + len(w) > width:\n            out.append(cur.ljust(width)); cur = w\n"
                             "        else: cur = (cur + ' ' + w).strip()\n    if cur: out.append(cur.ljust(width))\n    return out\n"),
        }
        for tid, code in cases.items():
            self.assertFalse(rq.run_tests(code, tests[tid])[0], tid)


class TestLogic(unittest.TestCase):
    def test_answers_recomputed(self):
        want = {}
        ways = [1] + [0] * 100
        for c in (1, 5, 10, 25, 50):
            for v in range(c, 101):
                ways[v] += ways[v - c]
        want["coin_ways"] = ways[100]
        want["power_mod"] = "%03d" % pow(7, 2026, 1000)
        want["no_adjacent_a"] = sum("AA" not in "".join(s) for s in itertools.product("ABC", repeat=8))
        want["prime_sum"] = sum(n for n in range(2, 200) if all(n % d for d in range(2, int(n ** 0.5) + 1)))
        self.assertEqual(datetime.date(2000, 3, 1).strftime("%A"), "Wednesday")
        want["weekday_century"] = datetime.date(2100, 3, 1).strftime("%A").lower()
        want["crt"] = next(n for n in range(1, 2000) if n % 7 == 3 and n % 11 == 5 and n % 13 == 8)
        want["trailing_zeros"] = len(str(math.factorial(1000))) - len(str(math.factorial(1000)).rstrip("0"))
        want["grid_paths"] = math.comb(12, 6) - math.comb(6, 3) ** 2
        want["has_digit_3"] = sum("3" in str(n) for n in range(1, 10001))
        want["derangements"] = sum(all(p[i] != i for i in range(7)) for p in itertools.permutations(range(7)))
        want["divisors"] = sum(2 if d * d != 720720 else 1 for d in range(1, int(720720 ** 0.5) + 1) if 720720 % d == 0)
        want["handshake_parity"] = sum(sum(i + 1 for i in range(12) if m >> i & 1) % 3 == 0 for m in range(1 << 12))
        self.assertEqual(set(want), {t[0] for t in th.LOGIC})
        for tid, _q, accepted in th.LOGIC:
            self.assertEqual(rq.norm(accepted[0]), rq.norm(str(want[tid])), tid)
            self.assertTrue(rq.score_logic("so\nANSWER: %s" % want[tid], accepted)[0], tid)


if __name__ == "__main__":
    unittest.main()
