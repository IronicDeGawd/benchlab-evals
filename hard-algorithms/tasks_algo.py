# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Hard checkable algorithm set (2026-12-20): 8 Python functions, each needing two ideas combined or a non-obvious
reduction (suffix automaton + window counting, segment tree over time + rollback DSU, binary search on a wrapped pair
count, min-cut closure, broken-profile DP with two tile shapes, digit DP with a coupled modulus and digit sum,
Aho-Corasick + matrix power, Aliens trick with a convex hull on a squared-sum split). Every task has a size test that a naive method cannot
finish in the sandbox's 20 s and hidden tests that compare the function with a brute force on random small inputs.
Same shape as tasks_hard.py, so run_quality.py runs it with QSET_MODULE=tasks_algo (only 'coding' tasks exist).
test_tasks_algo.py proves the references pass, stubs and naive methods fail."""
import textwrap

CODE_RULES = ("Write a Python 3 function. Standard library only. Reply with one ```python code block that defines the "
              "function (helper functions are allowed) and nothing else: no examples, no tests, no explanation.\n\n")


def _wrap(defs, small, size):
    """Hidden tests = helpers + a small randomized part + a size part, split at the '# ---- size' marker.
    Everything runs inside functions so test variables cannot clash with the candidate's helper names."""
    ind = lambda s: textwrap.indent(s.strip("\n"), "    ") + "\n"
    return (defs.strip("\n") + "\n\ndef _t_small():\n" + ind(small) + "\ndef _t_size():\n" + ind(size) +
            "\n_t_small()\n# ---- size\n_t_size()\n")


