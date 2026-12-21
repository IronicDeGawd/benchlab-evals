# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Ground-truth checks for the algorithm set (CPU only):
  python3 -m unittest -v test_tasks_algo.py
(a) every reference passes its hidden tests through run_quality.run_tests, in under 5 s;
(b) a constant-returning stub fails;
(c) a correct-but-slow naive solution passes the small part of the hidden tests (so it is correct) and fails the
    whole test (so the size case bites)."""
import os, sys, time, unittest
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
RQ_DIR = os.environ.get("RQ_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "checks-162"))
os.environ["QSET_MODULE"] = "tasks_algo"
sys.path.insert(0, RQ_DIR)
sys.path.insert(0, HERE)

import run_quality as rq
import tasks_algo as ta

MARK = "# ---- size"

NAIVE = {
    "common_substrings_window": r"""
def common_substrings_window(a, b, lo, hi):
    sa = {a[i:j] for i in range(len(a)) for j in range(i + 1, min(len(a), i + hi) + 1)}
    sb = {b[i:j] for i in range(len(b)) for j in range(i + 1, min(len(b), i + hi) + 1)}
    return sum(1 for t in sa & sb if len(t) >= lo)
""",
    "offline_connectivity": r"""
def offline_connectivity(n, ops):
    adj = {}; out = []
    for k, u, v in ops:
        if k == "add":
            adj.setdefault(u, set()).add(v); adj.setdefault(v, set()).add(u)
        elif k == "del":
            adj[u].discard(v); adj[v].discard(u)
        else:
            seen = {u}; st = [u]
            while st:
                x = st.pop()
                for y in adj.get(x, ()):
                    if y not in seen:
                        seen.add(y); st.append(y)
            out.append(v in seen)
    return out
""",
    "kth_wrapped_pair_sum": r"""
def kth_wrapped_pair_sum(a, b, m, k):
    return sorted((x + y) % m for x in a for y in b)[k - 1]
""",
    "max_closure_profit": r"""
def max_closure_profit(profit, requires):
    n = len(profit); need = [0] * n
    for i, j in requires:
        need[i] |= 1 << j
    best = 0
    for mask in range(1 << n):
        tot = 0; ok = True
        for i in range(n):
            if mask >> i & 1:
                if need[i] & ~mask:
                    ok = False; break
                tot += profit[i]
        if ok and tot > best:
            best = tot
    return best
""",
    "tile_domino_square": r"""
def tile_domino_square(grid):
    h = len(grid); w = len(grid[0])
    occ = [[ch == '#' for ch in row] for row in grid]
    def go(i):
        while i < h * w and occ[i // w][i % w]:
            i += 1
        if i == h * w:
            return 1
        r, c = divmod(i, w); t = 0
        right = c + 1 < w and not occ[r][c + 1]
        down = r + 1 < h and not occ[r + 1][c]
        def put(cells, v):
            for x, y in cells: occ[x][y] = v
        if right:
            cs = [(r, c), (r, c + 1)]; put(cs, True); t += go(i + 1); put(cs, False)
        if down:
            cs = [(r, c), (r + 1, c)]; put(cs, True); t += go(i + 1); put(cs, False)
        if right and down and not occ[r + 1][c + 1]:
            cs = [(r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1)]; put(cs, True); t += go(i + 1); put(cs, False)
        return t
    return go(0) % 998244353
""",
    "count_multiples_digit_sum": r"""
def count_multiples_digit_sum(lo, hi, a, b):
    return sum(1 for x in range(lo, hi + 1) if x % a == 0 and sum(map(int, str(x))) % b == 0)
""",
    "count_safe_strings": r"""
def count_safe_strings(k, patterns, n):
    MOD = 10 ** 9 + 7
    L = max(map(len, patterns)); cur = {"": 1}
    for _ in range(n):
        nx = {}
        for s, c in cur.items():
            for ch in "abcd"[:k]:
                t = s + ch
                if any(t.endswith(p) for p in patterns):
                    continue
                t = t[-(L - 1):] if L > 1 else ""
                nx[t] = (nx.get(t, 0) + c) % MOD
        cur = nx
    return sum(cur.values()) % MOD
""",
    "min_squared_split": r"""
def min_squared_split(a, k):
    n = len(a); P = [0]
    for x in a: P.append(P[-1] + x)
    INF = float("inf"); prev = [0] + [INF] * n
    for _ in range(k):
        cur = [INF] * (n + 1)
        for i in range(1, n + 1):
            cur[i] = min(prev[j] + (P[i] - P[j]) ** 2 for j in range(i))
        prev = cur
    return prev[n]
""",
}


class TestAlgo(unittest.TestCase):
    def test_module_shape(self):
        import tasks_hard
        self.assertIs(rq.tasks, ta)
        self.assertEqual(ta.CODE_RULES, tasks_hard.CODE_RULES)
        self.assertEqual(ta.LOGIC_RULES, tasks_hard.LOGIC_RULES)
        self.assertEqual((ta.LOGIC, ta.NEEDLES), ([], []))
        self.assertEqual(len(ta.CODING), 8)
        used = {t[0] for t in __import__("tasks").CODING} | {t[0] for t in tasks_hard.CODING}
        for tid, prompt, ref, tests in ta.CODING:
            self.assertNotIn(tid, used)
            self.assertIn(f"`{tid}(", prompt)
            self.assertIn(f"def {tid}(", ref)
            self.assertIn(MARK, tests)
            self.assertIn(tid, NAIVE)

    def test_reference_solutions_pass(self):
        def one(t):
            t0 = time.time()
            ok, note = rq.run_tests(t[2], t[3])
            return t[0], ok, note, time.time() - t0
        for tid, ok, note, secs in map(one, ta.CODING):
            print(f"  ref {tid}: {secs:.1f}s {note}")
            self.assertTrue(ok, f"{tid}: {note}")
            self.assertLess(secs, 5.5, f"{tid} reference too slow")

    def test_stubs_fail(self):
        for tid, _p, _r, tests in ta.CODING:
            ok, _ = rq.run_tests(f"def {tid}(*a, **k):\n    return 0\n", tests)
            self.assertFalse(ok, tid)

    def test_naive_correct_small_but_fails_size(self):
        tests = {t[0]: t[3] for t in ta.CODING}
        def one(tid):
            small = tests[tid].split(MARK)[0]
            ok_small, note_small = rq.run_tests(NAIVE[tid], small)
            ok_full, note_full = rq.run_tests(NAIVE[tid], tests[tid])
            return tid, ok_small, note_small, ok_full, note_full
        with ThreadPoolExecutor(8) as ex:
            for tid, ok_small, note_small, ok_full, note_full in ex.map(one, list(NAIVE)):
                print(f"  naive {tid}: small={note_small} full={note_full}")
                self.assertTrue(ok_small, f"{tid}: naive must pass the small part ({note_small})")
                self.assertFalse(ok_full, f"{tid}: naive passed the size test")


if __name__ == "__main__":
    unittest.main()
