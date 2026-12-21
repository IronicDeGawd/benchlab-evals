# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Build the two picture-decision sets for the decision-model API test (seed 2026).

Each set: data/<set>/images/*.jpg + manifest.json = [{id, state: [str | {"image": file}], questions, gold, meta, source}].
Every picture is a JPEG under 300 KB (Cloudflare Clef's limit), so all four models get the same bytes.

  disaster  xBD / xView2 (Gupta et al. 2019, CC BY-NC-SA 4.0, Maxar Open Data imagery), copy on HF
            EVER-Z/torchange_xView2, test split shards 0 and 3. One building per item: before + after crop of the same
            spot, red box around the building. Gold = its Joint Damage Scale grade from the post-disaster mask
            (1 no damage .. 4 destroyed). 25 per grade, spread over disasters.
  wildlife  Snapshot Serengeti (LILA, CDLA-Permissive 1.0). Animal photos: images in the bounding-box file
            (an animal is really in that frame) whose sequence label is exactly one of SPECIES. Empty photos: images
            whose only label is "empty". 5 per species + 35 empty.

Run with python3 -I build_sets.py [disaster|wildlife ...]"""
import io
import json
import os
import random
import sys
import urllib.request
import zlib

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
CACHE = os.environ.get("HF_BENCH_CACHE", "hf-cache")
MAX_BYTES = 300_000
SEED = 2026

# Joint Damage Scale, Figure 4 of the xBD paper (arXiv 1911.09296), word for word.
JDS = [
    "No damage: undisturbed. No sign of water, structural or shingle damage, or burn marks.",
    "Minor damage: building partially burnt, water surrounding structure, volcanic flow nearby, roof elements missing, "
    "or visible cracks.",
    "Major damage: partial wall or roof collapse, encroaching volcanic flow, or surrounded by water/mud.",
    "Destroyed: scorched, completely collapsed, partially/completely covered with water/mud, or otherwise no longer "
    "present.",
]
DISASTER_KIND = {"fire": "wildfire", "wildfire": "wildfire", "hurricane": "hurricane", "flooding": "flood",
                 "tsunami": "tsunami", "earthquake": "earthquake", "volcano": "volcanic eruption", "tornado": "tornado"}

SPECIES = {   # LILA category name -> (choice key, plain description shown to the models)
    "zebra": ("zebra", "Zebra"),
    "wildebeest": ("wildebeest", "Wildebeest (gnu)"),
    "gazellethomsons": ("thomsons_gazelle", "Thomson's gazelle"),
    "gazellegrants": ("grants_gazelle", "Grant's gazelle"),
    "impala": ("impala", "Impala"),
    "hartebeest": ("hartebeest", "Hartebeest (kongoni)"),
    "topi": ("topi", "Topi"),
    "buffalo": ("buffalo", "African buffalo"),
    "elephant": ("elephant", "African elephant"),
    "giraffe": ("giraffe", "Giraffe"),
    "hyenaspotted": ("spotted_hyena", "Spotted hyena"),
    "warthog": ("warthog", "Warthog"),
    "lionfemale": ("lion", "Lion"),
    "lionmale": ("lion", "Lion"),
}
NONE_KEY = "no_animal"
# Bursts labelled "empty" by the volunteers that show something on review (2026-11-18), left out as unfair either way:
DROP = {
    "SER_S6#O08#1#21",     # brown blur filling the lens: an animal touching the camera
    "SER_S2#G11#1#291",    # bird-like shape above the grass heads
    "SER_S1#G03#3#192",    # orange shape in the bushes on frame 2
}


def jpeg(img, path):
    """Save under MAX_BYTES, lowering quality if needed."""
    for q in (90, 85, 80, 75, 70, 60):
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=q, optimize=True)
        if buf.tell() <= MAX_BYTES:
            open(path, "wb").write(buf.getvalue())
            return q
    raise RuntimeError(f"cannot fit {path} under {MAX_BYTES} bytes")


def save(name, items):
    json.dump(items, open(os.path.join(DATA, name, "manifest.json"), "w"), indent=1)
    print(name, len(items), "items", flush=True)


# ---------------------------------------------------------------- disaster
def disaster():
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download
    from scipy import ndimage

    d = os.path.join(DATA, "disaster", "images")
    os.makedirs(d, exist_ok=True)
    R = random.Random(SEED)
    rows = []
    for k in (0, 3):
        p = hf_hub_download("EVER-Z/torchange_xView2", "data/test-%05d-of-00006.parquet" % k, repo_type="dataset",
                            cache_dir=CACHE)
        t = pq.read_table(p)
        for i, name in enumerate(t.column("image_name").to_pylist()):
            rows.append((p, i, name.split("/")[-1]))
    cands = {g: [] for g in (1, 2, 3, 4)}          # grade -> [(tile, disaster, bbox, area)]
    tables = {}
    for p, i, tile in rows:
        t = tables.setdefault(p, pq.read_table(p, columns=["t2_mask"]))
        m = np.array(Image.open(io.BytesIO(t.column("t2_mask")[i].as_py()["bytes"])))
        for g in (1, 2, 3, 4):
            lab, n = ndimage.label(m == g, structure=np.ones((3, 3)))
            for j, sl in enumerate(ndimage.find_objects(lab), 1):
                area = int((lab[sl] == j).sum())
                y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
                if area < 300 or max(y1 - y0, x1 - x0) > 150:     # too small to judge / probably merged neighbours
                    continue
                if min(x0, y0) < 12 or max(x1, y1) > 1012:       # cut by the tile edge: the box would be clipped
                    continue
                cands[g].append((p, i, tile, (x0, y0, x1, y1), area))
    print({g: len(v) for g, v in cands.items()}, flush=True)
    items = []
    for g in (1, 2, 3, 4):
        pool = cands[g][:]
        R.shuffle(pool)
        by_dis, used_tiles, pick = {}, {}, []
        for c in pool:                              # round-robin over disasters, at most 2 buildings per tile
            by_dis.setdefault(c[2].rsplit("_", 1)[0], []).append(c)
        queues = list(by_dis.values())
        while len(pick) < 25 and any(queues):
            for q in queues:
                while q:
                    c = q.pop()
                    if used_tiles.get(c[2], 0) < 2:
                        used_tiles[c[2]] = used_tiles.get(c[2], 0) + 1
                        pick.append(c)
                        break
                if len(pick) == 25:
                    break
        for p, i, tile, (x0, y0, x1, y1), area in pick:
            t = pq.read_table(p, columns=["t1_image", "t2_image"]).slice(i, 1).to_pylist()[0]
            before = Image.open(io.BytesIO(t["t1_image"]["bytes"])).convert("RGB")
            after = Image.open(io.BytesIO(t["t2_image"]["bytes"])).convert("RGB")
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            side = min(512, max(192, 3 * max(x1 - x0, y1 - y0)))
            left = min(max(0, cx - side // 2), 1024 - side)
            top = min(max(0, cy - side // 2), 1024 - side)
            s = 384 / side
            box = [(x0 - left) * s - 4, (y0 - top) * s - 4, (x1 - left) * s + 4, (y1 - top) * s + 4]
            iid = f"{tile}_g{g}_{x0}_{y0}"
            files = []
            for tag, im in (("before", before), ("after", after)):
                c = im.crop((left, top, left + side, top + side)).resize((384, 384), Image.LANCZOS)
                ImageDraw.Draw(c).rectangle(box, outline=(255, 0, 0), width=2)
                fn = f"{iid}_{tag}.jpg"
                jpeg(c, os.path.join(d, fn))
                files.append(fn)
            dis = tile.rsplit("_", 1)[0]
            kind = next((v for k, v in DISASTER_KIND.items() if k in dis), "disaster")
            items.append({
                "id": iid,
                "state": [f"Satellite images of the same place before and after a {kind}. "
                          "Assess only the building inside the red box.",
                          "Before:", {"image": files[0]}, "After:", {"image": files[1]}],
                "questions": {
                    "damage": {"type": "score",
                               "instructions": "How damaged is the building inside the red box? Compare the before "
                                               "and after images.",
                               "criteria": JDS},
                    "send_team_first": {"type": "noul",
                                        "instructions": "Should a field team visit this building in the first wave?",
                                        "criteria": {"true": "Major damage or destroyed.",
                                                     "false": "No damage or minor damage."}},
                },
                "gold": {"damage": g - 1, "send_team_first": g >= 3},
                "meta": {"disaster": dis, "kind": kind, "tile": tile, "bbox": [x0, y0, x1, y1], "area_px": area},
                "source": f"xBD test {tile} (xView2, CC BY-NC-SA 4.0, Maxar Open Data); copy EVER-Z/torchange_xView2",
            })
    R.shuffle(items)
    save("disaster", items)


# ---------------------------------------------------------------- wildlife
def annotations(path, keep):
    """Stream the 5.5 GB pretty-printed LILA file; yield the annotation dicts that pass keep(annotation)."""
    with open(path, "rb") as f:
        f.seek(2278000000)
        for ln in f:
            if ln.startswith(b' "annotations"'):
                break
        buf = []
        for ln in f:
            if ln.startswith(b"  {"):
                buf = [b"{"]
            elif ln.startswith(b"  }"):
                buf.append(b"}")
                a = json.loads(b"".join(buf))
                if keep(a):
                    yield a
                buf = []
            elif buf:
                buf.append(ln)


def wildlife():
    src = os.path.join(CACHE, "serengeti")
    d = os.path.join(DATA, "wildlife", "images")
    os.makedirs(d, exist_ok=True)
    R = random.Random(SEED)
    bb = json.load(open(os.path.join(src, "SnapshotSerengetiBboxes_20190903.json")))
    kinds = {}
    for a in bb["annotations"]:
        kinds.setdefault(a["image_id"], set()).add(a["category_id"])
    boxed = {i for i, k in kinds.items() if k == {1}}       # animals only: no person, vehicle or "group" box
    sample = lambda i: zlib.crc32(i.encode()) % 400 == 0      # ~1 in 400 of all images, for the empty pool
    big = os.path.join(src, "SnapshotSerengeti_S1-11_v2.1.json")
    labels, seq_of = {}, {}
    for a in annotations(big, lambda a: a.get("image_id", "") in boxed or sample(a.get("image_id", ""))):
        labels.setdefault(a["image_id"], []).append(a["category_id"])
        seq_of[a["image_id"]] = a["seq_id"]
    names = {}
    with open(os.path.join(src, "SnapshotSerengeti_S1-11_v2.1.json"), "rb") as f:   # category table is at the top
        head = f.read(5000).decode()
    for blk in head.split('"categories": [', 1)[1].split("]", 1)[0].split("{")[1:]:
        c = json.loads("{" + blk.split("}", 1)[0] + "}")
        names[c["id"]] = c["name"]
    by_sp, empty = {}, []
    for img, cs in labels.items():
        sp = {names[c] for c in cs}
        if img in boxed and len(sp) == 1 and next(iter(sp)) in SPECIES:
            by_sp.setdefault(SPECIES[next(iter(sp))][0], []).append(img)
        elif img not in boxed and sp == {"empty"}:
            empty.append(img)
    print({k: len(v) for k, v in by_sp.items()}, "empty", len(empty), flush=True)
    # The labels belong to the camera's whole burst (sequence, usually 3 shots), so each item is the whole burst:
    # one frame alone can be a patch of fur nobody could name. Spares are drawn because a burst is dropped if any of
    # its frames carries another label.
    cand = [(sp, seq_of[i]) for sp, imgs in sorted(by_sp.items()) for i in R.sample(sorted(imgs), min(12, len(imgs)))]
    cand += [(NONE_KEY, seq_of[i]) for i in R.sample(sorted(empty), 80)]
    want = {s for _, s in cand}
    frames = {}
    for a in annotations(big, lambda a: a.get("seq_id") in want):
        frames.setdefault(a["seq_id"], {}).setdefault(a["image_id"], set()).add(names[a["category_id"]])
    picks, seen = [], set()
    for sp, s in cand:
        fr = frames.get(s, {})
        labs = set().union(*fr.values()) if fr else set()
        ok = labs == {"empty"} if sp == NONE_KEY else len(labs) == 1 and SPECIES.get(next(iter(labs)), (None,))[0] == sp
        n_have = sum(p[0] == sp for p in picks)
        if ok and s not in seen and s not in DROP and 1 <= len(fr) <= 3 and n_have < (35 if sp == NONE_KEY else 5):
            picks.append((sp, s, sorted(fr)))
            seen.add(s)
    print("picked", {sp: sum(p[0] == sp for p in picks) for sp in sorted({p[0] for p in picks})}, flush=True)
    criteria = {k: v for k, v in sorted({v[0]: v[1] for v in SPECIES.values()}.items())}
    criteria[NONE_KEY] = "No animal in any of the photos (only grass, trees, rocks, sky or darkness)"
    items = []
    base = "https://lilawildlife.blob.core.windows.net/lila-wildlife/snapshotserengeti-unzipped/"
    for sp, s, imgs in picks:
        state = [f"Camera-trap burst from Serengeti National Park, Tanzania: {len(imgs)} photo"
                 f"{'s' if len(imgs) > 1 else ''} taken one after another when the camera was triggered."]
        for img in imgs:
            raw = urllib.request.urlopen(base + img + ".JPG", timeout=60).read()
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            im.thumbnail((1024, 1024), Image.LANCZOS)
            fn = img.replace("/", "_") + ".jpg"
            jpeg(im, os.path.join(d, fn))
            state.append({"image": fn})
        items.append({
            "id": s.replace("#", "_"),
            "state": state,
            "questions": {
                "animal_present": {"type": "noul",
                                   "instructions": "Is at least one wild animal visible in any of these photos, even "
                                                   "far away, partly hidden, very close to the lens or at night?"},
                "species": {"type": "choice", "instructions": "Which animal is in these photos?", "criteria": criteria},
            },
            "gold": {"animal_present": sp != NONE_KEY, "species": sp},
            "meta": {"seq_id": s, "images": imgs},
            "source": f"Snapshot Serengeti burst {s} (LILA, CDLA-Permissive 1.0, University of Minnesota Lion Center)",
        })
    R.shuffle(items)
    save("wildlife", items)


if __name__ == "__main__":
    for s in sys.argv[1:] or ["disaster", "wildlife"]:
        {"disaster": disaster, "wildlife": wildlife}[s]()
