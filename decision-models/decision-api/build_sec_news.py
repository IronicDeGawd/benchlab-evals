#!/usr/bin/env python3
# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Build the sec-news benchmark: 150 press-release pictures labelled from 8-K item codes.

Stages (run in order, each resumable):
  python build_sec_news.py scan    # daily indexes -> filing index pages -> items + EX-99.1 link
  python build_sec_news.py build   # download exhibits, render, filter, pick 25/class, write manifest + contact sheets
  python build_sec_news.py all
"""
import html as htmllib
import io
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(ROOT, "raw", "sec-news")
DATA = os.path.join(ROOT, "data", "sec-news")
IMGS = os.path.join(DATA, "images")
UA = "benchlab-evals research (put your contact here)"
SEED = 20261201
PER_CLASS = 25
CLASSES = ["earnings", "leadership", "deal", "financing", "shareholder_vote", "other"]
CHROME = "/usr/bin/google-chrome"

_last = [0.0]


def get(url, binary=False, tries=4):
    for k in range(tries):
        wait = 0.26 - (time.time() - _last[0])  # <= ~4 requests per second
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                b = r.read()
            return b if binary else b.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 503):
                time.sleep(5 * (k + 1))
            elif e.code == 404:
                return None
            else:
                time.sleep(1)
        except Exception:
            time.sleep(2)
    return None


def jload(p, default):
    return json.load(open(p)) if os.path.exists(p) else default


def jsave(p, obj):
    tmp = p + ".tmp"
    json.dump(obj, open(tmp, "w"), indent=1)
    os.replace(tmp, p)


# ---------------------------------------------------------------- scan
def list_8k():
    out = []
    os.makedirs(os.path.join(RAW, "idx"), exist_ok=True)
    d = date(2026, 11, 1)
    while d <= date(2026, 11, 30):
        if d.weekday() < 5:
            ds = d.strftime("%Y%m%d")
            p = os.path.join(RAW, "idx", f"form.{ds}.idx")
            if not os.path.exists(p):
                t = get(f"https://www.sec.gov/Archives/edgar/daily-index/2026/QTR4/form.{ds}.idx")
                if t is None:
                    d += timedelta(days=1)
                    continue
                open(p, "w").write(t)
            for line in open(p, errors="replace"):
                if not line.startswith("8-K "):
                    continue
                m = re.match(r"8-K\s+(.*?)\s+(\d+)\s+(\d{8})\s+edgar/data/\d+/([\d-]+)\.txt", line)
                if m:
                    out.append({"company": m.group(1).strip(), "cik": int(m.group(2)),
                                "filed": f"{ds[:4]}-{ds[4:6]}-{ds[6:]}", "acc": m.group(4)})
        d += timedelta(days=1)
    return out


def parse_index(page, cik):
    items = re.findall(r"Item (\d\.\d\d):", page)
    ex = None
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(cells) < 4:
            continue
        typ = re.sub(r"<[^>]+>", "", cells[3]).strip()
        if typ not in ("EX-99.1", "EX-99"):
            continue
        m = re.search(r'href="([^"]+)"', cells[2])
        if not m:
            continue
        href = htmllib.unescape(m.group(1))
        if href.startswith("/ix?doc="):
            href = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)["doc"][0]
        if not re.search(r"\.html?$", href, re.I):
            continue
        if ex is None or typ == "EX-99.1":
            ex = "https://www.sec.gov" + href if href.startswith("/") else href
    return sorted(set(items)), ex


def group_of(items):
    """Which candidate class group(s) the items point at; None when mixed/unusable."""
    s = set(items) - {"7.01", "9.01"}
    if not s:
        return None
    if s == {"2.02"}:
        return "earnings"
    if s == {"5.02"}:
        return "leadership"
    if s == {"5.07"}:
        return "shareholder_vote"
    if s == {"8.01"}:
        return "other"
    if s == {"2.01"}:
        return "deal"
    if s in ({"2.03"}, {"3.02"}):
        return "financing"
    if s == {"1.01"}:
        return "agreement"  # deal or financing, decided from the release
    if s == {"1.01", "2.01"}:
        return "deal"
    if s in ({"1.01", "2.03"}, {"1.01", "3.02"}):
        return "financing"
    return None


def scan():
    filings = list_8k()
    print("8-K filings in daily indexes:", len(filings), flush=True)
    random.Random(SEED).shuffle(filings)
    cp = os.path.join(RAW, "scan.json")
    cache = jload(cp, {})
    n = 0
    for f in filings:
        acc = f["acc"]
        if acc in cache:
            continue
        nd = acc.replace("-", "")
        url = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{nd}/{acc}-index.htm"
        page = get(url)
        if page is None:
            cache[acc] = dict(f, error=True)
        else:
            items, ex = parse_index(page, f["cik"])
            cache[acc] = dict(f, items=items, ex=ex, index_url=url)
        n += 1
        if n % 100 == 0:
            jsave(cp, cache)
            print("scanned", len(cache), "of", len(filings), counts(cache), flush=True)
            if enough(cache):
                print("enough candidates, stopping scan early", flush=True)
                break
    jsave(cp, cache)
    print("scan done", len(cache), counts(cache), flush=True)


def counts(cache):
    c = {}
    seen = {}
    for r in cache.values():
        if not r.get("ex"):
            continue
        g = group_of(r.get("items", []))
        if g and r["cik"] not in seen.setdefault(g, set()):
            seen[g].add(r["cik"])
    return {g: len(v) for g, v in seen.items()}


def enough(cache):
    c = counts(cache)
    need = {"earnings": 90, "leadership": 90, "other": 110, "shareholder_vote": 90, "deal": 70, "financing": 70}
    return all(c.get(g, 0) >= v for g, v in need.items()) and c.get("agreement", 0) >= 120


# ---------------------------------------------------------------- build
STOP = {"the", "and", "of", "to", "in", "for", "is", "with", "that", "on", "as", "by", "will", "its", "has"}


def text_of(h):
    h = re.sub(r"(?is)<(script|style|head)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?s)<[^>]+>", " ", h)
    return re.sub(r"\s+", " ", htmllib.unescape(h)).strip()


def english(t):
    w = re.findall(r"[A-Za-z]+", t[:3000].lower())
    if len(w) < 60:
        return False
    return sum(x in STOP for x in w) / len(w) > 0.12 and sum(c.isascii() for c in t[:3000]) / max(1, len(t[:3000])) > 0.97


DEAL_RE = re.compile(r"acqui|merger|merge with|to be acquired|divest|sale of|sells? |sold |purchase agreement|asset purchase|"
                     r"partnership|partner with|collaborat|joint venture|license agreement|licensing agreement|strategic alliance|"
                     r"combination|business combination", re.I)
FIN_RE = re.compile(r"credit facility|credit agreement|revolving|term loan|loan agreement|loan facility|\bnotes\b|debenture|"
                    r"senior (secured|unsecured)|convertible|private placement|public offering|registered direct|"
                    r"securities purchase|underwritten|offering of|prices? .{0,40}offering|financing|\bwarrants?\b|equity line|"
                    r"at-the-market|credit line|\bloan\b|term sheet", re.I)
EARN_RE = re.compile(r"(reports?|announces?|announced) .{0,60}(results|earnings)|(first|second|third|fourth) quarter .{0,40}(results|earnings)|"
                     r"fiscal (year|quarter) .{0,30}results|financial results|earnings (call|release|conference)", re.I)
LEAD_RE = re.compile(r"appoint|names? .{0,40}(chief|president|director|chairman|ceo|cfo)|resign|retire|steps down|"
                     r"board of directors .{0,30}(elect|add)|joins (the )?board|successor|transition", re.I)
VOTE_RE = re.compile(r"annual (general )?meeting|special meeting|stockholders? (approve|vote)|shareholders? (approve|vote)|voting results", re.I)
# Manual review of the first accepted set (2026-12-01): releases whose visible content does not fit the item-code
# label cleanly (not a press release, a mix of topics, or about a different thing than the item code suggests),
# plus one duplicate of the same release filed by the second merger party.
MANUAL_DROP = {
    "0001493152-26-050833", "0001493152-26-052714", "0001104659-26-120905", "0001437749-26-037575",
    "0001505155-26-000083", "0001213900-26-121502", "0001213900-26-121870", "0001213900-26-118127",
    "0001753926-26-002169", "0001104659-26-120941", "0000006201-26-000081", "0001193125-26-468019",
    "0001104659-26-132807", "0001437749-26-035669", "0001213900-26-123746", "0001948056-26-000088",
    "0001140361-26-043039",
}
ITEM_LEAK = re.compile(r"\bItem\s+[1-9]\.\d{2}\b|Form\s+8-K\s+Item", re.I)


def classify(group, text):
    """Return (label, reason_if_dropped)."""
    head = text[:1500]
    top = text[:600]
    if group in ("earnings", "leadership", "shareholder_vote"):
        return group, None
    if group == "other":
        if any(r.search(top) for r in (EARN_RE, LEAD_RE, VOTE_RE)) or DEAL_RE.search(top) or FIN_RE.search(top):
            return None, "other_looks_like_class"
        return "other", None
    d_top, f_top = bool(DEAL_RE.search(top)), bool(FIN_RE.search(top))
    d_head, f_head = bool(DEAL_RE.search(head)), bool(FIN_RE.search(head))
    if group == "deal":
        if d_head and not f_top:
            return "deal", None
        return None, "deal_topic_unclear"
    if group == "financing":
        if f_head and not d_top:
            return "financing", None
        return None, "financing_topic_unclear"
    # 1.01 alone
    if d_top and not f_top:
        return "deal", None
    if f_top and not d_top:
        return "financing", None
    return None, "1.01_deal_vs_financing_unclear"


def download(rec):
    d = os.path.join(RAW, "html", rec["acc"])
    os.makedirs(d, exist_ok=True)
    name = os.path.basename(urllib.parse.urlparse(rec["ex"]).path)
    p = os.path.join(d, name)
    if not os.path.exists(p):
        b = get(rec["ex"], binary=True)
        if b is None:
            return None, None
        open(p, "wb").write(b)
    raw = open(p, "rb").read().decode("utf-8", "replace")
    # fetch relative images (logos) so the local copy renders like the original
    for src in re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', raw, re.I)[:4]:
        if re.match(r"(https?:|data:|/|\.\.)", src) or "/" in src:
            continue
        ip = os.path.join(d, src)
        if not os.path.exists(ip):
            b = get(urllib.parse.urljoin(rec["ex"], src), binary=True)
            if b:
                open(ip, "wb").write(b)
    return p, raw


def render(path, out_png):
    cmd = [CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
           f"--screenshot={out_png}", "--window-size=1100,1450", "--force-device-scale-factor=1",
           "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost",
           "--user-data-dir=/tmp/secnews-chrome-profile", "--virtual-time-budget=4000",
           "file://" + path]
    try:
        subprocess.run(cmd, capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        return False
    return os.path.exists(out_png) and os.path.getsize(out_png) > 0


def to_jpeg(png, jpg):
    im = Image.open(png).convert("RGB")
    g = im.convert("L")
    px = g.getdata()
    dark = sum(1 for v in px if v < 140) / len(px)
    rows = sum(1 for y in range(0, g.height, 4) if min(g.crop((0, y, g.width, y + 1)).getdata()) < 120)
    q = 88
    while True:
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=q, optimize=True)
        if buf.tell() < 290_000 or q <= 40:
            break
        q -= 8
    if buf.tell() >= 300_000:
        im = im.resize((int(im.width * 0.85), int(im.height * 0.85)), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=70, optimize=True)
    open(jpg, "wb").write(buf.getvalue())
    return dark, rows


def contact(label, ids):
    thumbs = []
    for i in ids:
        im = Image.open(os.path.join(IMGS, i + ".jpg")).convert("RGB")
        im.thumbnail((300, 396))
        c = Image.new("RGB", (310, 420), "white")
        c.paste(im, (5, 2))
        ImageDraw.Draw(c).text((5, 402), i[:48], fill="black")
        thumbs.append(c)
    cols = 5
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 310, rows * 420), "#dddddd")
    for k, t in enumerate(thumbs):
        sheet.paste(t, ((k % cols) * 310, (k // cols) * 420))
    sheet.save(os.path.join(RAW, f"contact-{label}.jpg"), quality=80)


QUESTION = {"event": {
    "type": "choice",
    "instructions": "What does this press release announce? Route it to the right desk.",
    "criteria": {
        "earnings": "Quarterly or annual financial results",
        "leadership": "A director or executive joining, leaving or changing role",
        "deal": "An acquisition, merger, sale of a business or a major partnership agreement",
        # 2026-12-01: dividends and buybacks named explicitly (they sit in "other" by the 8-K codes, 8.01 only)
        "financing": "Raising money: a loan, notes, credit facility or share sale (not dividends or buybacks)",
        "shareholder_vote": "Results of a shareholder meeting vote",
        "other": "Something else: dividends, share buybacks, product, clinical, legal or operational news"}}}


def build():
    os.makedirs(IMGS, exist_ok=True)
    os.makedirs("/tmp/secnews-chrome-profile", exist_ok=True)
    cache = jload(os.path.join(RAW, "scan.json"), {})
    scanned = len(cache)
    cands = {c: [] for c in CLASSES}
    for r in cache.values():
        if not r.get("ex"):
            continue
        g = group_of(r.get("items", []))
        if g is None:
            continue
        key = {"agreement": "deal"}.get(g, g)
        cands[key].append(r)
        if g == "agreement":
            cands["financing"].append(r)
    state_p = os.path.join(RAW, "build_state.json")
    st = jload(state_p, {"tried": {}, "accepted": {}})
    drops = {}
    used_ciks = {}
    for a in MANUAL_DROP:
        for c in CLASSES:
            if a in st["accepted"].get(c, []):
                st["accepted"][c].remove(a)
            st["tried"][a + "|" + c] = "manual_review_not_a_clean_example"
        jp = os.path.join(IMGS, "sec-" + a + ".jpg")
        if os.path.exists(jp):
            os.remove(jp)
    for c in CLASSES:
        for a in st["accepted"].get(c, []):
            used_ciks[cache[a]["cik"]] = a
    rng = random.Random(SEED + 1)
    for c in CLASSES:
        pool = cands[c][:]
        rng.shuffle(pool)
        acc_list = st["accepted"].setdefault(c, [])
        for r in pool:
            if len(acc_list) >= PER_CLASS:
                break
            a = r["acc"]
            if r["cik"] in used_ciks or (a + "|" + c) in st["tried"]:
                continue
            reason = try_one(r, c, cache)
            st["tried"][a + "|" + c] = reason or "ok"
            if reason == "class_mismatch":
                st["tried"][a + "|" + c] = "1.01_other_side"
                continue
            if reason:
                drops[reason] = drops.get(reason, 0) + 1
                continue
            acc_list.append(a)
            used_ciks[r["cik"]] = a
            if len(acc_list) % 5 == 0:
                print(c, len(acc_list), flush=True)
                jsave(state_p, st)
        jsave(state_p, st)
        print(c, "accepted", len(acc_list), flush=True)
    # a 1.01 filing accepted as deal must not also be in financing (same cik guard handles it); write outputs
    manifest, labels = [], {}
    for c in CLASSES:
        labels[c] = []
        for a in st["accepted"][c]:
            r = cache[a]
            iid = "sec-" + a
            labels[c].append(iid)
            manifest.append({
                "id": iid,
                "state": ["The first page of a company press release.", {"image": iid + ".jpg"}],
                "questions": QUESTION,
                "gold": {"event": c},
                "meta": {"cik": r["cik"], "company": r["company"], "filed": r["filed"],
                         "items": r["items"], "exhibit_url": r["ex"]},
                "source": f"SEC EDGAR 8-K {a}, exhibit 99.1 (US public record), {r['index_url']}",
            })
    keep = {m["id"] + ".jpg" for m in manifest}
    for f in os.listdir(IMGS):
        if f not in keep:
            os.remove(os.path.join(IMGS, f))  # renders of candidates that were not accepted
    random.Random(SEED + 2).shuffle(manifest)
    json.dump(manifest, open(os.path.join(DATA, "manifest.json"), "w"), indent=1)
    for c in CLASSES:
        if labels[c]:
            contact(c, labels[c])
    allt = {}
    for v in st["tried"].values():
        if v not in ("ok", "1.01_other_side"):
            allt[v] = allt.get(v, 0) + 1
    print("filings scanned (index pages):", scanned)
    print("items per class:", {c: len(labels[c]) for c in CLASSES}, "total", len(manifest))
    print("drops by reason (all runs):", allt)


def try_one(r, cls, cache):
    a = r["acc"]
    p, raw = download(r)
    if p is None:
        return "download_failed"
    text = text_of(raw)
    if len(text) < 500:
        return "too_little_text"
    if not english(text):
        return "not_english"
    if ITEM_LEAK.search(text):
        return "prints_item_code"
    label, why = classify(group_of(r["items"]), text)
    if why:
        return why
    if label != cls:
        return "class_mismatch"
    png = os.path.join("/tmp/secnews-chrome-profile", a + ".png")
    if os.path.exists(png):
        os.remove(png)
    if not render(p, png):
        return "render_failed"
    jpg = os.path.join(IMGS, "sec-" + a + ".jpg")
    dark, rows = to_jpeg(png, jpg)
    os.remove(png)
    if dark < 0.008 or rows < 25:
        os.remove(jpg)
        return "blank_or_logo_only_first_page"
    return None


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("scan", "all"):
        scan()
    if what in ("build", "all"):
        build()
