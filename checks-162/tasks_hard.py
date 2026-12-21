# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Harder checkable set (2026-11-30, owner: "run more questions to verify better"): 12 Python functions that need a
real algorithm (several with a size test that a slow method cannot pass in the sandbox's 20 s) and 12 counting /
number questions with one right answer. Same shape as tasks.py, so run_quality.py runs it with QSET_MODULE=tasks_hard.
test_tasks_hard.py proves the reference solutions pass, stubs and slow methods fail, and recomputes every logic answer."""

CODE_RULES = ("Write a Python 3 function. Standard library only. Reply with one ```python code block that defines the "
              "function (helper functions are allowed) and nothing else: no examples, no tests, no explanation.\n\n")

# id, prompt, reference solution, test code (uses the function; raises AssertionError on a wrong result)
CODING = [
    ("regex_match",
     "`regex_match(s, p)`: return True if the pattern `p` matches the WHOLE string `s`, else False. `s` holds only "
     "lowercase letters. In `p`, a lowercase letter matches itself, `.` matches any one character, and an element "
     "(a letter or `.`) may be followed by one of `*` (zero or more of it), `+` (one or more) or `?` (zero or one). "
     "Do not use the `re` module. `p` is always well formed.",
     """def regex_match(s, p):
    toks, i = [], 0
    while i < len(p):
        q = p[i + 1] if i + 1 < len(p) and p[i + 1] in "*+?" else ""
        toks.append((p[i], q)); i += 2 if q else 1
    from functools import lru_cache
    @lru_cache(None)
    def go(i, j):
        if j == len(toks):
            return i == len(s)
        c, q = toks[j]
        hit = i < len(s) and c in (s[i], ".")
        if q == "*":
            return go(i, j + 1) or (hit and go(i + 1, j))
        if q == "+":
            return hit and (go(i + 1, j) or go(i + 1, j + 1))
        if q == "?":
            return go(i, j + 1) or (hit and go(i + 1, j + 1))
        return hit and go(i + 1, j + 1)
    return go(0, 0)
""",
     """import re, random
assert regex_match("aab", "c*a*b") is True and regex_match("aa", "a") is False and regex_match("", "a*b?") is True
assert regex_match("abc", "a.c") is True and regex_match("ac", "ab+c") is False and regex_match("abbbc", "ab+c") is True
random.seed(7)
for _ in range(4000):
    p = "".join(random.choice("ab.") + random.choice(["", "", "*", "+", "?"]) for _ in range(random.randint(0, 5)))
    s = "".join(random.choice("ab") for _ in range(random.randint(0, 7)))
    assert bool(regex_match(s, p)) == bool(re.fullmatch(p, s)), (s, p)
assert regex_match("a" * 28 + "b", "a?" * 28 + "a" * 28) is False   # exponential backtracking would not finish
"""),
    ("calc",
     "`calc(expr)`: evaluate an arithmetic expression given as a string and return an int. It holds non-negative "
     "integer literals, the binary operators + - * /, unary minus (as in `-3`, `2*-3` or `-(1+2)`), parentheses and "
     "spaces. * and / bind tighter than + and -, operators of equal rank go left to right, and division truncates "
     "toward zero (so -7/2 is -3). Raise ValueError for an empty or malformed expression and for division by zero. "
     "Do not use `eval`, `exec` or `ast`.",
     """def calc(expr):
    s = expr.replace(" ", "")
    pos = 0
    def peek():
        return s[pos] if pos < len(s) else ""
    def atom():
        nonlocal pos
        if peek() == "-":
            pos += 1
            return -atom()
        if peek() == "(":
            pos += 1
            v = add()
            if peek() != ")":
                raise ValueError(expr)
            pos += 1
            return v
        st = pos
        while peek().isdigit():
            pos += 1
        if st == pos:
            raise ValueError(expr)
        return int(s[st:pos])
    def mul():
        nonlocal pos
        v = atom()
        while peek() in ("*", "/"):
            op = s[pos]; pos += 1
            r = atom()
            if op == "*":
                v *= r
            else:
                if r == 0:
                    raise ValueError(expr)
                q = abs(v) // abs(r)
                v = q if (v >= 0) == (r > 0) else -q
        return v
    def add():
        nonlocal pos
        v = mul()
        while peek() in ("+", "-"):
            op = s[pos]; pos += 1
            r = mul()
            v = v + r if op == "+" else v - r
        return v
    v = add()
    if pos != len(s):
        raise ValueError(expr)
    return v
""",
     """assert calc("1 + 2 * 3") == 7 and calc("(1+2)*3") == 9 and calc("10 - 4 - 3") == 3 and calc("100/10/5") == 2
assert calc("-7/2") == -3 and calc("7/-2") == -3 and calc("-7/-2") == 3 and calc("7/2") == 3
assert calc("2*-3") == -6 and calc("-(1+2)*-(3)") == 9 and calc("--4") == 4 and calc(" 42 ") == 42
assert calc("2*(3+(4-1))*2 - 18/(2+1)/2") == 21 and calc("1-(2-(3-(4-5)))") == 3
assert calc("0-8/3") == -2 and calc("(0-8)/3") == -2 and calc("3 - 10 / 4 * 2") == -1
for bad in ("", "   ", "1+", "(1+2", "1+2)", "2**3", "4/0", "4/(2-2)", "()", "+", "3+*4", "abc", "1+a"):
    try: calc(bad)
    except ValueError: pass
    else: raise AssertionError("no ValueError for %r" % bad)
"""),
    ("min_window",
     "`min_window(s, t)`: return the shortest substring of `s` that contains every character of `t`, counting "
     "repeats (if `t` has two 'a', the window needs two). When several windows have the same shortest length, return "
     "the one that starts first. Return an empty string if there is none or if `t` is empty. It must run in O(len(s) "
     "+ len(t)) time.",
     """def min_window(s, t):
    if not t or len(t) > len(s):
        return ""
    from collections import Counter
    need = Counter(t); missing = len(t); best = (len(s) + 1, 0); left = 0
    for right, ch in enumerate(s):
        if need[ch] > 0:
            missing -= 1
        need[ch] -= 1
        while missing == 0:
            if right - left + 1 < best[0]:
                best = (right - left + 1, left)
            need[s[left]] += 1
            if need[s[left]] > 0:
                missing += 1
            left += 1
    return "" if best[0] > len(s) else s[best[1]:best[1] + best[0]]
""",
     """import random
from collections import Counter
assert min_window("ADOBECODEBANC", "ABC") == "BANC" and min_window("a", "aa") == "" and min_window("a", "a") == "a"
assert min_window("abc", "") == "" and min_window("", "a") == "" and min_window("aaflslflsldkalskaaa", "aaa") == "aaa"
assert min_window("xaybzaxb", "ab") == "ayb"
def brute(s, t):
    need = Counter(t)
    for n in range(len(t), len(s) + 1):
        for i in range(len(s) - n + 1):
            if not need - Counter(s[i:i + n]):
                return s[i:i + n]
    return ""
random.seed(11)
for _ in range(1500):
    s = "".join(random.choice("abcd") for _ in range(random.randint(0, 12)))
    t = "".join(random.choice("abcd") for _ in range(random.randint(1, 4)))
    assert min_window(s, t) == brute(s, t), (s, t)
big = "ab" * 150000 + "c" + "ab" * 150000
assert min_window(big, "cba") in ("bca", "abc", "cab") and min_window(big, "cc") == ""
assert min_window(big, "abc") == "abc"
"""),
    ("count_inversions",
     "`count_inversions(a)`: `a` is a list of integers. Return the number of pairs (i, j) with i < j and a[i] > a[j]. "
     "Do not change the input. It must handle 200,000 elements in a few seconds.",
     """def count_inversions(a):
    def sort(x):
        if len(x) < 2:
            return x, 0
        m = len(x) // 2
        l, a1 = sort(x[:m]); r, a2 = sort(x[m:])
        out, i, j, n = [], 0, 0, a1 + a2
        while i < len(l) and j < len(r):
            if l[i] <= r[j]:
                out.append(l[i]); i += 1
            else:
                out.append(r[j]); j += 1; n += len(l) - i
        out += l[i:]; out += r[j:]
        return out, n
    return sort(list(a))[1]
""",
     """import random
assert count_inversions([]) == 0 and count_inversions([1]) == 0 and count_inversions([2, 1]) == 1
assert count_inversions([3, 1, 2]) == 2 and count_inversions([1, 1, 1]) == 0 and count_inversions([5, 4, 3, 2, 1]) == 10
random.seed(3)
for _ in range(300):
    a = [random.randint(-5, 5) for _ in range(random.randint(0, 30))]
    b = list(a)
    assert count_inversions(a) == sum(a[i] > a[j] for i in range(len(a)) for j in range(i + 1, len(a))), a
    assert a == b
n = 200000
assert count_inversions(list(range(n, 0, -1))) == n * (n - 1) // 2
big = [random.randrange(10 ** 6) for _ in range(n)]
assert count_inversions(big) + count_inversions([-v for v in big]) == n * (n - 1) // 2 - sum(
    c * (c - 1) // 2 for c in __import__("collections").Counter(big).values())
"""),
    ("topo_order",
     "`topo_order(n, edges)`: there are `n` tasks numbered 0 to n-1 and `edges` is a list of (a, b) pairs meaning "
     "task a must come before task b (pairs may repeat). Return a list of all n tasks in an order that respects "
     "every pair; among all valid orders return the lexicographically smallest one. Return None if no valid order "
     "exists.",
     """def topo_order(n, edges):
    import heapq
    out = [set() for _ in range(n)]
    for a, b in edges:
        out[a].add(b)
    deg = [0] * n
    for a in range(n):
        for b in out[a]:
            deg[b] += 1
    heap = [i for i in range(n) if deg[i] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        a = heapq.heappop(heap)
        order.append(a)
        for b in out[a]:
            deg[b] -= 1
            if deg[b] == 0:
                heapq.heappush(heap, b)
    return order if len(order) == n else None
""",
     """import itertools, random
assert topo_order(0, []) == [] and topo_order(3, []) == [0, 1, 2] and topo_order(2, [(1, 0)]) == [1, 0]
assert topo_order(4, [(3, 0), (3, 1), (1, 2)]) == [3, 0, 1, 2] and topo_order(3, [(0, 1), (1, 2), (2, 0)]) is None
assert topo_order(2, [(0, 0)]) is None and topo_order(3, [(2, 1), (2, 1), (1, 0)]) == [2, 1, 0]
assert topo_order(5, [(4, 0), (3, 1)]) == [2, 3, 1, 4, 0]
random.seed(5)
for _ in range(400):
    n = random.randint(1, 6)
    edges = [(random.randrange(n), random.randrange(n)) for _ in range(random.randint(0, 7))]
    want = None
    for perm in itertools.permutations(range(n)):
        at = {v: i for i, v in enumerate(perm)}
        if all(at[a] < at[b] for a, b in edges):
            want = list(perm); break
    got = topo_order(n, list(edges))
    assert (got is None and want is None) or (got is not None and list(got) == want), (n, edges, got, want)
"""),
    ("skyline",
     "`skyline(buildings)`: each building is a tuple (left, right, height) with left < right and height > 0; all "
     "stand on the ground at height 0. Return the outline of their union as a list of [x, height] key points sorted "
     "by x: each point is where the outline's height changes, and the last point has height 0. No two consecutive "
     "points may have the same height, and there is one point per x. An empty input gives an empty list.",
     """def skyline(buildings):
    import heapq
    events = sorted([(l, -h, r) for l, r, h in buildings] + [(r, 0, 0) for _, r, _ in buildings])
    res, heap = [], [(0, float("inf"))]
    for x, negh, r in events:
        while heap[0][1] <= x:
            heapq.heappop(heap)
        if negh:
            heapq.heappush(heap, (negh, r))
        top = -heap[0][0]
        if not res or res[-1][1] != top:
            if res and res[-1][0] == x:
                res[-1][1] = top
                if len(res) > 1 and res[-2][1] == top:
                    res.pop()
            elif res or top:
                res.append([x, top])
    return res
""",
     """import random
norm = lambda r: [list(p) for p in r]
assert norm(skyline([])) == []
assert norm(skyline([(2, 9, 10), (3, 7, 15), (5, 12, 12), (15, 20, 10), (19, 24, 8)])) == [
    [2, 10], [3, 15], [7, 12], [12, 0], [15, 10], [20, 8], [24, 0]]
assert norm(skyline([(0, 2, 3), (2, 5, 3)])) == [[0, 3], [5, 0]]
assert norm(skyline([(1, 2, 1), (1, 2, 2), (1, 2, 3)])) == [[1, 3], [2, 0]]
assert norm(skyline([(0, 5, 3), (5, 9, 4), (9, 11, 4), (20, 21, 1)])) == [[0, 3], [5, 4], [11, 0], [20, 1], [21, 0]]
random.seed(9)
for _ in range(600):
    bs = []
    for _ in range(random.randint(1, 6)):
        l = random.randint(0, 12); bs.append((l, l + random.randint(1, 6), random.randint(1, 5)))
    hs = [max([h for l, r, h in bs if l <= x < r] or [0]) for x in range(0, 20)]
    want, prev = [], 0
    for x, h in enumerate(hs):
        if h != prev:
            want.append([x, h]); prev = h
    assert norm(skyline(list(bs))) == want, (bs, skyline(list(bs)), want)
"""),
    ("largest_rectangle",
     "`largest_rectangle(heights)`: `heights` is a list of non-negative integers, the heights of bars of width 1 "
     "standing side by side. Return the area of the largest axis-aligned rectangle that fits inside the bars. An "
     "empty list gives 0. Do not change the input. It must handle 200,000 bars in a few seconds.",
     """def largest_rectangle(heights):
    st, best = [], 0
    for i, h in enumerate(list(heights) + [0]):
        start = i
        while st and st[-1][1] >= h:
            start, hh = st.pop()
            best = max(best, hh * (i - start))
        st.append((start, h))
    return best
""",
     """import random
assert largest_rectangle([]) == 0 and largest_rectangle([0]) == 0 and largest_rectangle([2, 1, 5, 6, 2, 3]) == 10
assert largest_rectangle([2, 4]) == 4 and largest_rectangle([3, 3, 3]) == 9 and largest_rectangle([1, 0, 1]) == 1
random.seed(2)
for _ in range(400):
    a = [random.randint(0, 6) for _ in range(random.randint(0, 14))]
    b = list(a)
    want = max([min(a[i:j]) * (j - i) for i in range(len(a)) for j in range(i + 1, len(a) + 1)] or [0])
    assert largest_rectangle(a) == want, a
    assert a == b
n = 200000
assert largest_rectangle(list(range(1, n + 1))) == (n // 2) * (n // 2 + 1)
assert largest_rectangle([7] * n) == 7 * n and largest_rectangle(list(range(n, 0, -1))) == (n // 2) * (n // 2 + 1)
"""),
    ("solve_sudoku",
     "`solve_sudoku(grid)`: `grid` is a list of 9 strings of 9 characters, digits 1-9 for given cells and '.' for "
     "empty cells. The puzzle has exactly one solution. Return the solved grid as a list of 9 strings of digits. Do "
     "not change the input. Hard puzzles with few givens must finish in a few seconds.",
     """def solve_sudoku(grid):
    g = [[0 if c == "." else int(c) for c in row] for row in grid]
    rows = [set() for _ in range(9)]; cols = [set() for _ in range(9)]; boxes = [set() for _ in range(9)]
    for r in range(9):
        for c in range(9):
            if g[r][c]:
                rows[r].add(g[r][c]); cols[c].add(g[r][c]); boxes[r // 3 * 3 + c // 3].add(g[r][c])
    def go():
        best = None
        for r in range(9):
            for c in range(9):
                if not g[r][c]:
                    opts = [d for d in range(1, 10) if d not in rows[r] and d not in cols[c] and d not in boxes[r // 3 * 3 + c // 3]]
                    if best is None or len(opts) < len(best[2]):
                        best = (r, c, opts)
                        if len(opts) <= 1:
                            break
            if best is not None and len(best[2]) <= 1:
                break
        if best is None:
            return True
        r, c, opts = best
        for d in opts:
            g[r][c] = d; rows[r].add(d); cols[c].add(d); boxes[r // 3 * 3 + c // 3].add(d)
            if go():
                return True
            g[r][c] = 0; rows[r].discard(d); cols[c].discard(d); boxes[r // 3 * 3 + c // 3].discard(d)
        return False
    go()
    return ["".join(map(str, row)) for row in g]
""",
     """def check(puzzle):
    src = list(puzzle)
    out = solve_sudoku(puzzle)
    assert puzzle == src, "input changed"
    out = ["".join(str(c) for c in row) for row in out]
    assert len(out) == 9 and all(len(r) == 9 for r in out), out
    want = set("123456789")
    for i in range(9):
        assert set(out[i]) == want and {out[r][i] for r in range(9)} == want, out
        assert {out[i // 3 * 3 + k // 3][i % 3 * 3 + k % 3] for k in range(9)} == want, out
    assert all(p == "." or p == o for pr, orow in zip(puzzle, out) for p, o in zip(pr, orow)), "givens changed"
check(["53..7....", "6..195...", ".98....6.", "8...6...3", "4..8.3..1", "7...2...6", ".6....28.", "...419..5", "....8..79"])
check(["8........", "..36.....", ".7..9.2..", ".5...7...", "....457..", "...1...3.", "..1....68", "..85...1.", ".9....4.."])
check(["..9748...", "7........", ".2.1.9...", "..7...24.", ".64.1.59.", ".98...3..", "...8.3.2.", "........6", "...2759.."])
"""),
    ("roman_to_int",
     "`roman_to_int(s)`: convert a Roman numeral to an int. Accept ONLY the standard form of the numbers 1 to 3999, "
     "the one that uses subtractive notation (4 is IV, 9 is IX, 40 is XL, 90 is XC, 400 is CD, 900 is CM) and never "
     "repeats a symbol more than three times. Raise ValueError for anything else: for example '', 'IIII', 'VV', "
     "'IL', 'IXI', 'XM', 'MMMM', 'iv', or a non-string.",
     """def roman_to_int(s):
    import re
    if not isinstance(s, str) or not s or not re.fullmatch(
            "M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", s):
        raise ValueError(s)
    val = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    total = 0
    for i, ch in enumerate(s):
        v = val[ch]
        total += -v if i + 1 < len(s) and val[s[i + 1]] > v else v
    return total
""",
     """import itertools
def to_roman(n):
    out = ""
    for v, s in ((1000,"M"),(900,"CM"),(500,"D"),(400,"CD"),(100,"C"),(90,"XC"),(50,"L"),(40,"XL"),(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")):
        while n >= v:
            out += s; n -= v
    return out
good = {to_roman(n): n for n in range(1, 4000)}
for s, n in good.items():
    assert roman_to_int(s) == n, s
bad = ["", "IIII", "VV", "IL", "IXI", "XM", "MMMM", "iv", "IIX", "VX", "LC", "DM", "CMCM", "XCX", "IVI", "A", "X I", " X", None, 4]
bad += ["".join(t) for k in range(1, 5) for t in itertools.product("IVXLCDM", repeat=k) if "".join(t) not in good]
for s in bad:
    try: roman_to_int(s)
    except ValueError: pass
    else: raise AssertionError("no ValueError for %r" % (s,))
"""),
    ("trap_rain_2d",
     "`trap_rain_2d(heights)`: `heights` is a list of equal-length rows of non-negative integers, the height of each "
     "cell of a terrain seen from above. Rain falls until no more water can stay; water runs off the outer edge and "
     "flows between cells that share a side. Return the total volume of water held. A grid with fewer than 3 rows or "
     "3 columns holds 0. Do not change the input.",
     """def trap_rain_2d(heights):
    import heapq
    if len(heights) < 3 or len(heights[0]) < 3:
        return 0
    R, C = len(heights), len(heights[0])
    seen = [[False] * C for _ in range(R)]
    heap = []
    for r in range(R):
        for c in range(C):
            if r in (0, R - 1) or c in (0, C - 1):
                heap.append((heights[r][c], r, c)); seen[r][c] = True
    heapq.heapify(heap)
    total = 0
    while heap:
        h, r, c = heapq.heappop(heap)
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C and not seen[nr][nc]:
                seen[nr][nc] = True
                total += max(0, h - heights[nr][nc])
                heapq.heappush(heap, (max(h, heights[nr][nc]), nr, nc))
    return total
""",
     """import random
assert trap_rain_2d([[1,4,3,1,3,2],[3,2,1,3,2,4],[2,3,3,2,3,1]]) == 4
assert trap_rain_2d([[3,3,3,3,3],[3,2,2,2,3],[3,2,1,2,3],[3,2,2,2,3],[3,3,3,3,3]]) == 10
assert trap_rain_2d([]) == 0 and trap_rain_2d([[5,5,5],[5,0,5]]) == 0 and trap_rain_2d([[5,5,5],[5,0,5],[5,5,5]]) == 5
assert trap_rain_2d([[9,9,9,9],[9,1,1,9],[9,1,1,2],[9,9,9,9]]) == 4
assert trap_rain_2d([[5,5,5,5,5],[5,1,5,0,5],[5,5,5,5,1]]) == 9
def brute(h):   # raise the water level cell by cell until nothing changes
    R, C = len(h), len(h[0])
    w = [[h[r][c] if r in (0, R - 1) or c in (0, C - 1) else 10 ** 6 for c in range(C)] for r in range(R)]
    changed = True
    while changed:
        changed = False
        for r in range(1, R - 1):
            for c in range(1, C - 1):
                v = max(h[r][c], min(w[r - 1][c], w[r + 1][c], w[r][c - 1], w[r][c + 1]))
                if v < w[r][c]:
                    w[r][c] = v; changed = True
    return sum(w[r][c] - h[r][c] for r in range(R) for c in range(C))
random.seed(4)
for _ in range(300):
    g = [[random.randint(0, 6) for _ in range(random.randint(3, 6))] for _ in range(1)] * 1
    C = len(g[0]); g = [[random.randint(0, 6) for _ in range(C)] for _ in range(random.randint(3, 6))]
    src = [list(r) for r in g]
    assert trap_rain_2d(g) == brute(g), g
    assert g == src
"""),
    ("text_justify",
     "`text_justify(words, width)`: lay the words out in lines of exactly `width` characters and return the list of "
     "lines. Pack as many words as fit into each line, with at least one space between words. Every line except the "
     "last is fully justified: the extra spaces are spread as evenly as possible between the words, and when they do "
     "not divide evenly the gaps on the left get one more space than the gaps on the right. A line with a single "
     "word, and the last line, are left-aligned and padded with spaces on the right. No word is longer than `width`.",
     """def text_justify(words, width):
    lines, cur, n = [], [], 0
    for w in words:
        if n + len(w) + len(cur) > width:
            gaps = len(cur) - 1
            if gaps == 0:
                lines.append(cur[0].ljust(width))
            else:
                sp, extra = divmod(width - n, gaps)
                lines.append("".join(x + " " * (sp + (i < extra)) for i, x in enumerate(cur[:-1])) + cur[-1])
            cur, n = [], 0
        cur.append(w); n += len(w)
    if cur:
        lines.append(" ".join(cur).ljust(width))
    return lines
""",
     """assert text_justify(["This", "is", "an", "example", "of", "text", "justification."], 16) == [
    "This    is    an", "example  of text", "justification.  "]
assert text_justify(["What", "must", "be", "acknowledgment", "shall", "be"], 16) == [
    "What   must   be", "acknowledgment  ", "shall be        "]
assert text_justify(["Science", "is", "what", "we", "understand", "well", "enough", "to", "explain", "to", "a",
                     "computer.", "Art", "is", "everything", "else", "we", "do"], 20) == [
    "Science  is  what we", "understand      well", "enough to explain to", "a  computer.  Art is",
    "everything  else  we", "do                  "]
assert text_justify(["a"], 1) == ["a"] and text_justify(["a", "b", "c"], 1) == ["a", "b", "c"]
assert text_justify(["ab", "cd", "ef"], 5) == ["ab cd", "ef   "] and text_justify([], 5) == []
assert text_justify(["a", "b", "c", "d", "e", "longword"], 8) == ["a  b c d", "e       ", "longword"]
"""),
    ("count_atoms",
     "`count_atoms(formula)`: parse a chemical formula and return a dict mapping each element to its number of atoms. "
     "An element is one uppercase letter optionally followed by lowercase letters. A count is an optional positive "
     "integer after an element or after a closing bracket (no number means 1). Groups use round brackets ( ) or "
     "square brackets [ ] and may nest; a count after a group multiplies everything in it. Examples: 'H2O' gives "
     "{'H': 2, 'O': 1}, 'K4[ON(SO3)2]2' gives {'K': 4, 'O': 14, 'N': 2, 'S': 4}. Raise ValueError for a malformed "
     "formula: an empty string, unbalanced or mismatched brackets, an empty group, a count of 0, a number with "
     "nothing before it, or any other character.",
     """def count_atoms(formula):
    import re
    from collections import Counter
    if not isinstance(formula, str) or not formula:
        raise ValueError(formula)
    toks = re.findall(r"[A-Z][a-z]*|\\d+|[()\\[\\]]|.", formula)
    stack, opens, i = [Counter()], [], 0
    def count():
        nonlocal i
        if i < len(toks) and toks[i].isdigit():
            n = int(toks[i]); i += 1
            if n == 0:
                raise ValueError(formula)
            return n
        return 1
    while i < len(toks):
        t = toks[i]; i += 1
        if t in "([":
            stack.append(Counter()); opens.append(t)
        elif t in ")]":
            if not opens or opens.pop() != {")": "(", "]": "["}[t] or not stack[-1]:
                raise ValueError(formula)
            grp = stack.pop(); n = count()
            for k, v in grp.items():
                stack[-1][k] += v * n
        elif t[0].isupper():
            stack[-1][t] += count()
        else:
            raise ValueError(formula)
    if opens:
        raise ValueError(formula)
    return dict(stack[0])
""",
     """assert dict(count_atoms("H2O")) == {"H": 2, "O": 1} and dict(count_atoms("Mg(OH)2")) == {"Mg": 1, "O": 2, "H": 2}
assert dict(count_atoms("K4[ON(SO3)2]2")) == {"K": 4, "O": 14, "N": 2, "S": 4}
assert dict(count_atoms("Be32")) == {"Be": 32} and dict(count_atoms("OHO")) == {"O": 2, "H": 1}
assert dict(count_atoms("((H)2)3")) == {"H": 6} and dict(count_atoms("Uuo12(C10H2)10")) == {"Uuo": 12, "C": 100, "H": 20}
assert dict(count_atoms("CH3[CH2]10COOH")) == {"C": 12, "H": 24, "O": 2}
for bad in ("", "h2o", "H2O)", "(H2O", "(H]2", "()2", "H0", "2H", "H-O", "H 2", "[(])", "(2H)"):
    try: count_atoms(bad)
    except ValueError: pass
    else: raise AssertionError("no ValueError for %r" % bad)
"""),
]

LOGIC_RULES = ("Work it out, then give the final answer on the last line in exactly this form:\n"
               "ANSWER: <answer>\n\n")

# id, question, accepted answers (compared after lowercasing and dropping spaces, commas and a final full stop)
LOGIC = [
    ("coin_ways", "In how many ways can you make exactly 100 cents using any number of coins worth 1, 5, 10, 25 and "
                  "50 cents? The order of the coins does not matter.", ["292"]),
    ("power_mod", "What are the last three digits of 7 to the power 2026?", ["649"]),
    ("no_adjacent_a", "How many strings of length 8 over the letters A, B and C contain no two A's next to each "
                      "other?", ["3344"]),
    ("prime_sum", "What is the sum of all prime numbers below 200?", ["4227"]),
    ("weekday_century", "1 March 2000 was a Wednesday. What day of the week is 1 March 2100 in the Gregorian "
                        "calendar? Answer with the day name only.", ["monday"]),
    ("crt", "What is the smallest positive integer that leaves remainder 3 when divided by 7, remainder 5 when "
            "divided by 11 and remainder 8 when divided by 13?", ["346"]),
    ("trailing_zeros", "How many zeros are at the end of 1000 factorial (1000!) written in base 10?", ["249"]),
    ("grid_paths", "On a grid you walk from the point (0,0) to the point (6,6), each step going one unit right or "
                   "one unit up. How many such paths do NOT pass through the point (3,3)?", ["524"]),
    ("has_digit_3", "How many integers from 1 to 10000 inclusive contain the digit 3 at least once?", ["3439"]),
    ("derangements", "Seven people each put their own hat in a box, and each then takes one hat at random. In how "
                     "many of the possible outcomes does nobody get their own hat?", ["1854"]),
    ("divisors", "How many positive divisors does 720720 have?", ["240"]),
    ("handshake_parity", "How many subsets of the set {1, 2, ..., 12} have a sum that is divisible by 3? Count the "
                         "empty set.", ["1376"]),
]

NEEDLES = []
