"""Turns query text into a list of Token(kind, text).

Kinds: WORD (bare word or number), STRING (double-quoted, \\" and \\\\ escapes), OP (comparison operator).
"""
from collections import namedtuple

from .errors import QueryError

Token = namedtuple("Token", "kind text")

OPS = ("<=", ">=", "!=", "=", "<", ">")
WORD_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-")


def tokenize(text):
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
        elif ch == '"':
            i += 1
            buf = []
            while True:
                if i >= n:
                    raise QueryError("unterminated string")
                c = text[i]
                if c == "\\" and i + 1 < n and text[i + 1] in '"\\':
                    buf.append(text[i + 1])
                    i += 2
                elif c == '"':
                    i += 1
                    break
                else:
                    buf.append(c)
                    i += 1
            tokens.append(Token("STRING", "".join(buf)))
        elif any(text.startswith(op, i) for op in OPS):
            op = next(op for op in OPS if text.startswith(op, i))
            tokens.append(Token("OP", op))
            i += len(op)
        elif ch in WORD_CHARS:
            j = i
            while j < n and text[j] in WORD_CHARS:
                j += 1
            tokens.append(Token("WORD", text[i:j]))
            i = j
        else:
            raise QueryError("unexpected character %r" % ch)
    return tokens
