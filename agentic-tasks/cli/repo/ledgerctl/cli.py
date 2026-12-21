"""Command line entry point. Returns the exit code."""
import argparse
import sys

from . import commands
from .parser import parse_text


def build_parser():
    ap = argparse.ArgumentParser(prog="ledgerctl")
    ap.add_argument("file")
    sub = ap.add_subparsers(dest="command", required=True)
    b = sub.add_parser("balance")
    b.add_argument("prefix", nargs="?")
    # TODO: --all, --from, --to; and the register and check subcommands
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    # TODO: unreadable file -> "error: cannot read FILE", exit 2
    with open(args.file, encoding="utf-8") as f:
        txns, errors = parse_text(f.read())
    # TODO: report errors as FILE:LINE: MESSAGE on stderr and exit 1
    if args.command == "balance":
        for line in commands.balance(txns, args.prefix):
            print(line)
    # TODO: register, check
    return 0
