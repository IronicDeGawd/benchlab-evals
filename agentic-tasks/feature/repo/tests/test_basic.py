import os
import unittest

from querytool.parser import parse
from querytool.ast import Compare, And
from querytool.evaluator import evaluate
from querytool.formatter import to_text, render_table
from querytool.errors import QueryError
from querytool.cli import main

DATA = os.path.join(os.path.dirname(__file__), "data.csv")


class Basics(unittest.TestCase):
    def test_parse_compare(self):
        self.assertEqual(parse("qty > 3"), Compare("qty", ">", "3"))

    def test_parse_and(self):
        self.assertIsInstance(parse("a = 1 AND b = 2"), And)

    def test_bad_query(self):
        with self.assertRaises(QueryError):
            parse("qty >")

    def test_evaluate(self):
        self.assertTrue(evaluate(parse("qty >= 5"), {"qty": "5"}))
        self.assertFalse(evaluate(parse("status = open"), {"status": "closed"}))

    def test_to_text(self):
        self.assertEqual(to_text(parse("status=open")), 'status = "open"')

    def test_table(self):
        self.assertEqual(render_table([{"a": "1"}], ["a"]), "a\n-\n1\n")

    def test_cli(self):
        self.assertEqual(main([DATA, "status = open", "--columns", "id"]), 0)


if __name__ == "__main__":
    unittest.main()
