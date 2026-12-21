"""billing: invoices with tax and discounts.

Usage: python billing.py FILE [--no-tax]
"""
import csv
import sys
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from typing import List, Optional

WIDTH = 52
COLUMNS = ["sku", "description", "qty", "unit_price", "category"]

CENT = Decimal("0.01")


def quantize(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def parse_money(text):
    s = text.strip().replace(",", "")
    neg = s.startswith("-")
    s = s.lstrip("-")
    if s.startswith("$"):
        s = s[1:]
    try:
        v = Decimal(s)
    except InvalidOperation:
        raise ValueError("bad money value: %r" % text) from None
    if not v.is_finite():
        raise ValueError("bad money value: %r" % text)
    return quantize(-v if neg else v)


def format_money(amount):
    q = quantize(amount)
    sign = "-" if q < 0 else ""
    return "%s$%s" % (sign, "{:,.2f}".format(abs(q)))


CODES = {
    "SAVE10": ("percent", Decimal("10")),
    "FLAT5": ("flat", Decimal("5.00")),
    "BULK": ("bulk", Decimal("0")),
}


def apply_discount(subtotal, code, items):
    """Amount (>= 0, never more than the subtotal) taken off for `code`."""
    if not code:
        return Decimal("0.00")
    code = code.upper()
    if code not in CODES:
        raise ValueError("unknown discount code: %s" % code)
    kind, value = CODES[code]
    if kind == "percent":
        amount = quantize(subtotal * value / 100)
    elif kind == "flat":
        amount = value
    else:
        units = sum(i.qty for i in items)
        pct = 15 if units >= 50 else 10 if units >= 20 else 0
        amount = quantize(subtotal * pct / 100)
    return min(amount, subtotal)


@dataclass
class LineItem:
    sku: str
    description: str
    qty: int
    unit_price: Decimal
    category: str = "general"

    @property
    def total(self):
        return quantize(self.qty * self.unit_price)


@dataclass
class Invoice:
    number: str
    customer: str
    region: str
    items: List[LineItem] = field(default_factory=list)
    discount_code: Optional[str] = None

    @property
    def subtotal(self):
        return sum((i.total for i in self.items), Decimal("0.00"))

    @property
    def discount(self):
        return apply_discount(self.subtotal, self.discount_code, self.items)

    @property
    def tax(self):
        return compute_tax(self.items, self.region, self.discount)

    @property
    def total(self):
        return self.subtotal - self.discount + self.tax


TAX_RATES = {
    "CA": Decimal("0.0725"),
    "NY": Decimal("0.04"),
    "TX": Decimal("0.0625"),
    "OR": Decimal("0"),
}
EXEMPT = {
    "CA": {"food"},
    "NY": {"clothing", "food"},
    "TX": {"food"},
}


def tax_rate(region, category):
    if region not in TAX_RATES:
        raise ValueError("unknown region: %s" % region)
    if category in EXEMPT.get(region, ()):
        return Decimal("0")
    return TAX_RATES[region]


def compute_tax(items, region, discount=Decimal("0.00")):
    """Tax on the items after the discount has been spread proportionally over them."""
    subtotal = sum((i.total for i in items), Decimal("0.00"))
    factor = (subtotal - discount) / subtotal if subtotal else Decimal("1")
    raw = sum((i.total * tax_rate(region, i.category) for i in items), Decimal("0"))
    return quantize(raw * factor)


def load_invoice(path):
    meta = {}
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            if not line.strip():
                continue
            if line.startswith("#"):
                key, _, value = line[1:].partition(":")
                meta[key.strip().lower()] = value.strip()
            else:
                rows.append((lineno, line))
    for key in ("number", "customer", "region"):
        if not meta.get(key):
            raise ValueError("missing field: %s" % key)
    inv = Invoice(meta["number"], meta["customer"], meta["region"], [], meta.get("discount") or None)
    if not rows:
        raise ValueError("no line items")
    for lineno, cells in _read(rows):
        if len(cells) not in (4, 5):
            raise ValueError("line %d: expected 4 or 5 columns" % lineno)
        try:
            qty = int(cells[2])
        except ValueError:
            qty = 0
        if qty <= 0:
            raise ValueError("line %d: bad quantity %r" % (lineno, cells[2]))
        try:
            price = parse_money(cells[3])
        except ValueError as e:
            raise ValueError("line %d: %s" % (lineno, e)) from None
        category = cells[4].strip() if len(cells) == 5 and cells[4].strip() else "general"
        inv.items.append(LineItem(cells[0].strip(), cells[1].strip(), qty, price, category))
    return inv


def _read(rows):
    header = next(csv.reader([rows[0][1]]))
    if [h.strip() for h in header] != COLUMNS[: len(header)] or len(header) < 4:
        raise ValueError("line %d: bad header" % rows[0][0])
    return [(n, next(csv.reader([text]))) for n, text in rows[1:]]


def render_invoice(inv, show_tax=True):
    lines = [
        "Invoice %s" % inv.number,
        "Customer: %s" % inv.customer,
        "Region: %s" % inv.region,
        "-" * WIDTH,
        "%-8s %-22s %4s %14s" % ("SKU", "Description", "Qty", "Total"),
    ]
    for i in inv.items:
        lines.append("%-8.8s %-22.22s %4d %14s" % (i.sku, i.description, i.qty, format_money(i.total)))
    lines.append("-" * WIDTH)

    def row(label, amount):
        lines.append("%-37s %14s" % (label, format_money(amount)))

    row("Subtotal", inv.subtotal)
    if inv.discount_code:
        row("Discount (%s)" % inv.discount_code.upper(), -inv.discount)
    if show_tax:
        row("Tax (%s)" % inv.region, inv.tax)
        row("Total", inv.total)
    else:
        row("Total", inv.subtotal - inv.discount)
    return "\n".join(lines) + "\n"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    show_tax = "--no-tax" not in argv
    args = [a for a in argv if a != "--no-tax"]
    if len(args) != 1:
        print("usage: billing FILE [--no-tax]", file=sys.stderr)
        return 2
    try:
        inv = load_invoice(args[0])
        sys.stdout.write(render_invoice(inv, show_tax))
    except (ValueError, OSError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
