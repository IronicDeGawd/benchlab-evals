# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Turn a Wikisource page's wikitext into the plain text a reader sees on the scan (ground truth for OCR).
usage: wiki2md.py in.wiki.txt out.md"""
import re
import sys

DROP = {"gap", "rule", "border/s", "border/e", "nop", "dhr", "-", "hr", "clear", "strike", "s"}


def template(m):
    parts = m.group(1).split("|")
    name = parts[0].strip().lower()
    args = [p for p in parts[1:] if not re.match(r"^\s*[\w-]+\s*=", p)]
    if name in DROP or not args:
        return ""
    if name == "tooltip":
        return args[0]
    if name == "uc":
        return args[0].upper()
    if name in ("c", "center", "block center", "block right"):
        return "\n" + args[-1] + "\n"
    return args[-1] if name not in ("di", "dropinitial", "sc", "smallcaps", "u", "cursive") else args[0]


def convert(text):
    prev = None
    while prev != text:  # innermost templates first, until none are left
        prev = text
        text = re.sub(r"\{\{([^{}]*)\}\}", template, text)
    text = re.sub(r"</?br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<ref>.*?</ref>", "", text, flags=re.S)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"'''?", "", text)
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", text)
    text = text.replace("&nbsp;", " ")
    text = re.sub(r"\b(?:\w ){3,}\w\b", lambda m: m.group(0).replace(" ", ""), text)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(l.strip() for l in text.splitlines())).strip() + "\n"


if __name__ == "__main__":
    open(sys.argv[2], "w").write(convert(open(sys.argv[1]).read()))
