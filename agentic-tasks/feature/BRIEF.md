<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
`repo/` holds `querytool`, a small CSV filter (`python -m querytool FILE.csv "QUERY" [--columns a,b] [--explain]`). It supports comparisons joined with `and` / `or`. Add a set-membership operator to the query language, everywhere the language is handled:

- `status in (open, blocked)` is true when the record's `status` equals any listed value. `status not in (open, blocked)` is the negation. `in` and `not in` are keywords in any letter case (`IN`, `Not In`).
- Values in the list are separated by commas and may be bare words, numbers, or double-quoted strings (which may contain spaces, commas and parentheses, e.g. `name in ("thing, big", gizmo)`). Matching uses the same equality as `=` (so `qty in (5, 7)` matches a record whose qty is `07`).
- If the record has no such field, both `in` and `not in` are false (same rule as the other operators).
- `in ()` (empty list), a trailing or doubled comma, or a missing `)` is a query error, reported like every other query error (stderr starts with `error: `, exit code 2).
- `--explain` keeps its existing output shape: one first line `query: <canonical text>` (the canonical text of the whole query), then the result table. The new forms appear in that canonical text as `status in ("open", "blocked")` and `status not in ("open")`: always the lowercase keywords `in` / `not in` whatever case was typed, values always double-quoted, separated by `, `, and the existing rules for `and`/`or` and parentheses still apply.
- A field literally named `in` or `not` is not supported; you do not need to handle it.

Check your work with `python -m unittest discover -s tests -v` inside `repo/` (those tests must keep passing). Standard library only.
