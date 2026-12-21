"""Command line: python -m querytool FILE.csv QUERY [--columns a,b] [--explain]

Exit codes: 0 ok, 2 on a bad query, unreadable file or unknown column (message on stderr,
starting with "error: ").
"""
import argparse
import csv
import sys

from .errors import QueryError
from .evaluator import evaluate
from .formatter import render_table, to_text
from .parser import parse


def main(argv=None):
    ap = argparse.ArgumentParser(prog="querytool")
    ap.add_argument("file")
    ap.add_argument("query")
    ap.add_argument("--columns", help="comma separated columns to show (default: all)")
    ap.add_argument("--explain", action="store_true", help="print the canonical query first")
    args = ap.parse_args(argv)
    try:
        node = parse(args.query)
        with open(args.file, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            header = list(reader.fieldnames or [])
            rows = [r for r in reader if evaluate(node, r)]
    except QueryError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    except OSError as e:
        print("error: cannot read %s" % args.file, file=sys.stderr)
        return 2
    columns = args.columns.split(",") if args.columns else header
    missing = [c for c in columns if c not in header]
    if missing:
        print("error: unknown column %s" % missing[0], file=sys.stderr)
        return 2
    if args.explain:
        sys.stdout.write("query: %s\n" % to_text(node))
    sys.stdout.write(render_table(rows, columns))
    return 0
