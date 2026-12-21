"""Recursive-descent parser.

    query := and_expr ("or" and_expr)*
    and_expr := compare ("and" compare)*
    compare := WORD OP (WORD | STRING)

"and" and "or" are keywords in any letter case. "and" binds tighter than "or".
"""
from .ast import Compare, And, Or
from .errors import QueryError
from .tokenizer import tokenize


class _Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def next(self):
        tok = self.peek()
        if tok is None:
            raise QueryError("unexpected end of query")
        self.pos += 1
        return tok

    def at_keyword(self, word):
        tok = self.peek()
        return tok is not None and tok.kind == "WORD" and tok.text.lower() == word

    def parse_query(self):
        parts = [self.parse_and()]
        while self.at_keyword("or"):
            self.next()
            parts.append(self.parse_and())
        node = parts[0] if len(parts) == 1 else Or(tuple(parts))
        if self.peek() is not None:
            raise QueryError("unexpected %r" % self.peek().text)
        return node

    def parse_and(self):
        parts = [self.parse_compare()]
        while self.at_keyword("and"):
            self.next()
            parts.append(self.parse_compare())
        return parts[0] if len(parts) == 1 else And(tuple(parts))

    def parse_compare(self):
        field = self.next()
        if field.kind != "WORD":
            raise QueryError("expected a field name, got %r" % field.text)
        op = self.next()
        if op.kind != "OP":
            raise QueryError("expected an operator after %r" % field.text)
        value = self.next()
        if value.kind not in ("WORD", "STRING"):
            raise QueryError("expected a value after %r" % op.text)
        return Compare(field.text, op.text, value.text)


def parse(text):
    return _Parser(tokenize(text)).parse_query()
