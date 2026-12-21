import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from ledgerctl.cli import main
from ledgerctl.money import format_cents, parse_cents
from ledgerctl.parser import parse_text

TEXT = """\
; sample
2024-01-05 Groceries
    expenses:food        45.20
    assets:cash         -45.20

2024-01-06 Salary
    assets:cash        1000.00
    income:job        -1000.00
"""


class Basics(unittest.TestCase):
    def test_money(self):
        self.assertEqual(parse_cents("-45.2"), -4520)
        self.assertEqual(format_cents(-4520), "-45.20")
        self.assertEqual(format_cents(5), "0.05")

    def test_parse(self):
        txns, errors = parse_text(TEXT)
        self.assertEqual(errors, [])
        self.assertEqual([t.description for t in txns], ["Groceries", "Salary"])
        self.assertEqual(txns[0].postings[0].cents, 4520)

    def test_balance(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "l.txt")
            with open(path, "w") as f:
                f.write(TEXT)
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([path, "balance"])
        self.assertEqual(code, 0)
        self.assertEqual(out.getvalue(), "      954.80  assets:cash\n"
                                         "       45.20  expenses:food\n"
                                         "    -1000.00  income:job\n"
                                         "------------\n"
                                         "        0.00\n")


if __name__ == "__main__":
    unittest.main()
