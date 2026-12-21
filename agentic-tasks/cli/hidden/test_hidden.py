# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
import os
import subprocess
import sys
import tempfile
import unittest

from ledgerctl.parser import parse_text

REPO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "repo")

MAIN = """\
; household
2024-03-01 Rent
    expenses:rent          800.00
    assets:bank

2024-01-05 Groceries and a very long description line
    expenses:food        45.20
    assets:cash         -45.20

2024-01-05 Coffee
    expenses:eating out   3.5
    assets:cash

2024-02-10 Salary
    assets:bank        2000
    income:job        -2000.00

2024-02-10 Transfer
    assets:cash          100.00
    assets:bank         -100.00
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "l.txt")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, text, *args, file=True):
        if text is not None:
            with open(self.path, "w", encoding="utf-8") as f:
                f.write(text)
        argv = ([self.path] if file else []) + list(args)
        p = subprocess.run([sys.executable, "-B", "-m", "ledgerctl"] + argv, cwd=REPO, capture_output=True, text=True)
        return p.returncode, p.stdout, p.stderr.replace(self.path, "FILE")


class Parsing(Base):
    def test_inferred_amount_and_single_space_account(self):
        txns, errors = parse_text(MAIN)
        self.assertEqual(errors, [])
        self.assertEqual(len(txns), 5)
        coffee = [t for t in txns if t.description == "Coffee"][0]
        self.assertEqual([(p.account, p.cents) for p in coffee.postings], [("expenses:eating out", 350), ("assets:cash", -350)])
        rent = txns[0]
        self.assertEqual(rent.postings[1].cents, -80000)

    def test_tab_separator(self):
        txns, errors = parse_text("2024-01-01 T\n\ta:b\t5\n\tc d\t-5\n")
        self.assertEqual(errors, [])
        self.assertEqual([(p.account, p.cents) for p in txns[0].postings], [("a:b", 500), ("c d", -500)])

    def test_empty_description(self):
        txns, errors = parse_text("2024-01-01\n    a  1\n    b  -1\n")
        self.assertEqual((txns[0].description, errors), ("", []))

    def test_errors_returned_with_lines(self):
        txns, errors = parse_text("2024-02-30 X\n    a  1\n    b  -1\n")
        self.assertEqual((txns, errors), ([], [(1, "invalid date '2024-02-30'")]))


class Balance(Base):
    def test_plain(self):
        code, out, err = self.run_cli(MAIN, "balance")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(out, "     1100.00  assets:bank\n"
                              "       51.30  assets:cash\n"
                              "        3.50  expenses:eating out\n"
                              "       45.20  expenses:food\n"
                              "      800.00  expenses:rent\n"
                              "    -2000.00  income:job\n"
                              "------------\n"
                              "        0.00\n")

    def test_prefix(self):
        code, out, _ = self.run_cli(MAIN, "balance", "expenses")
        self.assertEqual(out, "        3.50  expenses:eating out\n"
                              "       45.20  expenses:food\n"
                              "      800.00  expenses:rent\n"
                              "------------\n"
                              "      848.70\n")

    def test_prefix_is_not_substring(self):
        code, out, _ = self.run_cli(MAIN, "balance", "assets:ba")
        self.assertEqual((code, out), (0, ""))
        code, out, _ = self.run_cli(MAIN, "balance", "assets:bank")
        self.assertEqual(out, "     1100.00  assets:bank\n------------\n     1100.00\n")

    def test_zero_accounts_hidden_unless_all(self):
        text = "2024-01-01 A\n    x  5\n    y  -5\n\n2024-01-02 B\n    x  -5\n    z  5\n"
        code, out, _ = self.run_cli(text, "balance")
        self.assertEqual(out, "       -5.00  y\n        5.00  z\n------------\n        0.00\n")
        code, out, _ = self.run_cli(text, "balance", "--all")
        self.assertEqual(out, "        0.00  x\n       -5.00  y\n        5.00  z\n------------\n        0.00\n")

    def test_nothing_to_print_prints_nothing(self):
        text = "2024-01-01 A\n    x  5\n    y  -5\n\n2024-01-02 B\n    x  -5\n    y  5\n"
        self.assertEqual(self.run_cli(text, "balance"), (0, "", ""))
        self.assertEqual(self.run_cli("", "balance"), (0, "", ""))

    def test_date_range_inclusive(self):
        code, out, _ = self.run_cli(MAIN, "balance", "assets:cash", "--from", "2024-01-05", "--to", "2024-01-05")
        self.assertEqual(out, "      -48.70  assets:cash\n------------\n      -48.70\n")
        code, out, _ = self.run_cli(MAIN, "balance", "income", "--to", "2024-02-09")
        self.assertEqual((code, out), (0, ""))
        code, out, _ = self.run_cli(MAIN, "balance", "income", "--from", "2024-02-10")
        self.assertEqual(out, "    -2000.00  income:job\n------------\n    -2000.00\n")


def reg(date, desc, amount, running):
    return "%s  %s  %s  %s" % (date, desc[:20].ljust(20), amount.rjust(10), running.rjust(10))


class Register(Base):
    def test_register_order_and_running_total(self):
        code, out, err = self.run_cli(MAIN, "register", "assets:cash")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines(), [
            reg("2024-01-05", "Groceries and a very long description line", "-45.20", "-45.20"),
            reg("2024-01-05", "Coffee", "-3.50", "-48.70"),
            reg("2024-02-10", "Transfer", "100.00", "51.30"),
        ])
        self.assertTrue(out.endswith("\n"))

    def test_register_prefix_includes_children_and_stable_order(self):
        code, out, _ = self.run_cli(MAIN, "register", "assets")
        self.assertEqual(out.splitlines(), [
            reg("2024-01-05", "Groceries and a very long", "-45.20", "-45.20"),
            reg("2024-01-05", "Coffee", "-3.50", "-48.70"),
            reg("2024-02-10", "Salary", "2000.00", "1951.30"),
            reg("2024-02-10", "Transfer", "100.00", "2051.30"),
            reg("2024-02-10", "Transfer", "-100.00", "1951.30"),
            reg("2024-03-01", "Rent", "-800.00", "1151.30"),
        ])

    def test_register_date_filter_restarts_running_total(self):
        code, out, _ = self.run_cli(MAIN, "register", "assets:cash", "--from", "2024-02-01")
        self.assertEqual(out, reg("2024-02-10", "Transfer", "100.00", "100.00") + "\n")

    def test_register_no_match(self):
        self.assertEqual(self.run_cli(MAIN, "register", "nothing"), (0, "", ""))

    def test_register_requires_account(self):
        code, out, err = self.run_cli(MAIN, "register")
        self.assertEqual((code, out), (2, ""))


class Check(Base):
    def test_ok(self):
        self.assertEqual(self.run_cli(MAIN, "check"), (0, "ok: 5 transactions\n", ""))

    def test_ok_empty_and_singular_word(self):
        self.assertEqual(self.run_cli("", "check"), (0, "ok: 0 transactions\n", ""))
        self.assertEqual(self.run_cli("2024-01-01 a\n  x  1\n  y  -1\n", "check"), (0, "ok: 1 transactions\n", ""))

    def test_all_errors_reported_in_order(self):
        text = (
            "    stray  1\n"                       # 1 unexpected
            "2024-13-01 bad month\n"               # 2 invalid date
            "    a  1\n"                           # skipped silently
            "\n"                                   # 4
            "    after blank  1\n"                 # 5 unexpected (after a blank line)
            "2024-01-01 one posting\n"             # 6 fewer than two
            "    a  1\n"
            "\n"
            "2024-01-02 two blanks\n"              # 9 more than one without amount
            "    a\n"
            "    b\n"
            "    c  5\n"
            "\n"
            "2024-01-03 off\n"                     # 14 unbalanced +0.10
            "    a  1.10\n"
            "    b  -1\n"
            "\n"
            "2024-01-04 off negative\n"            # 18 unbalanced -2.50
            "    a  -2.5\n"
            "    b  0\n"
            "\n"
            "2024-01-05 badamt\n"                  # 22 header, 23 bad amount, 24 bad amount
            "    a  12,5\n"
            "    b  1e3\n"
            "    c  -5\n"
            "\n"
            "garbage line\n"                       # 27 invalid date 'garbage'
            "2024-01-06 fine\n"
            "    a  1\n"
            "    b  -1\n"
        )
        code, out, err = self.run_cli(text, "check")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertEqual(err.splitlines(), [
            "FILE:1: unexpected line",
            "FILE:2: invalid date '2024-13-01'",
            "FILE:5: unexpected line",
            "FILE:6: transaction has fewer than two postings",
            "FILE:9: more than one posting without amount",
            "FILE:14: unbalanced transaction (off by 0.10)",
            "FILE:18: unbalanced transaction (off by -2.50)",
            "FILE:23: bad amount '12,5'",
            "FILE:24: bad amount '1e3'",
            "FILE:27: invalid date 'garbage'",
        ])

    def test_amount_forms(self):
        text = "2024-01-01 forms\n    a  +5\n    b  -4.5\n    c  -.5\n"
        code, out, err = self.run_cli(text, "check")
        self.assertEqual(code, 1)
        self.assertEqual(err, "FILE:4: bad amount '-.5'\n")
        code, out, err = self.run_cli("2024-01-01 forms\n    a  +5\n    b  -5.00\n", "check")
        self.assertEqual((code, out), (0, "ok: 1 transactions\n"))

    def test_leap_day(self):
        self.assertEqual(self.run_cli("2024-02-29 x\n a  1\n b  -1\n", "check")[0], 0)
        self.assertEqual(self.run_cli("2023-02-29 x\n a  1\n b  -1\n", "check")[2], "FILE:1: invalid date '2023-02-29'\n")

    def test_every_command_validates_first(self):
        text = "2024-01-01 off\n    a  1\n    b  -2\n"
        for cmd in (["balance"], ["register", "a"], ["check"]):
            code, out, err = self.run_cli(text, *cmd)
            self.assertEqual((code, out, err), (1, "", "FILE:1: unbalanced transaction (off by -1.00)\n"), cmd)


class Usage(Base):
    def test_unreadable_file(self):
        p = subprocess.run([sys.executable, "-B", "-m", "ledgerctl", "/nonexistent/x.txt", "check"], cwd=REPO, capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout, p.stderr), (2, "", "error: cannot read /nonexistent/x.txt\n"))

    def test_bad_dates_exit_2(self):
        for opt in ("--from", "--to"):
            code, out, err = self.run_cli(MAIN, "balance", opt, "2024-02-30")
            self.assertEqual((code, out, err), (2, "", "error: bad date '2024-02-30'\n"))
        code, out, err = self.run_cli(MAIN, "register", "assets", "--from", "yesterday")
        self.assertEqual((code, out, err), (2, "", "error: bad date 'yesterday'\n"))

    def test_bad_date_checked_before_file_is_read(self):
        p = subprocess.run([sys.executable, "-B", "-m", "ledgerctl", "/nonexistent/x.txt", "balance", "--to", "nope"], cwd=REPO, capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stderr), (2, "error: bad date 'nope'\n"))

    def test_unknown_command_and_no_command(self):
        self.assertEqual(self.run_cli(MAIN, "frobnicate")[0], 2)
        self.assertEqual(self.run_cli(MAIN)[0], 2)
        self.assertEqual(self.run_cli(None, file=False)[0], 2)


if __name__ == "__main__":
    unittest.main()