# id, prompt, reference solution, test code (uses the function; raises AssertionError on a wrong result)
CODING = [
    ("common_substrings_window",
     "`common_substrings_window(a, b, lo, hi)`: `a` and `b` are non-empty strings of lowercase letters (each up to "
     "100,000 characters); `lo` and `hi` are integers with 1 <= lo <= hi <= 10**9. Return the number of DISTINCT "
     "strings t with lo <= len(t) <= hi that occur as a contiguous substring of `a` and also as a contiguous "
     "substring of `b`. Each distinct string counts once, however often it occurs. It must be fast for 100,000-"
     "character inputs.",
     r"""def common_substrings_window(a, b, lo, hi):
    s = a + "{" + b
    na = len(a)
    nxt = [{}]; link = [-1]; ln = [0]; fa = [0]; fb = [0]
    last = 0
    for i, ch in enumerate(s):
        cur = len(ln)
        ln.append(ln[last] + 1); link.append(0); nxt.append({})
        fa.append(1 if i < na else 0); fb.append(1 if i > na else 0)
        p = last
        while p != -1 and ch not in nxt[p]:
            nxt[p][ch] = cur
            p = link[p]
        if p == -1:
            link[cur] = 0
        else:
            q = nxt[p][ch]
            if ln[p] + 1 == ln[q]:
                link[cur] = q
            else:
                c = len(ln)
                ln.append(ln[p] + 1); link.append(link[q]); nxt.append(dict(nxt[q])); fa.append(0); fb.append(0)
                while p != -1 and nxt[p].get(ch) == q:
                    nxt[p][ch] = c
                    p = link[p]
                link[q] = link[cur] = c
        last = cur
    order = sorted(range(1, len(ln)), key=ln.__getitem__, reverse=True)
    for v in order:
        u = link[v]
        fa[u] |= fa[v]; fb[u] |= fb[v]
    total = 0
    for v in range(1, len(ln)):
        if fa[v] and fb[v]:
            x = max(lo, ln[link[v]] + 1); y = min(hi, ln[v])
            if y >= x:
                total += y - x + 1
    return total
""",
     _wrap(r"""
import random
def _t_brute(a, b, lo, hi):
    sa = {a[i:j] for i in range(len(a)) for j in range(i + 1, len(a) + 1)}
    sb = {b[i:j] for i in range(len(b)) for j in range(i + 1, len(b) + 1)}
    return sum(1 for t in sa & sb if lo <= len(t) <= hi)
def _t_windows(a, b, lo, hi):
    tot = 0
    for L in range(lo, hi + 1):
        tot += len({a[i:i + L] for i in range(len(a) - L + 1)} & {b[i:i + L] for i in range(len(b) - L + 1)})
    return tot
def _t_ab(n, m, lo, hi):
    h = min(hi, 2 * m)
    return max(0, h - lo + 1) * 2 - (1 if h == 2 * m and h >= lo else 0)
""", r"""
assert common_substrings_window("abc", "bcd", 1, 10) == 3
assert common_substrings_window("aaaa", "aa", 2, 2) == 1
assert common_substrings_window("abc", "xyz", 1, 5) == 0
assert common_substrings_window("ab", "ab", 3, 9) == 0
assert common_substrings_window("ab", "ab", 1, 1) == 2
random.seed(5)
for _ in range(400):
    alpha = random.choice(["ab", "abc", "abcd"])
    a = "".join(random.choice(alpha) for _ in range(random.randint(1, 14)))
    b = "".join(random.choice(alpha) for _ in range(random.randint(1, 14)))
    lo = random.randint(1, 8); hi = random.randint(lo, 20)
    assert common_substrings_window(a, b, lo, hi) == _t_brute(a, b, lo, hi), (a, b, lo, hi)
""", r"""
random.seed(6)
A = "a" * 100000
for lo, hi, want in ((1, 10**9, 70000), (100, 69999, 69900), (70001, 10**9, 0), (50000, 50000, 1)):
    assert common_substrings_window(A, "a" * 70000, lo, hi) == want, (lo, hi)
P = "ab" * 50000
for b in ("ab" * 30000, "ba" * 30000):
    for lo, hi in ((1, 10**9), (7, 59999), (60000, 60000), (1, 1), (59000, 10**9)):
        assert common_substrings_window(P, b, lo, hi) == _t_ab(0, 30000, lo, hi), (b[:2], lo, hi)
a = "".join(random.choice("ab") for _ in range(100000))
b = "".join(random.choice("ab") for _ in range(100000))
assert common_substrings_window(a, b, 14, 16) == _t_windows(a, b, 14, 16)
a = "".join(random.choice("abc") for _ in range(100000))
b = "".join(random.choice("abc") for _ in range(100000))
assert common_substrings_window(a, b, 9, 10) == _t_windows(a, b, 9, 10)
""")),

    ("offline_connectivity",
     "`offline_connectivity(n, ops)`: an undirected graph on nodes 0..n-1 starts with no edges. `ops` is a list of "
     "tuples applied in order: `(\"add\", u, v)` adds the edge {u, v} (u != v, and that edge is not currently "
     "present); `(\"del\", u, v)` removes the edge {u, v} (it is currently present); `(\"conn\", u, v)` asks whether "
     "u and v are connected right now by a path of present edges (a node is connected to itself). Return a list of "
     "booleans, one per \"conn\" op in order. n and len(ops) can be up to 100,000, and the same edge may be added "
     "and removed many times.",
     r"""def offline_connectivity(n, ops):
    m = len(ops)
    if m == 0:
        return []
    size = 1
    while size < m:
        size *= 2
    seg = [None] * (2 * size)
    def put(l, r, e):
        l += size; r += size
        while l < r:
            if l & 1:
                if seg[l] is None: seg[l] = []
                seg[l].append(e); l += 1
            if r & 1:
                r -= 1
                if seg[r] is None: seg[r] = []
                seg[r].append(e)
            l >>= 1; r >>= 1
    start = {}
    for t, (k, u, v) in enumerate(ops):
        key = (u, v) if u < v else (v, u)
        if k == "add":
            start[key] = t
        elif k == "del":
            put(start.pop(key), t, key)
    for key, t in start.items():
        put(t, m, key)
    parent = list(range(n)); sz = [1] * n
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    res = {}
    def dfs(node):
        applied = []
        for u, v in (seg[node] or ()):
            a, b = find(u), find(v)
            if a != b:
                if sz[a] < sz[b]:
                    a, b = b, a
                parent[b] = a; sz[a] += sz[b]; applied.append(b)
        if node >= size:
            t = node - size
            if t < m and ops[t][0] == "conn":
                res[t] = find(ops[t][1]) == find(ops[t][2])
        else:
            dfs(2 * node); dfs(2 * node + 1)
        for b in reversed(applied):
            a = parent[b]; sz[a] -= sz[b]; parent[b] = b
    dfs(1)
    return [res[t] for t in range(m) if ops[t][0] == "conn"]
""",
     _wrap(r"""
import random, bisect
def _t_brute(n, ops):
    present = set(); out = []
    for k, u, v in ops:
        key = (min(u, v), max(u, v))
        if k == "add":
            present.add(key)
        elif k == "del":
            present.discard(key)
        else:
            adj = {}
            for x, y in present:
                adj.setdefault(x, []).append(y); adj.setdefault(y, []).append(x)
            seen = {u}; st = [u]
            while st:
                x = st.pop()
                for y in adj.get(x, ()):
                    if y not in seen:
                        seen.add(y); st.append(y)
            out.append(v in seen)
    return out
""", r"""
assert offline_connectivity(3, []) == []
assert offline_connectivity(3, [("conn", 0, 0), ("conn", 0, 1)]) == [True, False]
ops = [("add", 0, 1), ("add", 1, 2), ("conn", 0, 2), ("del", 1, 2), ("conn", 0, 2), ("add", 2, 1), ("conn", 2, 0),
       ("del", 0, 1), ("conn", 0, 2), ("conn", 1, 2)]
assert offline_connectivity(3, ops) == [True, False, True, False, True]
random.seed(21)
for _ in range(400):
    n = random.randint(2, 8)
    present = set(); ops = []
    for _ in range(random.randint(1, 40)):
        r = random.random()
        u, v = random.sample(range(n), 2)
        key = (min(u, v), max(u, v))
        if r < 0.35 and key not in present:
            present.add(key); ops.append(("add", u, v))
        elif r < 0.6 and present:
            key = random.choice(sorted(present)); present.discard(key)
            ops.append(("del",) + (key if random.random() < .5 else key[::-1]))
        else:
            ops.append(("conn", random.randrange(n), random.randrange(n)))
    assert offline_connectivity(n, ops) == _t_brute(n, ops), (n, ops)
""", r"""
random.seed(22)
n = 20000
ops = [("add", i, i + 1) for i in range(n - 1)]
missing = []   # sorted indices i of absent edges (i, i + 1)
want = []
for _ in range(30000):
    r = random.random()
    if r < 0.0015:
        if missing and random.random() < 0.5:
            i = missing.pop(random.randrange(len(missing)))
            ops.append(("add", i + 1, i) if random.random() < .5 else ("add", i, i + 1))
        else:
            i = random.randrange(n - 1)
            if i in missing:
                continue
            bisect.insort(missing, i)
            ops.append(("del", i, i + 1))
    else:
        u = random.randrange(n)
        v = u + random.randint(-50, 50) if random.random() < .5 else random.randrange(n)
        v = min(max(v, 0), n - 1)
        ops.append(("conn", u, v))
        lo, hi = min(u, v), max(u, v)
        want.append(bisect.bisect_left(missing, hi) - bisect.bisect_left(missing, lo) == 0)
assert sum(want) > 1000 and not all(want)
assert offline_connectivity(n, ops) == want
""")),

    ("kth_wrapped_pair_sum",
     "`kth_wrapped_pair_sum(a, b, m, k)`: `a` and `b` are non-empty lists of integers, every element in the range "
     "0 to m-1, and m is an integer from 1 to 10**9. Consider all len(a)*len(b) pairs (a[i], b[j]) and the value "
     "(a[i] + b[j]) % m of each pair; equal values from different pairs all count. Sort these values in "
     "non-decreasing order and return the k-th one (k = 1 is the smallest; 1 <= k <= len(a)*len(b)). Both lists can "
     "hold 30,000 elements, so the pairs cannot be listed.",
     r"""def kth_wrapped_pair_sum(a, b, m, k):
    from bisect import bisect_left, bisect_right
    b = sorted(b)
    def count(x):
        tot = 0
        for ai in a:
            if x >= ai:
                tot += bisect_right(b, x - ai)
            tot += bisect_right(b, m + x - ai) - bisect_left(b, m - ai)
        return tot
    lo, hi = 0, m - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if count(mid) >= k:
            hi = mid
        else:
            lo = mid + 1
    return lo
""",
     _wrap(r"""
import random, itertools
def _t_brute(a, b, m, k):
    return sorted((x + y) % m for x in a for y in b)[k - 1]
""", r"""
assert kth_wrapped_pair_sum([1, 2], [3], 5, 1) == 0
assert kth_wrapped_pair_sum([1, 2], [3], 5, 2) == 4
assert kth_wrapped_pair_sum([0], [0], 1, 1) == 0
assert kth_wrapped_pair_sum([4, 4, 4], [4, 4], 5, 6) == 3
random.seed(31)
for _ in range(500):
    m = random.randint(1, 12)
    a = [random.randrange(m) for _ in range(random.randint(1, 6))]
    b = [random.randrange(m) for _ in range(random.randint(1, 6))]
    k = random.randint(1, len(a) * len(b))
    assert kth_wrapped_pair_sum(a, b, m, k) == _t_brute(a, b, m, k), (a, b, m, k)
""", r"""
random.seed(32)
n = 30000
m = 1200
a = [random.randrange(m) for _ in range(n)]
b = [random.randrange(m // 2) * 2 + (1 if random.random() < .2 else 0) for _ in range(n)]
b = [min(x, m - 1) for x in b]
ca = [0] * m; cb = [0] * m
for x in a: ca[x] += 1
for x in b: cb[x] += 1
cnt = [0] * m
for i in range(m):
    if ca[i]:
        for j in range(m):
            if cb[j]:
                cnt[(i + j) % m] += ca[i] * cb[j]
pre = list(itertools.accumulate(cnt))
import bisect
for k in (1, n * n, n * n // 2, random.randint(1, n * n)):
    assert kth_wrapped_pair_sum(a, b, m, k) == bisect.bisect_left(pre, k), k
M = 10**9
b = [random.randrange(M) for _ in range(n)]
sb = sorted(b)
for k in (1, n * n, 7 * n + 3, random.randint(1, n * n)):
    assert kth_wrapped_pair_sum([0] * n, b, M, k) == sb[(k - 1) // n], k
x = 999999937
sv = sorted((x + y) % M for y in b)
for k in (5, n * n // 3):
    assert kth_wrapped_pair_sum([x] * n, b, M, k) == sv[(k - 1) // n], k
""")),

    ("max_closure_profit",
     "`max_closure_profit(profit, requires)`: there are n projects 0..n-1; project i has an integer value "
     "`profit[i]` (it may be negative, |profit[i]| <= 10**6). `requires` is a list of pairs (i, j) meaning: if "
     "project i is chosen then project j must also be chosen (pairs may repeat, may form cycles, and i == j is "
     "allowed). Choose a set of projects that satisfies every pair; the empty set is allowed. Return the maximum "
     "possible sum of profit over the chosen set (an integer, at least 0). n can be up to 3,000 and len(requires) "
     "up to 20,000.",
     r"""def max_closure_profit(profit, requires):
    n = len(profit); S = n; T = n + 1; N = n + 2
    graph = [[] for _ in range(N)]; to = []; cap = []
    def add(u, v, c):
        graph[u].append(len(to)); to.append(v); cap.append(c)
        graph[v].append(len(to)); to.append(u); cap.append(0)
    INF = 10 ** 18
    total = 0
    for i, p in enumerate(profit):
        if p > 0:
            add(S, i, p); total += p
        elif p < 0:
            add(i, T, -p)
    for i, j in requires:
        if i != j:
            add(i, j, INF)
    flow = 0
    while True:
        level = [-1] * N; level[S] = 0; q = [S]
        for u in q:
            for e in graph[u]:
                if cap[e] > 0 and level[to[e]] < 0:
                    level[to[e]] = level[u] + 1; q.append(to[e])
        if level[T] < 0:
            break
        it = [0] * N
        while True:
            path = []; u = S
            while u != T:
                moved = False
                g = graph[u]
                while it[u] < len(g):
                    e = g[it[u]]
                    if cap[e] > 0 and level[to[e]] == level[u] + 1:
                        path.append(e); u = to[e]; moved = True
                        break
                    it[u] += 1
                if not moved:
                    if u == S:
                        break
                    level[u] = -1
                    e = path.pop(); u = to[e ^ 1]; it[u] += 1
            if u != T:
                break
            f = min(cap[e] for e in path)
            for e in path:
                cap[e] -= f; cap[e ^ 1] += f
            flow += f
    return total - flow
""",
     _wrap(r"""
import random
def _t_brute(profit, req):
    n = len(profit); best = 0
    need = [0] * n
    for i, j in req:
        need[i] |= 1 << j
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
""", r"""
assert max_closure_profit([5, -3], [(0, 1)]) == 2
assert max_closure_profit([5, -6], [(0, 1)]) == 0
assert max_closure_profit([3, -1], [(0, 1), (1, 0)]) == 2
assert max_closure_profit([-4, 2], [(1, 1)]) == 2
assert max_closure_profit([1], []) == 1 and max_closure_profit([-1, -2], []) == 0
random.seed(41)
for _ in range(400):
    n = random.randint(1, 9)
    profit = [random.randint(-10, 10) for _ in range(n)]
    req = [(random.randrange(n), random.randrange(n)) for _ in range(random.randint(0, 14))]
    assert max_closure_profit(profit, req) == _t_brute(profit, req), (profit, req)
""", r"""
random.seed(42)
for lo_p, hi_p in ((-100, 100), (-400, 600), (-50, 400)):
    n = 3000
    parent = [-1] + [random.randint(max(0, v - 40), v - 1) for v in range(1, n)]
    profit = [random.randint(lo_p, hi_p) for _ in range(n)]
    req = [(v, parent[v]) for v in range(1, n)] + [(v, parent[parent[v]]) for v in range(2, n) if parent[v] > 0]
    for v in range(1, n):
        for _ in range(3):   # edges to a random ancestor are implied by the tree edges, they only thicken the graph
            x = v
            for _ in range(random.randint(1, 30)):
                if parent[x] >= 0:
                    x = parent[x]
            if x != v:
                req.append((v, x))
    random.shuffle(req)
    g = list(profit)
    for v in range(n - 1, 0, -1):
        if g[v] > 0:
            g[parent[v]] += g[v]
    want = max(0, g[0])
    assert want > 0
    assert max_closure_profit(profit, req) == want, (lo_p, hi_p)
""")),

    ("tile_domino_square",
     "`tile_domino_square(grid)`: `grid` is a list of equal-length strings of '.' (free cell) and '#' (blocked "
     "cell); 1 <= rows <= 100 and 1 <= columns <= 8. Count the ways to cover EVERY free cell exactly once, using "
     "tiles that lie on free cells only and never overlap: 1x2 dominoes (horizontal or vertical) and 2x2 squares. "
     "Blocked cells stay uncovered. Tilings are different when the sets of placed tiles differ (the two orientations "
     "of a domino are different tiles). Return the count modulo 998244353 (a grid with no free cell has exactly 1 "
     "tiling).",
     r"""def tile_domino_square(grid):
    MOD = 998244353
    h = len(grid); w = len(grid[0])
    free = [[ch == '.' for ch in row] for row in grid]
    dp = {0: 1}
    for r in range(h):
        for c in range(w):
            nd = {}
            fr = free[r][c]
            for mask, ways in dp.items():
                if mask & 1 or not fr:
                    key = mask >> 1
                    nd[key] = (nd.get(key, 0) + ways) % MOD
                    continue
                right = c + 1 < w and free[r][c + 1] and not mask & 2
                down = r + 1 < h and free[r + 1][c] and not (mask >> w) & 1
                if right:
                    key = (mask | 3) >> 1
                    nd[key] = (nd.get(key, 0) + ways) % MOD
                if down:
                    key = (mask | 1 | (1 << w)) >> 1
                    nd[key] = (nd.get(key, 0) + ways) % MOD
                    if right and free[r + 1][c + 1] and not (mask >> (w + 1)) & 1:
                        key = (mask | 3 | (1 << w) | (1 << (w + 1))) >> 1
                        nd[key] = (nd.get(key, 0) + ways) % MOD
            dp = nd
    return dp.get(0, 0) % MOD
""",
     _wrap(r"""
import random, sys
from functools import lru_cache
def _t_count(grid):
    sys.setrecursionlimit(20000)
    h = len(grid); w = len(grid[0]); cells = h * w
    start = sum(1 << (r * w + c) for r in range(h) for c in range(w) if grid[r][c] == '#')
    full = (1 << cells) - 1
    @lru_cache(None)
    def go(occ):
        if occ == full:
            return 1
        i = (((~occ) & (occ + 1))).bit_length() - 1
        r, c = divmod(i, w)
        total = 0
        right = c + 1 < w and not (occ >> (i + 1)) & 1
        down = r + 1 < h and not (occ >> (i + w)) & 1
        if right:
            total += go(occ | (3 << i))
        if down:
            total += go(occ | (1 << i) | (1 << (i + w)))
        if right and down and not (occ >> (i + w + 1)) & 1:
            total += go(occ | (3 << i) | (3 << (i + w)))
        return total
    return go(start) % 998244353
def _t_grid(h, w, p):
    return ["".join('#' if random.random() < p else '.' for _ in range(w)) for _ in range(h)]
""", r"""
assert tile_domino_square(["##", "##"]) == 1 and tile_domino_square(["#"]) == 1
assert tile_domino_square(["."]) == 0 and tile_domino_square([".."]) == 1
assert tile_domino_square(["..", ".."]) == 3
assert tile_domino_square(["...", "..."]) == _t_count(["...", "..."]) == 5
random.seed(51)
for _ in range(300):
    h = random.randint(1, 5); w = random.randint(1, 5)
    g = _t_grid(h, w, random.choice([0, 0.1, 0.25]))
    assert tile_domino_square(g) == _t_count(g), g
""", r"""
random.seed(52)
for h, w, p in ((30, 8, 0.0), (60, 7, 0.06), (100, 6, 0.0), (45, 8, 0.05), (100, 5, 0.1)):
    g = _t_grid(h, w, p)
    assert tile_domino_square(g) == _t_count(g), (h, w, p)
""")),

    ("count_multiples_digit_sum",
     "`count_multiples_digit_sum(lo, hi, a, b)`: return how many integers x with lo <= x <= hi satisfy BOTH: x is "
     "divisible by a, and the sum of the decimal digits of x is divisible by b. Here 1 <= lo <= hi <= 10**18, "
     "1 <= a <= 200 and 1 <= b <= 30. Numbers are written in plain decimal without leading zeros.",
     r"""def count_multiples_digit_sum(lo, hi, a, b):
    L = len(str(hi))
    pw = [pow(10, k, a) for k in range(L + 1)]
    g = [[0] * (a * b) for _ in range(L + 1)]
    g[0][0] = 1
    for k in range(L):
        cur = g[k]; nxt = g[k + 1]; p = pw[k]
        for r in range(a):
            for s in range(b):
                v = cur[r * b + s]
                if v:
                    for d in range(10):
                        nxt[((r + d * p) % a) * b + (s + d) % b] += v
    def upto(X):
        if X <= 0:
            return 0
        ds = list(map(int, str(X))); n = len(ds)
        total = 0; pv = 0; ps = 0
        for i, dg in enumerate(ds):
            k = n - i - 1
            for d in range(dg):
                q = (pv * 10 + d) % a
                total += g[k][((-q * pw[k]) % a) * b + (-(ps + d)) % b]
            pv = (pv * 10 + dg) % a; ps += dg
        if pv == 0 and ps % b == 0:
            total += 1
        return total - 1
    return upto(hi) - upto(lo - 1)
""",
     _wrap(r"""
import random
def _t_brute(lo, hi, a, b):
    return sum(1 for x in range(lo, hi + 1) if x % a == 0 and sum(map(int, str(x))) % b == 0)
def _t_expect(a, b):
    # numbers 1..10**18-1 with a | 1000: x % a depends on the last 3 digits only
    ways = {0: 1}
    for _ in range(15):
        nw = {}
        for s, c in ways.items():
            for d in range(10):
                nw[(s + d) % b] = nw.get((s + d) % b, 0) + c
        ways = nw
    tot = 0
    for m in range(0, 1000, a):
        tot += ways.get((-sum(map(int, str(m)))) % b, 0)
    return tot - 1
""", r"""
assert count_multiples_digit_sum(1, 100, 1, 1) == 100
assert count_multiples_digit_sum(1, 100, 10, 1) == 10
assert count_multiples_digit_sum(18, 18, 18, 9) == 1 and count_multiples_digit_sum(19, 19, 1, 7) == 0
random.seed(61)
for _ in range(300):
    lo = random.randint(1, 3000); hi = random.randint(lo, 6000)
    a = random.randint(1, 15); b = random.randint(1, 9)
    assert count_multiples_digit_sum(lo, hi, a, b) == _t_brute(lo, hi, a, b), (lo, hi, a, b)
""", r"""
random.seed(62)
for a, b in ((8, 13), (125, 21)):
    assert count_multiples_digit_sum(1, 10**18 - 1, a, b) == _t_expect(a, b), (a, b)
x = random.randint(10**16, 3 * 10**17); y = x + random.randint(10**15, 10**17); z = y + random.randint(10**16, 10**17)
assert (count_multiples_digit_sum(x, z, 97, 19) ==
        count_multiples_digit_sum(x, y, 97, 19) + count_multiples_digit_sum(y + 1, z, 97, 19))
assert count_multiples_digit_sum(1, 10**18, 1, 1) == 10**18
assert count_multiples_digit_sum(5 * 10**17, 5 * 10**17 + 999, 125, 1) == 8
""")),

    ("count_safe_strings",
     "`count_safe_strings(k, patterns, n)`: the alphabet is the first `k` lowercase letters ('a' up to the k-th "
     "letter), 2 <= k <= 4. `patterns` is a list of non-empty forbidden strings over that alphabet (duplicates "
     "allowed, total length of all patterns at most 20). Count the strings of length exactly n over the alphabet "
     "that contain NONE of the patterns as a contiguous substring, where 0 <= n <= 10**18 (n = 0 gives 1: the empty "
     "string). Return the count modulo 1000000007.",
     r"""def count_safe_strings(k, patterns, n):
    MOD = 10 ** 9 + 7
    go = [[-1] * k]; bad = [False]
    for p in patterns:
        v = 0
        for ch in p:
            c = ord(ch) - 97
            if go[v][c] == -1:
                go[v][c] = len(go); go.append([-1] * k); bad.append(False)
            v = go[v][c]
        bad[v] = True
    fail = [0] * len(go)
    queue = []
    for c in range(k):
        if go[0][c] == -1:
            go[0][c] = 0
        else:
            queue.append(go[0][c])
    for u in queue:
        bad[u] = bad[u] or bad[fail[u]]
        for c in range(k):
            v = go[u][c]
            if v == -1:
                go[u][c] = go[fail[u]][c]
            else:
                fail[v] = go[fail[u]][c]; queue.append(v)
    m = len(go)
    T = [[0] * m for _ in range(m)]
    for u in range(m):
        if not bad[u]:
            for c in range(k):
                v = go[u][c]
                if not bad[v]:
                    T[u][v] += 1
    def mul(A, B):
        Bt = list(zip(*B))
        return [[sum(x * y for x, y in zip(row, col)) % MOD for col in Bt] for row in A]
    vec = [[1] + [0] * (m - 1)]
    M = T; e = n
    while e:
        if e & 1:
            vec = mul(vec, M)
        e >>= 1
        if e:
            M = mul(M, M)
    return sum(vec[0]) % MOD
""",
     _wrap(r"""
import random, itertools
P = 10**9 + 7
def _t_brute(k, pats, n):
    return sum(1 for s in itertools.product("abcd"[:k], repeat=n) if not any(p in "".join(s) for p in pats))
def _t_dp(k, pats, n):
    L = max(map(len, pats)); cur = {"": 1}
    for _ in range(n):
        nx = {}
        for s, c in cur.items():
            for ch in "abcd"[:k]:
                t = s + ch
                if any(t.endswith(p) for p in pats):
                    continue
                t = t[-(L - 1):] if L > 1 else ""
                nx[t] = (nx.get(t, 0) + c) % P
        cur = nx
    return sum(cur.values()) % P
def _t_fib(n):
    def fd(n):
        if n == 0: return (0, 1)
        a, b = fd(n >> 1)
        c = a * (2 * b - a) % P; d = (a * a + b * b) % P
        return (d, (c + d) % P) if n & 1 else (c, d)
    return fd(n + 2)[0]
def _t_trib(n):
    M = [[1, 1, 1], [1, 0, 0], [0, 1, 0]]
    def mm(A, B): return [[sum(A[i][t] * B[t][j] for t in range(3)) % P for j in range(3)] for i in range(3)]
    R = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]; e = n - 2
    while e:
        if e & 1: R = mm(R, M)
        M = mm(M, M); e >>= 1
    # a(n) = R[0][0]*a(2) + R[0][1]*a(1) + R[0][2]*a(0) for n >= 2 with a(0..2) = 1, 2, 4
    return (R[0][0] * 4 + R[0][1] * 2 + R[0][2] * 1) % P
""", r"""
assert count_safe_strings(2, ["aa"], 0) == 1 and count_safe_strings(2, ["a"], 5) == 1
assert count_safe_strings(2, ["aa"], 3) == 5 and count_safe_strings(3, ["ab", "ba"], 2) == 7
random.seed(71)
for _ in range(250):
    k = random.randint(2, 3)
    pats = ["".join(random.choice("abc"[:k]) for _ in range(random.randint(1, 4))) for _ in range(random.randint(1, 4))]
    n = random.randint(0, 8)
    assert count_safe_strings(k, pats, n) == _t_brute(k, pats, n), (k, pats, n)
for _ in range(25):
    k = random.randint(2, 4)
    pats = ["".join(random.choice("abcd"[:k]) for _ in range(random.randint(2, 4))) for _ in range(random.randint(1, 4))]
    assert count_safe_strings(k, pats, 400) == _t_dp(k, pats, 400), (k, pats)
""", r"""
random.seed(72)
for n in (10**18, 10**18 - 1, 123456789012345678):
    assert count_safe_strings(2, ["aa"], n) == _t_fib(n), n
    assert count_safe_strings(2, ["aaa"], n) == _t_trib(n), n
    assert count_safe_strings(2, ["ab", "ba", "ab"], n) == 2
    assert count_safe_strings(3, ["abc", "c", "ab"], 10**18) == count_safe_strings(3, ["c", "ab"], 10**18)
pats = ["abcab", "cabc", "bb", "aac", "dcd"]
assert sum(map(len, pats)) <= 20
a1 = count_safe_strings(4, pats, 10**18); a2 = count_safe_strings(4, pats, 10**18 + 1)
assert 0 <= a1 < 10**9 + 7 and a1 != a2
assert count_safe_strings(4, pats, 40) == _t_dp(4, pats, 40)
""")),

    ("min_squared_split",
     "`min_squared_split(a, k)`: `a` is a list of integers, each between 0 and 100 inclusive, with 1 <= len(a) <= "
     "20,000, and k is an integer with 1 <= k <= len(a). Cut `a` into exactly k non-empty contiguous pieces (every "
     "element belongs to exactly one piece, order kept). The cost of a cut is the sum over the pieces of (sum of the "
     "piece's elements) squared. Return the minimum possible cost as an integer. k can be anywhere from 1 up to "
     "len(a), so layer-by-layer methods that cost O(len(a) * k) or more are too slow.",
     r"""def min_squared_split(a, k):
    n = len(a)
    P = [0] * (n + 1)
    for i, x in enumerate(a):
        P[i + 1] = P[i] + x
    M = n + 2
    def run(lam):
        # encoded value = cost * M + number_of_pieces, so minimum cost wins first, then fewest pieces
        dp = [0] * (n + 1)
        qm = [0] * (n + 1); qb = [0] * (n + 1)
        head = 0; tail = 1          # line of j = 0: slope 0, intercept 0
        for i in range(1, n + 1):
            x = P[i]
            while tail - head >= 2 and qm[head + 1] * x + qb[head + 1] <= qm[head] * x + qb[head]:
                head += 1
            v = M * x * x + qm[head] * x + qb[head] + M * lam + 1
            dp[i] = v
            m3 = -2 * M * x; b3 = v + M * x * x
            if tail > head and qm[tail - 1] == m3:
                if b3 >= qb[tail - 1]:
                    continue
                tail -= 1
            while tail - head >= 2 and (b3 - qb[tail - 2]) * (qm[tail - 2] - qm[tail - 1]) <= \
                    (qb[tail - 1] - qb[tail - 2]) * (qm[tail - 2] - m3):
                tail -= 1
            qm[tail] = m3; qb[tail] = b3; tail += 1
        return dp[n] // M, dp[n] % M
    g, c = run(0)
    if c <= k:
        return g
    lo, hi = 0, P[n] * P[n] + 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if run(mid)[1] <= k:
            hi = mid
        else:
            lo = mid
    g, c = run(hi)
    return g - hi * k
""",
     _wrap(r"""
import random, itertools
def _t_brute(a, k):
    n = len(a); best = None
    for cuts in itertools.combinations(range(1, n), k - 1):
        b = (0,) + cuts + (n,)
        cost = sum(sum(a[b[i]:b[i + 1]]) ** 2 for i in range(k))
        best = cost if best is None else min(best, cost)
    return best
def _t_layers(a, k):
    n = len(a); P = [0]
    for x in a: P.append(P[-1] + x)
    INF = float("inf"); prev = [0] + [INF] * n
    for _ in range(k):
        cur = [INF] * (n + 1)
        for i in range(1, n + 1):
            cur[i] = min(prev[j] + (P[i] - P[j]) ** 2 for j in range(i))
        prev = cur
    return prev[n]
def _t_dc(a, k):
    n = len(a); P = [0]
    for x in a: P.append(P[-1] + x)
    INF = float("inf"); prev = [0] + [INF] * n
    for L in range(1, k + 1):
        cur = [INF] * (n + 1)
        def rec(lo, hi, ol, oh):
            if lo > hi: return
            mid = (lo + hi) // 2; best = INF; bj = ol
            for j in range(ol, min(mid - 1, oh) + 1):
                v = prev[j] + (P[mid] - P[j]) ** 2
                if v < best: best = v; bj = j
            cur[mid] = best
            rec(lo, mid - 1, ol, bj); rec(mid + 1, hi, bj, oh)
        rec(L, n, L - 1, n - 1)
        prev = cur
    return prev[n]
def _t_equal(c, n, k):
    q, r = divmod(n, k)
    return r * (c * (q + 1)) ** 2 + (k - r) * (c * q) ** 2
""", r"""
assert min_squared_split([5], 1) == 25 and min_squared_split([1, 2, 3], 1) == 36
assert min_squared_split([1, 2, 3], 3) == 14 and min_squared_split([0, 0, 0], 2) == 0
assert min_squared_split([3, 1, 4, 1, 5], 2) == 100
random.seed(81)
for _ in range(300):
    n = random.randint(1, 9)
    a = [random.randint(0, random.choice([3, 100])) for _ in range(n)]
    k = random.randint(1, n)
    assert min_squared_split(a, k) == _t_brute(a, k), (a, k)
for _ in range(60):
    n = random.randint(10, 45)
    a = [random.choice([0, 0, 1, 7, 100, random.randint(0, 100)]) for _ in range(n)]
    k = random.randint(1, n)
    assert min_squared_split(a, k) == _t_layers(a, k), (a, k)
""", r"""
random.seed(82)
n = 12000
for k in (777, n - 1):
    assert min_squared_split([3] * n, k) == _t_equal(3, n, k), k
a = [random.randint(0, 100) for _ in range(n)]
assert min_squared_split(a, n) == sum(x * x for x in a)
assert min_squared_split(a, 1) == sum(a) ** 2
assert min_squared_split(a, 5) == _t_dc(a, 5)
b = [0 if random.random() < 0.4 else random.randint(1, 100) for _ in range(n)]
assert min_squared_split(b, 6) == _t_dc(b, 6)
""")),
]

LOGIC_RULES = ("Work it out, then give the final answer on the last line in exactly this form:\n"
               "ANSWER: <answer>\n\n")

# id, question, accepted answers (compared after lowercasing and dropping spaces, commas and a final full stop)
LOGIC = []

NEEDLES = []
