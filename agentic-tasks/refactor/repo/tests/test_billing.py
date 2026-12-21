import os
import subprocess
import sys
import unittest
from decimal import Decimal

from billing import Invoice, LineItem, load_invoice, parse_money, format_money, render_invoice

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SAMPLE = os.path.join(HERE, "sample.csv")


class Money(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_money("$1,049.99"), Decimal("1049.99"))
        self.assertEqual(parse_money("-2.005"), Decimal("-2.01"))

    def test_format(self):
        self.assertEqual(format_money(Decimal("-1234.5")), "-$1,234.50")

    def test_bad(self):
        with self.assertRaises(ValueError):
            parse_money("abc")


class Invoices(unittest.TestCase):
    def test_totals(self):
        inv = load_invoice(SAMPLE)
        self.assertEqual(inv.subtotal, Decimal("3316.97"))
        self.assertEqual(inv.discount, Decimal("331.70"))
        self.assertEqual(inv.tax, Decimal("213.69"))
        self.assertEqual(inv.total, Decimal("3198.96"))

    def test_render_has_total(self):
        self.assertIn("Total                                      $3,198.96\n", render_invoice(load_invoice(SAMPLE)))

    def test_cli(self):
        p = subprocess.run([sys.executable, "-m", "billing", SAMPLE], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertTrue(p.stdout.startswith("Invoice INV-100\n"))


if __name__ == "__main__":
    unittest.main()
