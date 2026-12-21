<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
`repo/billing.py` is a single 200-line module that does everything for invoices: money parsing and formatting, tax, discounts, the data model, a file importer, text rendering and the command line. Split it into a package `billing/` (and remove `billing.py`) with exactly this layout, moving each piece of code into the module named here:

- `billing/money.py`: `CENT`, `quantize`, `parse_money`, `format_money` (imports nothing from the package)
- `billing/tax.py`: `TAX_RATES`, `EXEMPT`, `tax_rate`, `compute_tax`
- `billing/discounts.py`: `CODES`, `apply_discount`
- `billing/models.py`: `LineItem`, `Invoice`
- `billing/importer.py`: `COLUMNS`, `load_invoice` and its helper
- `billing/render.py`: `WIDTH`, `render_invoice`
- `billing/cli.py`: `main`
- `billing/__main__.py`: so that `python -m billing FILE [--no-tax]` still works; it only calls `main` and contains no function definitions
- `billing/__init__.py`: only re-exports (no function, class or assignment statements, so no `__all__` either) so that `from billing import Invoice, LineItem, load_invoice, parse_money, format_money, render_invoice, apply_discount, compute_tax, tax_rate, main` keeps working

Behaviour must stay exactly the same: same output byte for byte, same error messages and exit codes. No code may be left duplicated: each function or class is defined exactly once, in the module named above, a constant is assigned only in its home module, and no two functions anywhere in the package may have identical bodies (a helper that was written twice becomes one shared function). Every module, `__main__.py` and `__init__.py` included, stays at or under 90 lines, and `billing/` holds no other `.py` files than the ones listed. Modules must not import from modules that sit "above" them. Layers, bottom to top: `money`; `tax` and `discounts` (each may import only `money`); `models` (may import `money`, `tax`, `discounts`); `importer` and `render` (may import only `money` and `models`, and not each other); `cli` on top.

Check with `python -m unittest discover -s tests -v` inside `repo/`; those tests must still pass afterwards. Standard library only.
