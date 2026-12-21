# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Build the 150-item PCB close-up set (75 defective + 75 OK) from
P-E-R-O/unified-pcb-defects-16c (CC BY 4.0). Run: python3 -I build_pcb.py
Reads raw/pcb/{test,val}/{images,labels}, provenance.csv. Val images are fetched on demand."""
import csv, glob, io, json, os, random, subprocess, collections
from PIL import Image, ImageDraw, ImageFilter, ImageStat

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(ROOT, "raw/pcb")
OUT = os.path.join(ROOT, "data/pcb")
IMG_OUT = os.path.join(OUT, "images")
HF = "https://huggingface.co/datasets/P-E-R-O/unified-pcb-defects-16c/resolve/main"
rng = random.Random(42)

CLASSES = ["insufficient_solder", "excess_solder", "solder_bridge", "solder_void", "missing_component",
           "shifted_component", "burn", "physical_damage", "oxidation", "missing_hole", "mouse_bite",
           "open_circuit", "short", "spur", "spurious_copper", "pin_hole"]
DESC = {
    "insufficient_solder": "A solder joint with too little solder; the pad or lead is not fully covered.",
    "excess_solder": "A solder joint with too much solder, a large blob.",
    "solder_bridge": "Solder joins two neighbouring pads or pins that should be separate.",
    "solder_void": "A hole or bubble inside a solder joint.",
    "missing_component": "A part that should be on the board is absent, leaving bare pads.",
    "shifted_component": "A part sits off its pads, shifted or tilted.",
    "burn": "A scorched or darkened area from overheating.",
    "physical_damage": "A crack, scratch, chip or broken area on the board or a part.",
    "oxidation": "Rust-coloured or dull tarnish on pads, leads or copper.",
    "missing_hole": "A drilled hole that should be on the board is absent.",
    "mouse_bite": "A small bite-shaped notch taken out of the edge of a copper trace.",
    "open_circuit": "A copper trace is broken, so the circuit is cut.",
    "short": "Two separate copper traces are joined by stray copper.",
    "spur": "A small sharp spike of extra copper sticking out from a trace.",
    "spurious_copper": "A leftover patch of copper where there should be none.",
    "pin_hole": "A tiny hole in the copper.",
}
UPSTREAM = {"parsavictor": "ParsaVictor/Roboflow", "hripcb": "HRIPCB", "deeppcb": "DeepPCB"}
# 75 defective: 5 for 11 classes, 4 for 5 classes
QUOTA = {c: 5 for c in CLASSES}
for c in ["burn", "shifted_component", "missing_hole", "excess_solder", "solder_void"]:
    QUOTA[c] = 4
assert sum(QUOTA.values()) == 75


# Source pictures rejected on review of the first build (pasted black boxes, noise / false colour, drawn
# red marks, screenshots, collages, near-black frames, defect not visible). Whole picture is skipped.
BAD_SRC = {"test/test_000032", "test/test_000040", "test/test_000063", "test/test_000096", "test/test_000125",
           "test/test_000310", "test/test_000311", "test/test_000359", "val/val_000121", "val/val_000138",
           "val/val_000149", "val/val_000202", "val/val_000319"}
BAD_SRC |= set(json.load(open(f"{RAW}/bad_src_extra.json"))) if os.path.exists(f"{RAW}/bad_src_extra.json") else set()
PREFETCH_TRAIN = {"solder_void": 300, "oxidation": 300, "burn": 40, "physical_damage": 30, "shifted_component": 30,
                  "excess_solder": 30, "missing_hole": 30, "insufficient_solder": 20, "solder_bridge": 20,
                  "missing_component": 20}


def clean_crop(img, grey=False):
    """Reject augmentation artefacts, drawn marks and unreadable frames (colour photos only for noise/black)."""
    import numpy as np
    a = np.asarray(img.convert("RGB")).astype(int)
    g = np.asarray(img.convert("L")).astype(int)
    med = np.asarray(img.convert("L").filter(ImageFilter.MedianFilter(3))).astype(int)
    sat = np.asarray(img.convert("HSV"))[..., 1].mean()
    if sat < 15 and ((g > 40) & (g < 215)).mean() < 0.2:
        return True  # black/white bare-board scans (no grey levels): nothing else to check
    if g.mean() < 25 or (g < 30).mean() > 0.9:
        return False  # near black
    if (abs(g - med) > 50).mean() > 0.012:
        return False  # salt-and-pepper noise
    if (a.sum(2) <= 6).mean() > 0.02:
        return False  # pasted solid black rectangle
    v = np.asarray(img.convert("HSV"))
    if grey and ((v[..., 1] < 30) & (v[..., 2] > 110)).mean() > 0.12:
        return False  # bare grey / white background (board edge, metal, desk)
    if ((a[..., 0] > 180) & (a[..., 1] < 70) & (a[..., 2] < 70)).mean() > 0.001:
        return False  # red mark
    return True


def prefetch_train():
    """Download only the train pictures that hold a scarce class (sampled), so replacements exist."""
    by_cls = collections.defaultdict(list)
    for lf in sorted(glob.glob(f"{RAW}/train/labels/*.txt")):
        for c in {int(l.split()[0]) for l in open(lf) if l.strip()}:
            by_cls[CLASSES[c]].append(os.path.basename(lf)[:-4])
    os.makedirs(f"{RAW}/train/images", exist_ok=True)
    want = set()
    for cls, n in PREFETCH_TRAIN.items():
        names = by_cls[cls][:]; random.Random(7).shuffle(names); want |= set(names[:n])
    procs = []
    for n in sorted(want):
        p = f"{RAW}/train/images/{n}.jpg"
        if not os.path.exists(p):
            procs.append(subprocess.Popen(["curl", "-sL", f"{HF}/images/train/{n}.jpg", "-o", p]))
            if len(procs) >= 4:
                [q.wait() for q in procs]; procs = []
    [q.wait() for q in procs]
    for f in glob.glob(f"{RAW}/train/images/*.jpg"):  # drop any truncated download
        if os.path.getsize(f) < 1000:
            os.remove(f)


def ensure_images(split):
    d = f"{RAW}/{split}/images"
    os.makedirs(d, exist_ok=True)
    if len(glob.glob(d + "/*.jpg")) >= 300:
        return
    names = [os.path.basename(f)[:-4] for f in glob.glob(f"{RAW}/{split}/labels/*.txt")]
    for n in names:
        p = f"{d}/{n}.jpg"
        if not os.path.exists(p):
            subprocess.run(["curl", "-sL", f"{HF}/images/{split}/{n}.jpg", "-o", p], check=True)


prov = {r["filename"]: r for r in csv.DictReader(open(f"{RAW}/provenance.csv"))}


def load(split):
    items = {}
    for lf in sorted(glob.glob(f"{RAW}/{split}/labels/*.txt")):
        name = os.path.basename(lf)[:-4]
        ip = f"{RAW}/{split}/images/{name}.jpg"
        if not os.path.exists(ip):
            continue
        W, H = Image.open(ip).size
        boxes = []
        for l in open(lf):
            p = l.split()
            if len(p) < 5:
                continue
            c = int(p[0]); cx, cy, w, h = [float(v) for v in p[1:5]]
            boxes.append((c, (cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H))
        items[name] = dict(split=split, name=name, path=ip, W=W, H=H, boxes=boxes,
                           src=prov[name + ".jpg"]["upstream_source"], cluster=prov[name + ".jpg"]["board_cluster_id"])
    return items


def inter(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def square_crop(cx, cy, side, W, H):
    side = int(round(min(side, W, H)))
    x1 = int(round(min(max(cx - side / 2, 0), W - side)))
    y1 = int(round(min(max(cy - side / 2, 0), H - side)))
    return (x1, y1, x1 + side, y1 + side)


def defect_candidates(it, factors=(4, 3, 2.5)):
    out = []
    for i, (c, x1, y1, x2, y2) in enumerate(it["boxes"]):
        long = max(x2 - x1, y2 - y1)
        for f in factors:
            side = max(160, f * long)
            crop = square_crop((x1 + x2) / 2, (y1 + y2) / 2, side, it["W"], it["H"])
            # box must sit fully inside the crop, and no other labelled box may touch it
            if not (crop[0] <= x1 and crop[1] <= y1 and crop[2] >= x2 and crop[3] >= y2):
                continue
            if any(inter(crop, b[1:]) for j, b in enumerate(it["boxes"]) if j != i):
                continue
            out.append(dict(it=it, cls=CLASSES[c], box=[round(v, 1) for v in (x1, y1, x2, y2)], crop=crop, factor=f))
            break
    return out


def textured(img, ref_std):
    """Real circuitry, not blank: enough contrast and edges; for black/white bare-board scans
    both copper and substrate must fill a fair share and show several trace edges."""
    g = img.convert("L")
    st = ImageStat.Stat(g)
    edges = ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).mean[0]
    if st.stddev[0] < 0.8 * ref_std or edges < 6:
        return False
    sat = ImageStat.Stat(img.convert("HSV")).mean[1]
    if sat < 15:  # grey / binary scan
        dark = sum(g.histogram()[:128]) / (g.width * g.height)
        return 0.2 < dark < 0.8 and edges > 10
    return True


def ok_crop(it, side, img, ref_std, tries=300):
    W, H = it["W"], it["H"]
    side = int(min(side, W, H))
    expanded = []
    for _, x1, y1, x2, y2 in it["boxes"]:
        m = 0.5 * max(x2 - x1, y2 - y1)
        expanded.append((x1 - m, y1 - m, x2 + m, y2 + m))
    for _ in range(tries):
        x1 = rng.randint(0, W - side); y1 = rng.randint(0, H - side)
        crop = (x1, y1, x1 + side, y1 + side)
        if x1 <= 2 or y1 <= 2 or x1 + side >= W - 2 or y1 + side >= H - 2:
            continue  # keep clear of the picture edge
        if any(inter(crop, e) for e in expanded):
            continue
        if textured(img.crop(crop), ref_std):
            return crop
    return None


def save_jpg(img, path):
    img = img.convert("RGB")
    if max(img.size) > 768:
        s = 768 / max(img.size)
        img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    for q in (92, 85, 75, 65):
        buf = io.BytesIO(); img.save(buf, "JPEG", quality=q)
        if buf.tell() < 290_000:
            break
    open(path, "wb").write(buf.getvalue())
    return img.size, buf.tell()


def main():
    for s in ("test", "val"):
        ensure_images(s)
    prefetch_train()
    pools = {s: {n: it for n, it in load(s).items() if f"{s}/{n}" not in BAD_SRC} for s in ("test", "val", "train")}
    # defective candidates, test first, then val, then train; one crop per source picture (defective and OK alike)
    chosen, used_img = [], collections.Counter()
    ordered_by_cls, used_cluster, cls_cluster = {}, collections.Counter(), set()

    def pick(cls, n):
        got = []
        for c in ordered_by_cls[cls]:
            if len(got) >= n:
                break
            k = (c["it"]["split"], c["it"]["name"])
            if used_img[k] >= 1 or used_cluster[c["it"]["cluster"]] >= 2 or (cls, c["it"]["cluster"]) in cls_cluster:
                continue
            if not clean_crop(Image.open(c["it"]["path"]).convert("RGB").crop(c["crop"])):
                continue
            got.append(c); used_img[k] += 1; used_cluster[c["it"]["cluster"]] += 1; cls_cluster.add((cls, c["it"]["cluster"]))
        return got

    for cls in CLASSES:
        cands = {s: [c for it in pools[s].values() for c in defect_candidates(it) if c["cls"] == cls] for s in pools}
        ordered_by_cls[cls] = []
        for s in ("test", "val", "train"):
            random.Random(f"{cls}{s}").shuffle(cands[s]); ordered_by_cls[cls] += cands[s]
        picked = pick(cls, QUOTA[cls])
        print(cls, "cands", {s: len(v) for s, v in cands.items()}, "picked", len(picked),
              {s: sum(1 for p in picked if p["it"]["split"] == s) for s in pools})
        chosen += picked
    # classes that ran short (clean pictures exhausted) are topped up from plentiful ParsaVictor classes
    fill = ["missing_component", "insufficient_solder", "solder_bridge", "excess_solder", "physical_damage"]
    i = 0
    while len(chosen) < 75 and i < 50:
        got = pick(fill[i % len(fill)], 1); chosen += got; i += 1
        if got:
            print("fill", fill[(i - 1) % len(fill)])
    print("defective picked", len(chosen))
    assert len(chosen) == 75, len(chosen)

    # OK crops. Final build: taken from raw/pcb/ok_pool.json, the OK crops that survived manual review
    # (whole-picture rejects are in BAD_SRC). Paired per upstream dataset, closest crop size to each defective crop.
    # Without the pool file, OK crops are generated at random (the first-pass method, kept below).
    oks = None
    if os.path.exists(f"{RAW}/ok_pool.json"):
        oks = []
        poolj = json.load(open(f"{RAW}/ok_pool.json"))
        up = {v: k for k, v in UPSTREAM.items()}
        for p in sorted(chosen, key=lambda c: (c["it"]["split"], c["it"]["name"])):
            side = p["crop"][2] - p["crop"][0]; src = p["it"]["src"]
            best = None
            for o in poolj:
                if up[o["ds"]] != src:
                    continue
                sp, nm = o["src"].split("/")
                if nm not in pools[sp]:
                    continue
                it = pools[sp][nm]
                if used_img[(sp, nm)] >= 1 or used_cluster[it["cluster"]] >= 2:
                    continue
                d = abs((o["crop"][2] - o["crop"][0]) - side)
                if best is None or d < best[0]:
                    best = (d, o, it)
            if best is None:
                raise SystemExit("OK pool exhausted for " + src)
            _, o, it = best
            oks.append(dict(it=it, cls="none", box=None, crop=tuple(o["crop"]), factor=None))
            used_img[(it["split"], it["name"])] += 1; used_cluster[it["cluster"]] += 1
    if oks is None:
        stds = {}
        for p in chosen:
            it = p["it"]
            stds.setdefault(it["name"], ImageStat.Stat(Image.open(it["path"]).convert("L")).stddev[0])
        oks, ok_img = [], collections.Counter()
        order = sorted(chosen, key=lambda c: (c["it"]["split"], c["it"]["name"]))
        for p in order:
            src = p["it"]["src"]; side = p["crop"][2] - p["crop"][0]
            pool = [it for s in pools for it in pools[s].values() if it["src"] == src and used_img[(it["split"], it["name"])] < 1 and used_cluster[it["cluster"]] < 2]
            random.Random(f'{p["it"]["split"]}{p["it"]["name"]}').shuffle(pool)
            crop = None
            while crop is None and side >= 160:
                for it in pool:
                    if min(it["W"], it["H"]) < side * 1.15:
                        continue
                    img = Image.open(it["path"]).convert("RGB")
                    ref = ImageStat.Stat(img.convert("L")).stddev[0]
                    rng.seed(f'{p["it"]["name"]}{it["name"]}{side}')
                    crop = ok_crop(it, side, img, ref, tries=60)
                    if crop and not clean_crop(img.crop(crop), grey=True):
                        crop = None
                    if crop:
                        oks.append(dict(it=it, cls="none", box=None, crop=crop, factor=None)); used_img[(it["split"], it["name"])] += 1; used_cluster[it["cluster"]] += 1
                        break
                if crop is None:
                    side = int(side * 0.85)  # no room at this size: shrink the OK crop, floor 160
            if crop is None:
                raise SystemExit("no OK crop for " + src)
    allitems = chosen + oks
    import hashlib
    allitems.sort(key=lambda c: hashlib.md5(f'{c["it"]["split"]}{c["it"]["name"]}{c["crop"]}'.encode()).hexdigest())

    os.makedirs(IMG_OUT, exist_ok=True)
    for f in glob.glob(IMG_OUT + "/*.jpg"):
        os.remove(f)
    manifest, sheets = [], {True: [], False: []}
    for n, c in enumerate(allitems, 1):
        it = c["it"]; iid = f"pcb-{n}"
        img = Image.open(it["path"]).convert("RGB").crop(c["crop"])
        size, nbytes = save_jpg(img, f"{IMG_OUT}/{iid}.jpg")
        defective = c["cls"] != "none"
        manifest.append({
            "id": iid,
            "state": ["A close-up from an automated PCB inspection camera.", {"image": f"{iid}.jpg"}],
            "questions": {
                "defective": {"type": "noul", "instructions": "Does this part of the board have a manufacturing or field defect?",
                              "criteria": {"true": "There is a defect.", "false": "The board looks OK here."}},
                "defect_type": {"type": "choice", "instructions": "Which defect is it?",
                                "criteria": {**{k: DESC[k] for k in CLASSES}, "none": "No defect"}}},
            "gold": {"defective": defective, "defect_type": c["cls"]},
            "meta": {"source_image": f"{it['split']}/{it['name']}.jpg", "source_dataset": UPSTREAM[it["src"]],
                     "board_cluster": it["cluster"], "box": c["box"], "crop": list(c["crop"]),
                     "crop_factor": c["factor"], "size": list(size), "bytes": nbytes},
            "source": f"P-E-R-O/unified-pcb-defects-16c {it['split']} {it['name']}.jpg (CC BY 4.0; upstream {UPSTREAM[it['src']]})"})
        sheets[defective].append((iid, f"{IMG_OUT}/{iid}.jpg", c["cls"]))
    json.dump(manifest, open(f"{OUT}/manifest.json", "w"), indent=1)

    for defective, name in ((True, "contact-defective.jpg"), (False, "contact-ok.jpg")):
        lst = sheets[defective]; T, cols = 220, 8; rows = -(-len(lst) // cols)
        sheet = Image.new("RGB", (cols * T, rows * (T + 18)), "white"); d = ImageDraw.Draw(sheet)
        for i, (iid, path, cls) in enumerate(lst):
            im = Image.open(path); im.thumbnail((T - 4, T - 4))
            x, y = (i % cols) * T, (i // cols) * (T + 18)
            sheet.paste(im, (x + 2, y + 2))
            d.text((x + 3, y + T), f"{iid} {cls if defective else ''}", fill="black")
        sheet.save(f"{RAW}/{name}", quality=85)

    cnt = collections.Counter(m["gold"]["defect_type"] for m in manifest)
    print(dict(cnt))
    print(collections.Counter((m["gold"]["defective"], m["meta"]["source_dataset"]) for m in manifest))
    print("max bytes", max(m["meta"]["bytes"] for m in manifest))


main()
