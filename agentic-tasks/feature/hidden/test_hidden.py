# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
import os
import subprocess
import sys
import tempfile
import unittest

from querytool.errors import QueryError
from querytool.evaluator import evaluate
from querytool.formatter import to_text
from querytool.parser import parse

REPO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "repo")

CSV = (
    "id,name,status,qty\n"
    "1,widget,open,5\n"
    "2,gadget,closed,12\n"
    "3,gizmo,blocked,0\n"
    '4,"thing, big",open,07\n'
    '5,"say ""hi""",done,3\n'
)


def ev(q, rec):
    return evaluate(parse(q), rec)


def cli(*args):
    p = subprocess.run([sys.executable, "-m", "querytool", *args], cwd=REPO, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


class InEvaluation(unittest.TestCase):
    def test_in_matches_any(self):
        self.assertTrue(ev("status in (open, blocked)", {"status": "blocked"}))
        self.assertFalse(ev("status in (open, blocked)", {"status": "closed"}))

    def test_single_value(self):
        self.assertTrue(ev("status in (open)", {"status": "open"}))

    def test_not_in(self):
        self.assertTrue(ev("status not in (open, blocked)", {"status": "closed"}))
        self.assertFalse(ev("status not in (open, blocked)", {"status": "open"}))

    def test_keywords_any_case(self):
        self.assertTrue(ev("status IN (open)", {"status": "open"}))
        self.assertTrue(ev("status Not In (open)", {"status": "closed"}))

    def test_numeric_equality(self):
        self.assertTrue(ev("qty in (5, 7)", {"qty": "07"}))
        self.assertTrue(ev("qty in (1.50)", {"qty": "1.5"}))
        self.assertFalse(ev("qty in (5, 7)", {"qty": "6"}))

    def test_string_equality_is_case_sensitive(self):
        self.assertFalse(ev("status in (Open)", {"status": "open"}))

    def test_quoted_values(self):
        self.assertTrue(ev('name in ("thing, big", gizmo)', {"name": "thing, big"}))
        self.assertTrue(ev('name in ("a (b)")', {"name": "a (b)"}))
        self.assertTrue(ev('name in ("say \\"hi\\"")', {"name": 'say "hi"'}))

    def test_missing_field_is_false_both_ways(self):
        self.assertFalse(ev("color in (red)", {"status": "open"}))
        self.assertFalse(ev("color not in (red)", {"status": "open"}))

    def test_combined_with_and_or(self):
        q = "status in (open, blocked) and qty > 3 or name = gizmo"
        self.assertTrue(ev(q, {"status": "open", "qty": "5", "name": "x"}))
        self.assertFalse(ev(q, {"status": "open", "qty": "2", "name": "x"}))
        self.assertTrue(ev(q, {"status": "closed", "qty": "0", "name": "gizmo"}))

    def test_existing_operators_unchanged(self):
        self.assertTrue(ev("qty != 4", {"qty": "5"}))
        self.assertFalse(ev("qty != 4", {}))


class InSyntaxErrors(unittest.TestCase):
    def assertQueryError(self, q):
        with self.assertRaises(QueryError):
            parse(q)

    def test_empty_list(self):
        self.assertQueryError("status in ()")

    def test_trailing_comma(self):
        self.assertQueryError("status in (a, b,)")

    def test_double_comma_and_leading_comma(self):
        self.assertQueryError("status in (a,, b)")
        self.assertQueryError("status in (, a)")

    def test_missing_close_paren(self):
        self.assertQueryError("status in (a, b")

    def test_missing_open_paren_or_not_without_in(self):
        self.assertQueryError("status in a, b")
        self.assertQueryError("status not (a)")

    def test_missing_comma_between_values(self):
        self.assertQueryError("status in (a b)")

    def test_parens_still_rejected_elsewhere(self):
        self.assertQueryError("(status = a)")
        self.assertQueryError("status = (a)")


class CanonicalText(unittest.TestCase):
    def test_in(self):
        self.assertEqual(to_text(parse("status in (open,blocked)")), 'status in ("open", "blocked")')

    def test_not_in(self):
        self.assertEqual(to_text(parse("status NOT IN (open)")), 'status not in ("open")')

    def test_quoting(self):
        self.assertEqual(to_text(parse('name in ("a, b", "q\\"x")')), 'name in ("a, b", "q\\"x")')

    def test_inside_and_or(self):
        q = "a in (1, 2) and b = 3 or c not in (4)"
        self.assertEqual(to_text(parse(q)), 'a in ("1", "2") and b = "3" or c not in ("4")')
        q2 = "x = 1 and y in (2) or z = 3"
        self.assertEqual(to_text(parse(q2)), 'x = "1" and y in ("2") or z = "3"')


class Cli(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "d.csv")
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(CSV)

    def tearDown(self):
        self.dir.cleanup()

    def test_filter_in(self):
        code, out, err = cli(self.path, "status in (open, blocked)", "--columns", "id,status")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "id  status\n--  -------\n1   open\n3   blocked\n4   open\n")

    def test_filter_not_in(self):
        code, out, _ = cli(self.path, "status not in (open, blocked)", "--columns", "id")
        self.assertEqual((code, out), (0, "id\n--\n2\n5\n"))

    def test_explain_shows_canonical_in(self):
        code, out, _ = cli(self.path, "status in (open,done) and qty > 2", "--columns", "id", "--explain")
        self.assertEqual(code, 0)
        self.assertEqual(out, 'query: status in ("open", "done") and qty > "2"\nid\n--\n1\n4\n5\n')

    def test_cli_error_exit(self):
        code, out, err = cli(self.path, "status in ()")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertTrue(err.startswith("error: "))
        code, _, err = cli(self.path, "status in (a, b")
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("error: "))


if __name__ == "__main__":
    unittest.main()
