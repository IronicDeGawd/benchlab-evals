#!/usr/bin/env python3
# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Build the rag-cache decision set: 150 (new question, cached question) pairs from Stack Overflow.

75 positives: new question created AND closed as duplicate in Nov 2026; cached = its original.
75 negatives: new question created in Nov 2026, not closed, score >= 0; cached = a /related question
              that I checked by hand is NOT a duplicate (manual_drops.json lists the pairs that were).
Raw API responses are cached in raw/rag-cache/, so a rerun needs no network.
Output: data/rag-cache/manifest.json
"""
import datetime as dt
import gzip
import hashlib
import html
import json
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "rag-cache"
OUT = HERE / "data" / "rag-cache"
DROPS_FILE = HERE / "manual_drops.json"   # {"so-<newid>": "reason"}; hand-reviewed pairs to remove
API = "https://api.stackexchange.com/2.3"
UA = "bench-lab-research/1.0"
SITE = "stackoverflow"
FROM = int(dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc).timestamp())
TO = int(dt.datetime(2026, 11, 30, 23, 59, 59, tzinfo=dt.timezone.utc).timestamp())
def _month(y, m):
    nxt = dt.datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=dt.timezone.utc)
    return (int(dt.datetime(y, m, 1, tzinfo=dt.timezone.utc).timestamp()), int(nxt.timestamp()) - 1)


# Nov 2026 holds only ~55 closed-as-duplicate questions in total, fewer than the 75 positives
# needed, so positives fall back to older months (newest first, only as many as needed).
# Negatives always come from Nov. meta.new_created shows each item's month.
POS_WINDOWS = [(FROM, TO), _month(2026, 10), _month(2026, 9), _month(2026, 8), _month(2026, 7)]
N_POS = N_NEG = 75
BODY_MAX = 1500
FILTER_INCLUDE = ("question.body_markdown;question.closed_reason;question.closed_details;"
                  "question.closed_date")

# ---------------------------------------------------------------- tag -> team table
# Strong tags name a team. Weak tags are generic languages that only count when no strong tag
# is present (javascript + reactjs -> web_frontend; java + android -> mobile). "python" has no
# team on its own: a question tagged only python (or python + unrelated libs) is dropped.
TEAM_TAGS = {
    "web_frontend": ["reactjs", "angular", "vue.js", "next.js", "svelte", "jquery", "tailwind-css",
                     "react-hooks", "redux", "vuejs3", "angularjs", "sass", "bootstrap-4", "webpack",
                     "vite", "html5", "css-grid", "flexbox", "dom", "nuxt.js", "angular-material",
                     "react-router", "material-ui"],
    "backend_api": ["node.js", "express", "spring-boot", "spring", "laravel", "asp.net-core", ".net",
                    "asp.net", "go", "django", "flask", "fastapi", "ruby-on-rails", "rust", "ruby",
                    "php", "c#", "nestjs", "rest", "django-rest-framework", "entity-framework",
                    "entity-framework-core", "hibernate", "jpa", "symfony", "wordpress", "api",
                    "asp.net-mvc", "asp.net-web-api", "maven", "graphql"],
    "data_ml": ["pandas", "numpy", "machine-learning", "pytorch", "tensorflow", "scikit-learn",
                "matplotlib", "r", "keras", "dataframe", "seaborn", "scipy", "deep-learning",
                "ggplot2", "dplyr", "tidyverse", "huggingface-transformers", "nlp", "plotly",
                "neural-network", "data-science", "tensorflow2.0", "jupyter-notebook", "xgboost",
                "opencv", "pyspark", "statistics", "time-series", "polars"],
    "database": ["mysql", "postgresql", "sql-server", "mongodb", "sqlite", "oracle", "redis",
                 "oracle-database", "mariadb", "t-sql", "plsql", "mongoose", "sqlalchemy",
                 "google-bigquery", "snowflake-cloud-data-platform", "sql-server-2016", "firebase",
                 "cassandra", "elasticsearch", "database", "stored-procedures", "query-optimization",
                 "postgis", "pymongo", "nosql", "sql-update", "sql-insert", "mysqli", "pdo",
                 "firebase-realtime-database", "google-cloud-firestore", "sql-order-by"],
    "devops_cloud": ["docker", "kubernetes", "git", "github-actions", "amazon-web-services",
                     "azure", "google-cloud-platform", "nginx", "terraform", "docker-compose",
                     "jenkins", "ansible", "github", "gitlab-ci", "azure-devops", "aws-lambda",
                     "amazon-s3", "amazon-ec2", "ubuntu", "apache", "ssh", "helm", "dockerfile",
                     "continuous-integration", "ci-cd", "git-bash", "gitlab", "kubectl", "azure-functions",
                     "aws-cloudformation", "systemd", "powershell", "docker-swarm", "git-merge",
                     "git-rebase", "git-branch", "git-commit", "cron", "shell", "zsh", "yaml",
                     "google-kubernetes-engine", "amazon-eks", "azure-pipelines", "cloudflare"],
    "mobile": ["android", "ios", "swift", "flutter", "react-native", "swiftui", "kotlin", "dart",
               "android-studio", "jetpack-compose", "android-jetpack-compose", "xcode", "expo",
               "objective-c", "uikit", "android-layout", "android-recyclerview", "firebase-cloud-messaging",
               "android-fragments", "kotlin-coroutines", "ios-simulator", "cocoapods", "gradle",
               "android-room", "android-emulator", "flutter-dependencies", "iphone", "ipad",
               "xamarin", ".net-maui", "swift5", "swiftui-navigationstack", "core-data", "xcode15",
               "flutter-web", "riverpod", "getx", "bloc", "android-activity", "androidx"],
}
WEAK_TEAM_TAGS = {   # generic language/tool tags that only decide when no strong tag is present
    "javascript": "web_frontend", "typescript": "web_frontend", "html": "web_frontend",
    "css": "web_frontend", "java": "backend_api", "sql": "database", "bash": "devops_cloud",
    "linux": "devops_cloud", "windows": None, "python": None, "python-3.x": None,
}
# Languages with no team of their own: next to a weak tag (c++ + linux, python + javascript) they
# make the route unclear, so such questions are dropped.
FOREIGN_TAGS = {"python", "python-3.x", "c", "c++", "c++11", "c++14", "c++17", "c++20", "c++23",
                "assembly", "nasm", "gcc", "cmake", "windows", "excel", "vba", "linux-kernel"}
TAG_TO_TEAM = {t: team for team, tags in TEAM_TAGS.items() for t in tags}
assert len(TAG_TO_TEAM) == sum(len(v) for v in TEAM_TAGS.values()), "a tag appears in two teams"

TEAM_DESC = {
    "web_frontend": "Web frontend: browser JavaScript/TypeScript, HTML, CSS, and UI frameworks (React, Angular, Vue, Next.js, Svelte).",
    "backend_api": "Backend and APIs: server-side code and frameworks (Node, Java/Spring, PHP/Laravel, .NET, Go, Django/Flask/FastAPI, Rails, Rust).",
    "data_ml": "Data and ML: data analysis and machine learning (pandas, NumPy, scikit-learn, PyTorch, TensorFlow, matplotlib, R).",
    "database": "Databases: SQL and NoSQL engines, queries and schemas (MySQL, PostgreSQL, SQL Server, MongoDB, SQLite, Oracle, Redis).",
    "devops_cloud": "DevOps and cloud: containers, CI/CD, git, Linux and shell, infrastructure and cloud platforms (Docker, Kubernetes, AWS, Azure, GCP, Terraform).",
    "mobile": "Mobile: Android, iOS and cross-platform apps (Kotlin, Swift, SwiftUI, Flutter, React Native).",
}
TEAMS = list(TEAM_DESC)

# tags used to *search* (one /search/advanced query per tag, since tags can only be ANDed)
SEARCH_TAGS = {
    "web_frontend": ["reactjs", "javascript", "html", "css", "typescript", "angular", "vue.js", "next.js"],
    "backend_api": ["node.js", "java", "spring-boot", "php", "laravel", "c#", "asp.net-core", "django", "flask", "go", "ruby-on-rails"],
    "data_ml": ["pandas", "numpy", "matplotlib", "tensorflow", "pytorch", "scikit-learn", "machine-learning"],
    "database": ["sql", "mysql", "postgresql", "sql-server", "mongodb", "sqlite", "oracle-database"],
    "devops_cloud": ["docker", "git", "kubernetes", "amazon-web-services", "linux", "bash", "azure", "github-actions", "terraform", "nginx"],
    "mobile": ["android", "ios", "swift", "kotlin", "flutter", "react-native", "swiftui"],
}


def route_for(tags):
    strong = {TAG_TO_TEAM[t] for t in tags if t in TAG_TO_TEAM}
    if len(strong) == 1:
        return next(iter(strong)), None
    if len(strong) > 1:
        return None, "tags_two_teams"
    weak = {WEAK_TEAM_TAGS[t] for t in tags if WEAK_TEAM_TAGS.get(t)}
    if weak and FOREIGN_TAGS & set(tags):
        return None, "tags_weak_plus_foreign_language"   # e.g. c++ + linux: no clear team
    if len(weak) == 1:
        return next(iter(weak)), None
    return None, "tags_no_team" if not weak else "tags_two_teams"


# ---------------------------------------------------------------- cached API client
calls = 0          # network calls made this run (cache hits are free)
_next_ok = 0.0


def _cache_file(path, params):
    if not path.startswith("/filters"):
        params["site"] = SITE
    key = hashlib.sha1((path + json.dumps(params, sort_keys=True)).encode()).hexdigest()[:20]
    return RAW / f"{path.strip('/').replace('/', '_')[:40]}-{key}.json"


def is_cached(path, **params):
    return _cache_file(path, dict(params)).exists()


def api(path, **params):
    global calls, _next_ok
    fp = _cache_file(path, params)
    if fp.exists():
        return json.loads(fp.read_text())
    wait = _next_ok - time.time()
    if wait > 0:
        time.sleep(wait)
    url = f"{API}{path}?{urllib.parse.urlencode(params, safe=';:')}"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
    data = json.loads(raw)
    calls += 1
    _next_ok = time.time() + max(float(data.get("backoff", 0)), 0.5)
    fp.write_text(json.dumps(data))
    print(f"  call {calls}: {path} quota_remaining={data.get('quota_remaining')}", file=sys.stderr)
    return data


def get_filter():
    d = api("/filters/create", include=FILTER_INCLUDE, base="default", unsafe="false")
    return d["items"][0]["filter"]


# ---------------------------------------------------------------- text helpers
IMG = re.compile(r"!\[[^\]]*\]\([^)]*\)|\[[^\]]*\]:\s*https?://\S+|<img[^>]*>|\bhttps?://\S+\.(?:png|jpe?g|gif)\S*", re.I)


def clean(s):
    return html.unescape(s or "").replace("\r\n", "\n").strip()


def text_len(body):
    return len(re.sub(r"\s+", " ", IMG.sub("", body)).strip())


def trunc(body):
    return body if len(body) <= BODY_MAX else body[:BODY_MAX].rstrip() + "…"


def usable(q):
    """Question has a body with real text (not mostly an image link)."""
    return bool(q) and text_len(clean(q.get("body_markdown"))) >= 120


STOP = set("""a about after all also am an and any are as at be been but by can could did do does doing
don for from get got had has have how i if in into is it its just like make me my no not of on one or
other our out so some than that the their them then there these they this to up us use using want was
we were what when where which while who why will with would you your""".split())


def words(q):
    text = re.sub(r"[^a-z0-9_#+.]+", " ", (clean(q["title"]) + " " + clean(q["body_markdown"])[:1500]).lower())
    return {w.strip(".") for w in text.split()} - STOP - {""}


def similarity(a, b):
    """Tag overlap counts 3x, title+body word overlap 1x (both Jaccard)."""
    def jac(x, y):
        return len(x & y) / len(x | y) if x | y else 0.0
    return 3 * jac(set(a["tags"]), set(b["tags"])) + jac(words(a), words(b))


def day(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d") if ts else None


def post(q):
    return clean(q["title"]) + "\n\n" + trunc(clean(q["body_markdown"]))


# ---------------------------------------------------------------- build
def main():
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    flt = get_filter()
    drops_manual = json.loads(DROPS_FILE.read_text()) if DROPS_FILE.exists() else {}
    rng = random.Random(7)
    dropped = Counter()

    def search_all(closed, max_pages, w_from=FROM, w_to=TO):
        """Every closed (or open, score >= 0) question created in the window, page by page, no tag filter."""
        out = []
        for page in range(1, max_pages + 1):
            p = dict(closed="True" if closed else "False", fromdate=w_from, todate=w_to,
                     pagesize=100, page=page, filter=flt, order="desc")
            if closed:
                p["sort"] = "creation"
            else:
                p.update(sort="votes", min=0)
            d = api("/search/advanced", **p)
            out += d["items"]
            if not d.get("has_more"):
                break
        return out

    # ---- positives: closed-as-duplicate, created in Nov
    pos_pool = defaultdict(dict)   # team -> {qid: q}
    seen_pos = set()
    for wi, (w_from, w_to) in enumerate(POS_WINDOWS):
        for q in search_all(True, 12, w_from, w_to):
            if q["question_id"] in seen_pos:
                continue
            seen_pos.add(q["question_id"])
            if q.get("closed_reason") != "Duplicate":
                dropped["pos_not_duplicate_closure"] += 1
                continue
            if not (w_from <= q["creation_date"] <= w_to):
                dropped["pos_created_outside_window"] += 1
                continue
            q["_win"] = wi
            orig = (q.get("closed_details") or {}).get("original_questions") or []
            if not orig:
                dropped["pos_no_original"] += 1
                continue
            r, why = route_for(q["tags"])
            if not r:
                dropped["pos_" + why] += 1
                continue
            if not usable(q):
                dropped["pos_body_mostly_image"] += 1
                continue
            q["_orig_id"] = orig[0]["question_id"]
            pos_pool[r][q["question_id"]] = q
        if sum(len(p) for p in pos_pool.values()) >= 100:   # enough candidates; older months only if needed
            break

    # fetch originals' bodies in batches of 100
    need = sorted({q["_orig_id"] for t in pos_pool.values() for q in t.values()})
    originals = {}
    for i in range(0, len(need), 100):
        ids = ";".join(map(str, need[i:i + 100]))
        for q in api(f"/questions/{ids}", filter=flt, pagesize=100)["items"]:
            originals[q["question_id"]] = q

    # valid positives per team (original has a body, pair not dropped by hand), shuffled
    valid = {}
    for team in TEAMS:
        ids = sorted(pos_pool[team])
        rng.shuffle(ids)
        ids.sort(key=lambda i: pos_pool[team][i]["_win"])   # newest month first, shuffled within a month
        valid[team] = []
        for qid in ids:
            q = pos_pool[team][qid]
            if not usable(originals.get(q["_orig_id"])):
                dropped["pos_original_missing_or_image"] += 1
            elif f"so-{qid}" in drops_manual:
                dropped["pos_manual_drop"] += 1
            else:
                valid[team].append(qid)
    quota_pos = water_fill({t: len(v) for t, v in valid.items()}, N_POS)
    positives = [make_item(pos_pool[t][qid], originals[pos_pool[t][qid]["_orig_id"]], t, True)
                 for t in TEAMS for qid in valid[t][:quota_pos[t]]]
    # negatives top every team up to an equal share of the 150 items
    share = (N_POS + N_NEG) // len(TEAMS)

    # ---- negatives: open, score >= 0, related-but-not-duplicate cached question
    neg_pool = defaultdict(dict)
    for q in search_all(False, 8):
        if q["question_id"] in seen_pos:
            continue
        if q.get("closed_date") or q.get("closed_reason"):
            dropped["neg_closed"] += 1
        elif q["score"] < 0:
            dropped["neg_score_below_0"] += 1
        elif not (FROM <= q["creation_date"] <= TO):
            dropped["neg_created_outside_nov"] += 1
        elif not usable(q):
            dropped["neg_body_mostly_image"] += 1
        else:
            r, why = route_for(q["tags"])
            if not r:
                dropped["neg_" + why] += 1
            else:
                neg_pool[r][q["question_id"]] = q

    def neg_items(team):
        """Lazily yield valid negative items for a team. Only questions whose /related reply is in the
        raw cache are used (no network). The cached question is the most similar related one."""
        ids = sorted(neg_pool[team])
        rng.shuffle(ids)
        for qid in ids:
            if not is_cached(f"/questions/{qid}/related", filter=flt, pagesize=15):
                continue
            q = neg_pool[team][qid]
            rel = api(f"/questions/{qid}/related", filter=flt, pagesize=15)["items"]
            best, best_s = None, -1.0
            for c in rel:
                if c["question_id"] == qid or not usable(c) or c.get("closed_reason"):
                    continue
                if SequenceMatcher(None, clean(q["title"]).lower(), clean(c["title"]).lower()).ratio() > 0.8:
                    dropped["neg_auto_title_near_identical"] += 1
                    continue
                s = similarity(q, c)
                if s > best_s:
                    best, best_s = c, s
            if best is None:
                dropped["neg_no_usable_related"] += 1
            elif f"so-{qid}" in drops_manual:
                dropped["neg_manual_drop_unmarked_duplicate_or_bad_pair"] += 1
            else:
                yield make_item(q, best, team, False)

    gens = {t: neg_items(t) for t in TEAMS}
    negatives = []
    count = {t: quota_pos[t] for t in TEAMS}   # items per team so far
    for team in TEAMS:
        while count[team] < share:
            item = next(gens[team], None)
            if item is None:
                break
            negatives.append(item)
            count[team] += 1
    # a team whose pool ran dry leaves a gap: the teams with the fewest items so far fill it
    live = set(TEAMS)
    while len(negatives) < N_NEG and live:
        team = min(live, key=lambda t: count[t])
        item = next(gens[team], None)
        if item is None:
            live.discard(team)
            continue
        negatives.append(item)
        count[team] += 1
    if len(negatives) < N_NEG:
        print(f"WARNING only {len(negatives)}/{N_NEG} negatives available", file=sys.stderr)

    items = positives + negatives
    # interleave deterministically so a prefix is balanced
    rng2 = random.Random(11)
    rng2.shuffle(items)
    (OUT / "manifest.json").write_text(json.dumps(items, indent=1, ensure_ascii=False))
    report(items, dropped)


def water_fill(avail, n):
    """Split n slots over teams as evenly as possible without exceeding what each has."""
    got = dict.fromkeys(avail, 0)
    while sum(got.values()) < n:
        open_ = [t for t in TEAMS if got[t] < avail[t]]
        if not open_:
            print(f"WARNING only {sum(got.values())}/{n} positives available", file=sys.stderr)
            break
        t = min(open_, key=lambda t: got[t])
        got[t] += 1
    return got


def make_item(new, cached, team, positive):
    return {
        "id": f"so-{new['question_id']}",
        "state": ["A user just asked this question:", post(new),
                  "The closest question already in the answer cache:", post(cached)],
        "questions": {
            "reuse_cache": {
                "type": "noul",
                "instructions": "Can the cached question's answer be reused to answer the user's question?",
                "criteria": {"true": "Same underlying question: the cached answer solves it.",
                             "false": "A different question: the cached answer would not solve it."}},
            "route": {
                "type": "choice",
                "instructions": "Which team's knowledge base should this user question be routed to?",
                "criteria": dict(TEAM_DESC)}},
        "gold": {"reuse_cache": positive, "route": team},
        "meta": {"new_id": new["question_id"], "cached_id": cached["question_id"],
                 "new_tags": new["tags"], "new_created": day(new["creation_date"]),
                 "closed_date": day(new.get("closed_date")) if positive else None,
                 "kind": "duplicate" if positive else "negative"},
        "source": (f"Stack Overflow q{new['question_id']} and q{cached['question_id']} "
                   f"(CC BY-SA 4.0), https://stackoverflow.com/q/{new['question_id']}"),
    }


def report(items, dropped):
    kinds = Counter(i["meta"]["kind"] for i in items)
    print(f"items: {len(items)}  by kind: {dict(kinds)}")
    print("route: positives/negatives")
    for t in TEAMS:
        p = sum(1 for i in items if i["gold"]["route"] == t and i["meta"]["kind"] == "duplicate")
        n = sum(1 for i in items if i["gold"]["route"] == t and i["meta"]["kind"] == "negative")
        print(f"  {t}: {p}/{n}")
    print("dropped candidates:", dict(dropped), "total", sum(dropped.values()))
    for k in ("duplicate", "negative"):
        print(k, "examples:", [i["id"] for i in items if i["meta"]["kind"] == k][:4])
    print(f"API calls this run: {calls}")


if __name__ == "__main__":
    main()
