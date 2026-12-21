# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Quick checkable quality set (2026-11-29): 12 Python functions with hidden tests, 12 logic / arithmetic questions with
one right answer, 6 find-the-planted-fact prompts at about 100K and 150K tokens. Every task has ground truth here;
test_tasks.py proves the reference solutions pass and that a wrong one fails."""

CODE_RULES = ("Write a Python 3 function. Standard library only. Reply with one ```python code block that defines the "
              "function and nothing else: no examples, no tests, no explanation.\n\n")

# id, prompt, reference solution, test code (uses the function; raises AssertionError on a wrong result)
CODING = [
    ("merge_intervals",
     "`merge_intervals(intervals)`: `intervals` is a list of [start, end] pairs of integers in any order. Return a new "
     "list of merged intervals sorted by start. Intervals that touch (one ends where the next starts) are merged.",
     """def merge_intervals(intervals):
    out = []
    for s, e in sorted(intervals):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
""",
     """assert [list(x) for x in merge_intervals([[1,3],[2,6],[8,10],[15,18]])] == [[1,6],[8,10],[15,18]]
assert [list(x) for x in merge_intervals([[1,4],[4,5]])] == [[1,5]]
assert [list(x) for x in merge_intervals([])] == []
assert [list(x) for x in merge_intervals([[5,7],[1,2],[2,3],[6,9]])] == [[1,3],[5,9]]
assert [list(x) for x in merge_intervals([[1,10],[2,3],[4,5]])] == [[1,10]]
src = [[3,4],[1,2]]; merge_intervals(src); assert src == [[3,4],[1,2]]
"""),
    ("int_to_roman",
     "`int_to_roman(n)`: return the Roman numeral for an integer 1 <= n <= 3999 as a string, using subtractive "
     "notation (4 is IV, 9 is IX, 40 is XL and so on). Raise ValueError for any other n.",
     """def int_to_roman(n):
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 3999:
        raise ValueError(n)
    out = ""
    for v, s in ((1000,"M"),(900,"CM"),(500,"D"),(400,"CD"),(100,"C"),(90,"XC"),(50,"L"),(40,"XL"),(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")):
        while n >= v:
            out += s; n -= v
    return out
""",
     """assert int_to_roman(1) == "I" and int_to_roman(4) == "IV" and int_to_roman(9) == "IX"
assert int_to_roman(58) == "LVIII" and int_to_roman(1994) == "MCMXCIV" and int_to_roman(3999) == "MMMCMXCIX"
assert int_to_roman(444) == "CDXLIV" and int_to_roman(2026) == "MMXXVI"
for bad in (0, 4000, -3):
    try: int_to_roman(bad)
    except ValueError: pass
    else: raise AssertionError(bad)
"""),
    ("longest_palindrome",
     "`longest_palindrome(s)`: return the longest substring of `s` that reads the same forwards and backwards. When "
     "several have the same length, return the one that starts first. An empty string gives an empty string.",
     """def longest_palindrome(s):
    best = ""
    for i in range(len(s)):
        for a, b in ((i, i), (i, i + 1)):
            while a >= 0 and b < len(s) and s[a] == s[b]:
                a -= 1; b += 1
            if b - a - 1 > len(best):
                best = s[a + 1:b]
    return best
""",
     """assert longest_palindrome("babad") == "bab"
assert longest_palindrome("cbbd") == "bb"
assert longest_palindrome("") == "" and longest_palindrome("a") == "a"
assert longest_palindrome("forgeeksskeegfor") == "geeksskeeg"
assert longest_palindrome("abcda") == "a"
assert longest_palindrome("aacabdkacaa") == "aca"
"""),
    ("top_k_frequent",
     "`top_k_frequent(words, k)`: return the `k` most frequent strings in the list `words`, most frequent first. Words "
     "with the same count are ordered alphabetically. If there are fewer than `k` distinct words, return them all.",
     """def top_k_frequent(words, k):
    from collections import Counter
    c = Counter(words)
    return sorted(c, key=lambda w: (-c[w], w))[:k]
""",
     """assert top_k_frequent(["i","love","leetcode","i","love","coding"], 2) == ["i","love"]
assert top_k_frequent(["the","day","is","sunny","the","the","the","sunny","is","is"], 4) == ["the","is","sunny","day"]
assert top_k_frequent(["b","a","c"], 2) == ["a","b"]
assert top_k_frequent(["x"], 5) == ["x"] and top_k_frequent([], 3) == []
assert top_k_frequent(["b","b","a","a","c"], 3) == ["a","b","c"]
"""),
    ("parse_duration",
     "`parse_duration(text)`: parse a duration such as \"1h30m15s\", \"45m\", \"2h\" or \"90s\" and return the total "
     "number of seconds as an int. Units are h, m and s; each may appear at most once and they must be in the order "
     "h, m, s. Numbers are non-negative integers. Raise ValueError for anything else, including an empty string.",
     """def parse_duration(text):
    import re
    m = re.fullmatch(r"(?:(\\d+)h)?(?:(\\d+)m)?(?:(\\d+)s)?", text) if isinstance(text, str) else None
    if not m or not text:
        raise ValueError(text)
    h, mi, s = (int(x) if x else 0 for x in m.groups())
    return h * 3600 + mi * 60 + s
""",
     """assert parse_duration("1h30m15s") == 5415 and parse_duration("45m") == 2700
assert parse_duration("2h") == 7200 and parse_duration("90s") == 90 and parse_duration("1h5s") == 3605
assert parse_duration("0s") == 0 and parse_duration("10m120s") == 720
for bad in ("", "30m1h", "1h1h", "5", "1.5h", "h", "1d", " 1h", "-1h", "1h 5m"):
    try: parse_duration(bad)
    except ValueError: pass
    else: raise AssertionError(bad)
"""),
    ("first_index",
     "`first_index(a, x)`: `a` is a list of integers sorted in non-decreasing order and may contain duplicates. Return "
     "the index of the first occurrence of `x`, or -1 if `x` is not in the list. It must run in O(log n) time.",
     """def first_index(a, x):
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo < len(a) and a[lo] == x else -1
""",
     """assert first_index([1,2,2,2,3], 2) == 1 and first_index([1,2,3], 4) == -1 and first_index([], 1) == -1
assert first_index([5,5,5,5], 5) == 0 and first_index([1,3,5,7], 7) == 3 and first_index([1,3,5,7], 0) == -1
class Counting(list):   # counts every element the function looks at, by index, loop, `in` or .index()
    n = 0
    def __getitem__(self, i):
        Counting.n += 1
        return list.__getitem__(self, i)
    def __iter__(self):
        for i in range(len(self)):
            Counting.n += 1
            yield list.__getitem__(self, i)
    def __contains__(self, x):
        Counting.n += len(self)
        return list.__contains__(self, x)
    def index(self, *a):
        Counting.n += len(self)
        return list.index(self, *a)
    def count(self, x):
        Counting.n += len(self)
        return list.count(self, x)
big = Counting(range(0, 2000000, 2))
assert first_index(big, 1999998) == 999999 and first_index(big, 7) == -1
assert Counting.n < 200, "not O(log n): %d reads" % Counting.n
"""),
    ("spiral_order",
     "`spiral_order(matrix)`: `matrix` is a list of equal-length rows. Return all elements in clockwise spiral order, "
     "starting at the top-left and moving right first. An empty matrix gives an empty list. Do not change the input.",
     """def spiral_order(matrix):
    m = [list(r) for r in matrix]
    out = []
    while m and m[0]:
        out += m.pop(0)
        m = [list(r) for r in zip(*m)][::-1]
    return out
""",
     """assert spiral_order([[1,2,3],[4,5,6],[7,8,9]]) == [1,2,3,6,9,8,7,4,5]
assert spiral_order([[1,2,3,4],[5,6,7,8],[9,10,11,12]]) == [1,2,3,4,8,12,11,10,9,5,6,7]
assert spiral_order([]) == [] and spiral_order([[7]]) == [7]
assert spiral_order([[1],[2],[3]]) == [1,2,3] and spiral_order([[1,2,3]]) == [1,2,3]
src = [[1,2],[3,4]]; assert spiral_order(src) == [1,2,4,3] and src == [[1,2],[3,4]]
"""),
    ("eval_rpn",
     "`eval_rpn(tokens)`: evaluate an expression in Reverse Polish Notation. `tokens` is a list of strings: integers "
     "(possibly negative) and the operators +, -, * and /. Division truncates toward zero. Return an int. Raise "
     "ValueError when the expression is malformed (too few operands, or values left over at the end).",
     """def eval_rpn(tokens):
    st = []
    for t in tokens:
        if t in ("+", "-", "*", "/"):
            if len(st) < 2:
                raise ValueError("operands")
            b, a = st.pop(), st.pop()
            if t == "+": st.append(a + b)
            elif t == "-": st.append(a - b)
            elif t == "*": st.append(a * b)
            else:
                q = abs(a) // abs(b)
                st.append(q if (a < 0) == (b < 0) else -q)
        else:
            st.append(int(t))
    if len(st) != 1:
        raise ValueError("leftover")
    return st[0]
""",
     """assert eval_rpn(["2","1","+","3","*"]) == 9 and eval_rpn(["4","13","5","/","+"]) == 6
assert eval_rpn(["10","6","9","3","+","-11","*","/","*","17","+","5","+"]) == 22
assert eval_rpn(["7","-2","/"]) == -3 and eval_rpn(["-7","2","/"]) == -3 and eval_rpn(["42"]) == 42
assert isinstance(eval_rpn(["6","3","/"]), int)
for bad in (["1","+"], ["1","2"], []):
    try: eval_rpn(bad)
    except ValueError: pass
    else: raise AssertionError(bad)
"""),
    ("group_anagrams",
     "`group_anagrams(words)`: group the strings in `words` that are anagrams of each other (same letters, same "
     "counts, case-sensitive). Return a list of groups. Each group is sorted alphabetically, and the groups are "
     "sorted by their first word. Duplicates in the input stay as duplicates.",
     """def group_anagrams(words):
    g = {}
    for w in words:
        g.setdefault("".join(sorted(w)), []).append(w)
    return sorted((sorted(v) for v in g.values()), key=lambda v: v[0])
""",
     """assert group_anagrams(["eat","tea","tan","ate","nat","bat"]) == [["ate","eat","tea"],["bat"],["nat","tan"]]
assert group_anagrams([]) == [] and group_anagrams([""]) == [[""]]
assert group_anagrams(["ab","ba","ab"]) == [["ab","ab","ba"]]
assert group_anagrams(["Ab","bA","ab"]) == [["Ab","bA"],["ab"]]
assert group_anagrams(["z","a"]) == [["a"],["z"]]
"""),
    ("next_permutation",
     "`next_permutation(nums)`: return a new list holding the next lexicographically greater arrangement of the "
     "integers in `nums`. If `nums` is already the greatest arrangement, return the smallest one (sorted ascending). "
     "Do not change the input list.",
     """def next_permutation(nums):
    a = list(nums)
    i = len(a) - 2
    while i >= 0 and a[i] >= a[i + 1]:
        i -= 1
    if i < 0:
        return sorted(a)
    j = len(a) - 1
    while a[j] <= a[i]:
        j -= 1
    a[i], a[j] = a[j], a[i]
    a[i + 1:] = reversed(a[i + 1:])
    return a
""",
     """assert next_permutation([1,2,3]) == [1,3,2] and next_permutation([3,2,1]) == [1,2,3]
assert next_permutation([1,1,5]) == [1,5,1] and next_permutation([1,3,2]) == [2,1,3]
assert next_permutation([2,3,1,3,3]) == [2,3,3,1,3] and next_permutation([]) == [] and next_permutation([4]) == [4]
src = [1,2,3]; next_permutation(src); assert src == [1,2,3]
"""),
    ("count_islands",
     "`count_islands(grid)`: `grid` is a list of equal-length strings made of '1' (land) and '0' (water). Return the "
     "number of islands, where an island is a group of land cells connected horizontally or vertically (not "
     "diagonally). It must handle a 300 x 300 grid of all land without hitting Python's recursion limit.",
     """def count_islands(grid):
    seen, n = set(), 0
    for r in range(len(grid)):
        for c in range(len(grid[r])):
            if grid[r][c] == "1" and (r, c) not in seen:
                n += 1
                st = [(r, c)]; seen.add((r, c))
                while st:
                    y, x = st.pop()
                    for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
                        v = (y + dy, x + dx)
                        if 0 <= v[0] < len(grid) and 0 <= v[1] < len(grid[v[0]]) and grid[v[0]][v[1]] == "1" and v not in seen:
                            seen.add(v); st.append(v)
    return n
""",
     """assert count_islands(["11000","11000","00100","00011"]) == 3
assert count_islands(["11110","11010","11000","00000"]) == 1
assert count_islands([]) == 0 and count_islands(["0"]) == 0 and count_islands(["1"]) == 1
assert count_islands(["101","010","101"]) == 5
assert count_islands(["1" * 300] * 300) == 1
"""),
    ("shortest_path",
     "`shortest_path(graph, src, dst)`: `graph` maps a node name to a dict of {neighbour: weight} with non-negative "
     "weights; edges are one-way. Return the total weight of the cheapest path from `src` to `dst`, 0 when they are "
     "the same node, and -1 when `dst` cannot be reached. A node may appear only as a neighbour and not as a key.",
     """def shortest_path(graph, src, dst):
    import heapq
    dist, pq = {src: 0}, [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == dst:
            return d
        if d > dist.get(u, float("inf")):
            continue
        for v, w in graph.get(u, {}).items():
            if d + w < dist.get(v, float("inf")):
                dist[v] = d + w
                heapq.heappush(pq, (d + w, v))
    return -1
""",
     """g = {"a": {"b": 7, "c": 9, "f": 14}, "b": {"c": 10, "d": 15}, "c": {"d": 11, "f": 2}, "d": {"e": 6}, "f": {"e": 9}}
assert shortest_path(g, "a", "e") == 20 and shortest_path(g, "a", "a") == 0 and shortest_path(g, "e", "a") == -1
assert shortest_path(g, "a", "d") == 20 and shortest_path(g, "b", "f") == 12
assert shortest_path({"x": {"y": 0}}, "x", "y") == 0 and shortest_path({}, "p", "q") == -1
assert shortest_path({"s": {"t": 5, "u": 1}, "u": {"t": 1}}, "s", "t") == 2
"""),
]

LOGIC_RULES = ("Work it out briefly, then give the final answer on the last line in exactly this form:\n"
               "ANSWER: <answer>\n\n")

# id, question, accepted answers (compared lower-case, without spaces, commas or a trailing full stop)
LOGIC = [
    ("arith_mix", "What is 17 * 23 + 19 * 31?", ["980"]),
    ("train_time", "A train leaves at 9:40 in the morning and the trip takes 2 hours 35 minutes. At what time does it "
                   "arrive? Answer in 24-hour form HH:MM.", ["12:15"]),
    ("div_3_or_5", "How many integers from 1 to 200 inclusive are divisible by 3 or by 5, but not by both?", ["80"]),
    ("heights", "Alice is taller than Bob. Carol is shorter than Bob. Dave is taller than Alice. Who is the second "
                "tallest of the four? Answer with the name only.", ["alice"]),
    ("digit_sum", "What is the sum of the digits of 2 to the power 15?", ["26"]),
    ("sequence", "What is the next number in the sequence 2, 6, 12, 20, 30?", ["42"]),
    ("count_sevens", "How many times is the digit 7 written when you write out every integer from 1 to 100?", ["20"]),
    ("rectangle", "A rectangle has a perimeter of 36 and its length is twice its width. What is its area?", ["72"]),
    ("weekday", "Today is Wednesday. What day of the week will it be 100 days from now? Answer with the day name only.",
     ["friday"]),
    ("distinct_digits", "How many three-digit numbers (100 to 999) have three different digits?", ["648"]),
    ("percent_mix", "What is 15% of 240 plus two thirds of 90?", ["96"]),
    ("count_letters", "How many times does the letter r appear in the phrase \"strawberry raspberry\"?", ["6"]),
]

# planted-fact prompts: (id, depth in the unit of speed/probe.py, relative position of the fact)
NEEDLES = [("needle_100k_early", 85000, 0.1), ("needle_100k_mid", 85000, 0.5), ("needle_100k_late", 85000, 0.9),
           ("needle_150k_early", 128000, 0.1), ("needle_150k_mid", 128000, 0.5), ("needle_150k_late", 128000, 0.9)]
GATES = {"east": "584213", "west": "197640", "north": "730952"}   # the question asks for the east gate


def needle_prompt(depth, pos):
    """The filler of speed/probe.py (about 1.18 tokens per depth unit) with three gate codes planted: the east gate at
    `pos`, two others elsewhere as distractors."""
    notes = [f"Note {i}: the temple log for day {i} records {i*7%97} visitors, {i*3%11} lanterns lit and light rain.\n"
             for i in range(depth // 24)]
    spots = {"east": pos, "west": (pos + 0.33) % 1, "north": (pos + 0.66) % 1}
    for gate, p in sorted(spots.items(), key=lambda kv: -kv[1]):
        notes.insert(int(len(notes) * p), f"Keeper's memo: the override code for the {gate} gate is {GATES[gate]}.\n")
    return ("".join(notes) + "\nSomewhere in the notes above is a keeper's memo with the override code for the east gate. "
            "Reply with that code on one line in exactly this form:\nANSWER: <code>")
