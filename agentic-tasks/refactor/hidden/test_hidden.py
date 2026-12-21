# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
import ast
import hashlib
import importlib
import json
import os
import subprocess
import sys
import unittest
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(os.path.dirname(HERE), "repo")
PKG = os.path.join(REPO, "billing")
FIX = os.path.join(HERE, "fixtures")
MODULES = ["money", "tax", "discounts", "models", "importer", "render", "cli"]


def pkg_source(name):
    with open(os.path.join(PKG, name + ".py"), encoding="utf-8") as f:
        return f.read()


def internal_imports(name):
    """Names of sibling modules that billing/<name>.py imports."""
    found = set()
    for node in ast.walk(ast.parse(pkg_source(name))):
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            found.add(node.module)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and (node.module or "").startswith("billing"):
            found.add(node.module.split(".")[1] if "." in node.module else "")
        elif isinstance(node, ast.Import):
            for a in node.names:
                if a.name.startswith("billing."):
                    found.add(a.name.split(".")[1])
    return found


# ---------------------------------------------------------------- behaviour (old import path)
class Behaviour(unittest.TestCase):
    def test_parse_money(self):
        from billing import parse_money
        self.assertEqual(parse_money(" $1,049.99 "), Decimal("1049.99"))
        self.assertEqual(parse_money("-$2.005"), Decimal("-2.01"))
        self.assertEqual(parse_money("3"), Decimal("3.00"))
        for bad in ("abc", "$", "NaN", "1.2.3"):
            with self.assertRaises(ValueError) as cm:
                parse_money(bad)
            self.assertEqual(str(cm.exception), "bad money value: %r" % bad)

    def test_format_money(self):
        from billing import format_money
        self.assertEqual(format_money(Decimal("0")), "$0.00")
        self.assertEqual(format_money(Decimal("-1234567.895")), "-$1,234,567.90")

    def test_tax_rules(self):
        from billing import tax_rate
        self.assertEqual(tax_rate("CA", "general"), Decimal("0.0725"))
        self.assertEqual(tax_rate("NY", "clothing"), Decimal("0"))
        self.assertEqual(tax_rate("CA", "clothing"), Decimal("0.0725"))
        with self.assertRaises(ValueError):
            tax_rate("ZZ", "general")

    def test_discount_rules(self):
        from billing import apply_discount, LineItem
        items = [LineItem("a", "a", 25, Decimal("2.00"))]
        self.assertEqual(apply_discount(Decimal("50.00"), "bulk", items), Decimal("5.00"))
        self.assertEqual(apply_discount(Decimal("3.00"), "FLAT5", items), Decimal("3.00"))
        self.assertEqual(apply_discount(Decimal("50.00"), None, items), Decimal("0.00"))
        with self.assertRaises(ValueError):
            apply_discount(Decimal("50.00"), "zzz", items)

    def test_invoice_totals(self):
        from billing import load_invoice
        inv = load_invoice(os.path.join(FIX, "ny.csv"))
        self.assertEqual((inv.subtotal, inv.discount, inv.tax, inv.total),
                         (Decimal("786.45"), Decimal("117.97"), Decimal("6.06"), Decimal("674.54")))

    def test_render_matches_golden(self):
        from billing import load_invoice, render_invoice
        golden = json.load(open(os.path.join(HERE, "golden.json")))
        inv = load_invoice(os.path.join(FIX, "sample.csv"))
        self.assertEqual(render_invoice(inv), golden["sample"][2])
        self.assertEqual(render_invoice(inv, show_tax=False), golden["sample_notax"][2])

    def test_cli_golden_all_cases(self):
        golden = json.load(open(os.path.join(HERE, "golden.json")))
        for name, (args, code, out, err) in golden.items():
            argv = [os.path.join(FIX, a) if a.endswith(".csv") and a != "nope.csv" else a for a in args]
            p = subprocess.run([sys.executable, "-B", "-m", "billing"] + argv, cwd=REPO, capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stdout, p.stderr.replace(FIX + os.sep, "")), (code, out, err), name)

    def test_main_returns_codes(self):
        from billing import main
        self.assertEqual(main([os.path.join(FIX, "or.csv"), "--no-tax"]), 0)
        self.assertEqual(main([os.path.join(FIX, "badcode.csv")]), 1)
        self.assertEqual(main([]), 2)


