# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Deterministic CPU scorer. Run with run/.venv-score/bin/python run/score.py
Writes results/scores.json. Metrics:
  parse   : 1 - NED on whitespace-normalised text (markdown syntax / html tags stripped lightly on both sides)
  table   : TEDS (Zhong et al. 2020; th folded into td, thead/tbody flattened, cell content via normalised Levenshtein)
            plus TEDS-S (structure only)
  formula : fraction of GT formulas whose normalised LaTeX appears among predicted formulas (strip spaces,
            \\tag{..}, \\displaystyle), plus overall text NED score; lenient variant also drops \\left \\right \\, \\;
  kie     : field-level exact match after trim/casefold, numbers compared as numbers, dates as ISO dates,
            booleans coerced. Per-field detail kept.
"""
import json, os, re, subprocess, sys
from datetime import datetime
from pathlib import Path
from bs4 import BeautifulSoup
from rapidfuzz.distance import Levenshtein
from apted import APTED, Config
from apted.helpers import Tree

ROOT = Path(__file__).resolve().parent.parent
_SET = ROOT / "hard" if os.environ.get("OCR_SET") == "hard" else ROOT
DOCS, RES = _SET / "docs", _SET / "results"
MANIFEST = json.loads((DOCS / "manifest.json").read_text())
MODELS = ["xiaomi", "paddle", "lfm3"]


# ---------- text ----------
def norm_text(s):
    s = re.sub(r"<[^>]+>", " ", s)                       # html tags
    s = s.replace("$", " ")                              # math delimiters
    s = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", s)          # heading marks
    s = re.sub(r"(?m)^\s*[-*+]\s+", "", s)               # bullets
    s = re.sub(r"[*`]|\|", " ", s)                       # bold/code/table pipes
    s = re.sub(r"\s*(?:—|–|-{2,3})\s*", "—", s)          # a typed --- and a printed em dash are the same dash
    s = re.sub(r"[’‘]", "'", s)                          # curly vs straight apostrophes
    s = re.sub(r"[“”]", '"', s)
    return re.sub(r"\s+", " ", s).strip()


def ned_score(pred, gt):
    a, b = norm_text(pred), norm_text(gt)
    if not a and not b:
        return 1.0
    return 1 - Levenshtein.normalized_distance(a, b)


# ---------- table ----------
def table_rows(html):
    soup = BeautifulSoup(html, "lxml")
    t = soup.find("table")
    if t is None:
        return None
    rows = []
    for tr in t.find_all("tr"):
        cells = []
        for c in tr.find_all(["td", "th"], recursive=False):
            cells.append((int(c.get("colspan", 1) or 1), int(c.get("rowspan", 1) or 1),
                          re.sub(r"\s+", " ", c.get_text(" ", strip=True))))
        rows.append(cells)
    return rows


def to_tree(rows, content=True):
    # bracket notation understood by apted.helpers.Tree
    def esc(x):
        return x.replace("{", "(").replace("}", ")").replace("\\", "/")
    s = "{table"
    for r in rows:
        s += "{tr"
        for cs, rs, txt in r:
            s += "{td|%d|%d|%s}" % (cs, rs, esc(txt) if content else "")
        s += "}"
    return Tree.from_text(s + "}")


class TedsConfig(Config):
    def rename(self, n1, n2):
        a, b = n1.name, n2.name
        if a.startswith("td|") and b.startswith("td|"):
            _, c1, r1, t1 = a.split("|", 3)
            _, c2, r2, t2 = b.split("|", 3)
            if (c1, r1) != (c2, r2):
                return 1.0
            if not t1 and not t2:
                return 0.0
            return Levenshtein.normalized_distance(t1, t2)
        return 0.0 if a == b else 1.0


def n_nodes(t):
    return 1 + sum(n_nodes(c) for c in t.children)


def teds(pred_html, gt_html, content=True):
    gp, pp = table_rows(gt_html), table_rows(pred_html)
    if pp is None or not pp:
        return 0.0
    tg, tp = to_tree(gp, content), to_tree(pp, content)
    d = APTED(tp, tg, TedsConfig()).compute_edit_distance()
    return max(0.0, 1 - d / max(n_nodes(tg), n_nodes(tp)))


# ---------- formula ----------
def strip_tag(s):
    return re.sub(r"\\tag\*?\{[^}]*\}", "", s)


def fnorm(s, lenient=False):
    s = strip_tag(s).replace("\\displaystyle", "")
    if lenient:
        s = re.sub(r"\\(left|right|big|Big|bigg|Bigg)(?![a-zA-Z])", "", s)
        s = re.sub(r"\\[,;:!]|\\ ", "", s)
        s = s.replace("\\dfrac", "\\frac")
    return re.sub(r"\s+", "", s)


def extract_formulas(md):
    out = []
    rest = md
    for pat in (r"\$\$(.+?)\$\$", r"\\\[(.+?)\\\]"):
        out += re.findall(pat, rest, flags=re.S)
        rest = re.sub(pat, " ", rest, flags=re.S)
    out += re.findall(r"\\\((.+?)\\\)", rest, flags=re.S)
    rest = re.sub(r"\\\((.+?)\\\)", " ", rest, flags=re.S)
    out += re.findall(r"\$([^$\n]+?)\$", rest)
    return [f.strip() for f in out if f.strip()]


def formula_score(pred, gt):
    g = extract_formulas(gt)
    p = extract_formulas(pred)
    res = {"n_gt": len(g), "n_pred": len(p)}
    for name, lenient in (("match", False), ("match_lenient", True)):
        pset = [fnorm(x, lenient) for x in p]
        hits = []
        for f in g:
            k = fnorm(f, lenient)
            if k in pset:
                pset.remove(k)
                hits.append(True)
            else:
                hits.append(False)
        res[name] = sum(hits) / len(g)
        if not lenient:
            res["missed"] = [f for f, h in zip(g, hits) if not h]
    # Rendered match: the same symbols on screen count as the same formula, however the LaTeX is spelled.
    rg, rp = katex_symbols(g), [x for x in katex_symbols(p) if x]
    hits = []
    for f, k in zip(g, rg):
        if k and k in rp:
            rp.remove(k)
            hits.append(True)
        else:
            hits.append(False)
    res["match_rendered"] = sum(hits) / len(g)
    res["missed_rendered"] = [f for f, h in zip(g, hits) if not h]
    res["ned"] = ned_score(pred, gt)
    return res


def katex_symbols(formulas):
    out = subprocess.run(["node", str(Path(__file__).parent / "katex_norm.mjs")], input=json.dumps(formulas),
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


# ---------- kie ----------
def flatten(o, pre=""):
    out = {}
    if isinstance(o, dict):
        for k, v in o.items():
            out.update(flatten(v, f"{pre}.{k}" if pre else k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            out.update(flatten(v, f"{pre}[{i}]"))
    else:
        out[pre] = o
    return out


DATE_FMTS = ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%d %B %Y", "%B %d, %Y", "%d %b %Y", "%b %d, %Y", "%Y/%m/%d", "%d.%m.%Y"]


def canon(v):
    if isinstance(v, bool):
        return v
    if v is None:
        return ""
    s = str(v).strip()
    low = s.casefold()
    if low in ("true", "yes", "checked", "x", "[x]", "☑", "☒", "✓", "✔"):
        return True
    if low in ("false", "no", "unchecked", "[ ]", "☐", ""):
        return False if low != "" else ""
    for f in DATE_FMTS:
        try:
            return datetime.strptime(s, f).strftime("%Y-%m-%d")
        except ValueError:
            pass
    n = re.sub(r"(?i)usd|us\$|[$€£,\s]", "", s)
    if re.fullmatch(r"-?\d+(\.\d+)?", n):
        return ("num", round(float(n), 2))
    return re.sub(r"\s+", " ", low)


def parse_json(raw):
    m = re.search(r"\{[\s\S]*\}", raw)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def kie_score(raw, gt):
    pj = parse_json(raw)
    g = flatten(gt)
    if pj is None:
        return {"score": 0.0, "parse_ok": False, "fields": {k: False for k in g}}
    p = flatten(pj)
    fields = {}
    for k, v in g.items():
        a = canon(v)
        b = canon(p[k]) if k in p else None
        fields[k] = bool(k in p and a == b)
    return {"score": sum(fields.values()) / len(fields), "parse_ok": True, "fields": fields,
            "extra_pred_fields": [k for k in p if k not in g]}


# ---------- driver ----------
def main():
    scores = {}
    for m in MODELS:
        d = RES / m
        if not d.exists():
            continue
        meta = json.loads((d / "meta.json").read_text())
        ms = {}
        for page in MANIFEST:
            pid, task = page["id"], page["task"]
            raw = (d / f"{pid}.raw.txt").read_text()
            fin = (d / f"{pid}.final.txt").read_text()
            if meta[pid].get("error"):
                ms[pid] = {"task": task, "score": 0.0, "failed": meta[pid]["error"]}
                continue
            if task == "kie":
                if m == "paddle":
                    ms[pid] = {"task": task, "score": None, "note": "not supported (no KIE prompt in PaddleOCR-VL)"}
                else:
                    ms[pid] = {"task": task, **kie_score(fin, json.loads((DOCS / f"{pid}.json").read_text()))}
            elif task == "parse":
                ms[pid] = {"task": task, "score": ned_score(fin, (DOCS / f"{pid}.md").read_text())}
            elif task == "table":
                gt = (DOCS / f"{pid}.html").read_text()
                ms[pid] = {"task": task, "score": teds(fin, gt), "teds_s": teds(fin, gt, content=False),
                           "pred_has_table": table_rows(fin) is not None,
                           "otsl_leftover": bool(re.search(r"<(fcel|ecel|nl|lcel|ucel|xcel)>", fin))}
            elif task == "formula":
                r = formula_score(fin, (DOCS / f"{pid}.md").read_text())
                ms[pid] = {"task": task, "score": r["match_rendered"], **r}
        scores[m] = {"pages": ms}
    (RES / "scores.json").write_text(json.dumps(scores, indent=2, ensure_ascii=False))
    for m, v in scores.items():
        print(m, {k: (None if x["score"] is None else round(x["score"], 3)) for k, x in v["pages"].items()})


if __name__ == "__main__":
    main()