# ---------------------------------------------------------------- layout
class Layout(unittest.TestCase):
    def test_single_file_module_is_gone(self):
        self.assertFalse(os.path.exists(os.path.join(REPO, "billing.py")))
        self.assertTrue(os.path.isdir(PKG))

    def test_all_named_modules_exist(self):
        for m in MODULES + ["__init__", "__main__"]:
            self.assertTrue(os.path.isfile(os.path.join(PKG, m + ".py")), m)

    def test_symbols_live_in_named_modules(self):
        expect = {
            "money": ["CENT", "quantize", "parse_money", "format_money"],
            "tax": ["TAX_RATES", "EXEMPT", "tax_rate", "compute_tax"],
            "discounts": ["CODES", "apply_discount"],
            "models": ["LineItem", "Invoice"],
            "importer": ["COLUMNS", "load_invoice"],
            "render": ["WIDTH", "render_invoice"],
            "cli": ["main"],
        }
        for mod, names in expect.items():
            m = importlib.import_module("billing." + mod)
            for n in names:
                self.assertTrue(hasattr(m, n), "%s.%s" % (mod, n))
                obj = getattr(m, n)
                if callable(obj):
                    self.assertEqual(obj.__module__, "billing." + mod, "%s.%s" % (mod, n))

    def test_init_reexports_same_objects_and_defines_nothing(self):
        import billing
        from billing import money, tax, discounts, models, importer, render, cli
        self.assertIs(billing.parse_money, money.parse_money)
        self.assertIs(billing.format_money, money.format_money)
        self.assertIs(billing.tax_rate, tax.tax_rate)
        self.assertIs(billing.compute_tax, tax.compute_tax)
        self.assertIs(billing.apply_discount, discounts.apply_discount)
        self.assertIs(billing.Invoice, models.Invoice)
        self.assertIs(billing.LineItem, models.LineItem)
        self.assertIs(billing.load_invoice, importer.load_invoice)
        self.assertIs(billing.render_invoice, render.render_invoice)
        self.assertIs(billing.main, cli.main)
        tree = ast.parse(pkg_source("__init__"))
        defs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Assign))]
        self.assertEqual(defs, [])

    def test_python_dash_m_uses_dunder_main(self):
        src = pkg_source("__main__")
        self.assertIn("main", src)
        self.assertNotIn("def ", src)

    def test_money_is_a_leaf(self):
        self.assertEqual(internal_imports("money"), set())

    def test_layering(self):
        self.assertLessEqual(internal_imports("tax"), {"money"})
        self.assertLessEqual(internal_imports("discounts"), {"money"})
        self.assertLessEqual(internal_imports("models"), {"money", "tax", "discounts"})
        self.assertLessEqual(internal_imports("render"), {"money", "models"})
        self.assertLessEqual(internal_imports("importer"), {"money", "models"})

    def test_no_function_or_class_defined_twice(self):
        seen = {}
        for m in MODULES:
            for node in ast.parse(pkg_source(m)).body:
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                    self.assertNotIn(node.name, seen, "%s defined in %s and %s" % (node.name, seen.get(node.name), m))
                    seen[node.name] = m
        self.assertGreaterEqual(len(seen), 10)

    def test_no_duplicated_function_bodies(self):
        seen = {}
        for m in MODULES:
            for node in ast.walk(ast.parse(pkg_source(m))):
                if isinstance(node, ast.FunctionDef) and len(node.body) >= 2:
                    key = hashlib.md5(ast.dump(ast.Module(body=node.body, type_ignores=[])).encode()).hexdigest()
                    self.assertNotIn(key, seen, "%s.%s duplicates %s" % (m, node.name, seen.get(key)))
                    seen[key] = "%s.%s" % (m, node.name)

    def test_modules_stay_small(self):
        for m in MODULES:
            self.assertLessEqual(len(pkg_source(m).splitlines()), 90, m)

    def test_no_stray_python_files(self):
        names = {f for f in os.listdir(PKG) if f.endswith(".py")}
        self.assertEqual(names, {m + ".py" for m in MODULES} | {"__init__.py", "__main__.py"})

    def test_constants_not_copied_into_other_modules(self):
        for m in MODULES:
            tree = ast.parse(pkg_source(m))
            targets = {t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
            for const, home in (("TAX_RATES", "tax"), ("CODES", "discounts"), ("COLUMNS", "importer"), ("WIDTH", "render"), ("CENT", "money")):
                if m != home:
                    self.assertNotIn(const, targets, "%s assigned in %s" % (const, m))


if __name__ == "__main__":
    unittest.main()
