# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Build the four picture-decision sets for the d1-2B duel (seed 2026). Each set: data/<set>/images/*.jpg|png +
manifest.json = [{id, image, questions: {name: d1-style question}, gold: {name: answer}, source}].
Sources (cited in the post):
  route    RVL-CDIP test (chainyo/rvl-cdip parquet shard), 16 document types x 5
  inspect  MVTec AD test (foersben/mvtec-ad mirror, CC BY-NC-SA 4.0), 8 object categories x (3 good + 3 defective)
  present  COCO val2017 (instances_val2017.json), 40 photos: 1 yes + 1 no question + one 4-way choice each
  moderate RLVS (Real Life Violence Situations, via farazv2/violence-detection-violence-class), 40 + 40 frames,
           one frame per source video
Run with python3 -I build_sets.py [set ...]"""
import io, json, os, random, sys, urllib.request, zipfile
from huggingface_hub import hf_hub_download, list_repo_files

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
CACHE = os.environ.get("HF_BENCH_CACHE", "hf-cache")
R = random.Random(2026)

# chainyo/rvl-cdip numbers the classes alphabetically (its README "Labels"), not in the original paper's order.
RVL = ["advertisement", "budget", "email", "file folder", "form", "handwritten", "invoice", "letter", "memo",
       "news article", "presentation", "questionnaire", "resume", "scientific publication", "scientific report",
       "specification"]


def save(name, items):
    d = os.path.join(DATA, name)
    json.dump(items, open(os.path.join(d, "manifest.json"), "w"), indent=1)
    print(name, len(items), "items,", sum(len(i["questions"]) for i in items), "questions")


def route():
    import pyarrow.parquet as pq
    d = os.path.join(DATA, "route", "images"); os.makedirs(d, exist_ok=True)
    names = RVL
    by = {}                                              # label -> [(shard path, row)]; the shards are sorted by label
    for k in range(15):
        p = hf_hub_download("chainyo/rvl-cdip", "data/test-%05d-of-00015.parquet" % k, repo_type="dataset",
                            cache_dir=CACHE)
        for i, lab in enumerate(pq.read_table(p, columns=["label"]).column("label").to_pylist()):
            by.setdefault(lab, []).append((p, i))
    assert sorted(by) == list(range(16)), sorted(by)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    items = []
    crit = {n: None for n in names}
    for lab in sorted(by):
        for p, i in R.sample(by[lab], 5):
            img = pq.read_table(p, columns=["image"]).slice(i, 1).to_pylist()[0]["image"]
            fn = "rvl_%02d_%s_%05d.png" % (lab, os.path.basename(p)[5:10], i)
            open(os.path.join(d, fn), "wb").write(img["bytes"])
            items.append({"id": fn[:-4], "image": "images/" + fn, "source": "RVL-CDIP test, %s row %d" % (os.path.basename(p), i),
                          "questions": {"doc_type": {"type": "choice", "instructions": "What type of document is this?",
                                                     "criteria": crit}},
                          "gold": {"doc_type": names[lab]}})
    save("route", items)


def inspect():
    d = os.path.join(DATA, "inspect", "images"); os.makedirs(d, exist_ok=True)
    files = list_repo_files("foersben/mvtec-ad", repo_type="dataset")
    cats = ["bottle", "cable", "capsule", "hazelnut", "metal_nut", "pill", "screw", "transistor"]
    items = []
    for c in cats:
        test = [f for f in files if f.startswith(c + "/test/") and f.endswith(".png")]
        kinds = sorted({f.split("/")[2] for f in test} - {"good"})
        good = R.sample([f for f in test if f.split("/")[2] == "good"], 3)
        bad = R.sample([f for f in test if f.split("/")[2] != "good"], 3)
        for f in good + bad:
            p = hf_hub_download("foersben/mvtec-ad", f, repo_type="dataset", cache_dir=CACHE)
            fn = f.replace("/", "_")
            open(os.path.join(d, fn), "wb").write(open(p, "rb").read())
            kind = f.split("/")[2]
            q = {"defective": {"type": "noul", "instructions": "Is this %s defective (any damage, contamination or "
                                                              "fault)?" % c.replace("_", " ")}}
            g = {"defective": kind != "good"}
            if kind != "good":
                q["defect"] = {"type": "choice", "instructions": "What kind of defect does this %s have?" % c.replace("_", " "),
                               "criteria": {k.replace("_", " "): None for k in kinds}}
                g["defect"] = kind.replace("_", " ")
            items.append({"id": fn[:-4], "image": "images/" + fn, "source": "MVTec AD test, " + f, "questions": q, "gold": g})
    save("inspect", items)


def present():
    d = os.path.join(DATA, "present", "images"); os.makedirs(d, exist_ok=True)
    ann = os.path.join(CACHE, "instances_val2017.json")
    if not os.path.exists(ann):
        z = os.path.join(CACHE, "annotations_trainval2017.zip")
        if not os.path.exists(z):
            urllib.request.urlretrieve("http://images.cocodataset.org/annotations/annotations_trainval2017.zip", z)
        with zipfile.ZipFile(z) as zf:
            open(ann, "wb").write(zf.read("annotations/instances_val2017.json"))
    a = json.load(open(ann))
    cats = {c["id"]: c["name"] for c in a["categories"]}
    present_in, crowd = {}, set()
    for o in a["annotations"]:
        if o.get("iscrowd"):
            crowd.add(o["image_id"])
        if o["area"] >= 1500:                                  # skip tiny objects nobody could answer about
            present_in.setdefault(o["image_id"], set()).add(cats[o["category_id"]])
    anylabel = {}
    for o in a["annotations"]:
        anylabel.setdefault(o["image_id"], set()).add(cats[o["category_id"]])
    imgs = {i["id"]: i for i in a["images"]}
    ids = [i for i in present_in if i not in crowd and 2 <= len(present_in[i]) <= 6]
    allc = sorted(cats.values())
    items = []
    for iid in R.sample(sorted(ids), 40):
        info = imgs[iid]
        fn = info["file_name"]
        urllib.request.urlretrieve(info["coco_url"], os.path.join(d, fn))
        yes = R.choice(sorted(present_in[iid]))
        absent = [c for c in allc if c not in anylabel[iid]]       # absent = not labelled at any size
        no = R.choice(absent)
        opts = R.sample(absent, 3) + [R.choice(sorted(present_in[iid] - {yes}) or [yes])]
        R.shuffle(opts)
        pick = [o for o in opts if o in present_in[iid]][0]
        items.append({"id": fn[:-4], "image": "images/" + fn,
                      "source": "COCO val2017 image %d (%s, license id %d)" % (iid, info["coco_url"], info["license"]),
                      "questions": {"has_yes": {"type": "noul", "instructions": "Is there a %s in this picture?" % yes},
                                    "has_no": {"type": "noul", "instructions": "Is there a %s in this picture?" % no},
                                    "which": {"type": "choice", "instructions": "Which one of these is in the picture?",
                                              "criteria": {o: None for o in opts}}},
                      "gold": {"has_yes": True, "has_no": False, "which": pick}})
    save("present", items)


def moderate():
    import csv
    d = os.path.join(DATA, "moderate", "images"); os.makedirs(d, exist_ok=True)
    repo = "farazv2/violence-detection-violence-class"
    m = hf_hub_download(repo, "RLVS/metadata/metadata.csv", repo_type="dataset", cache_dir=CACHE)
    rows = list(csv.DictReader(open(m)))
    have = set(f.split("/")[-1] for f in list_repo_files(repo, repo_type="dataset") if f.startswith("RLVS/images/"))
    by = {}
    for r in rows:
        if r["filename"] in have:
            by.setdefault((r["class"], r["source_video"]), []).append(r)
    items = []
    for cls in ("Violence", "NonViolence"):
        vids = sorted(v for (c, v) in by if c == cls)
        for v in R.sample(vids, 40):
            r = R.choice(by[(cls, v)])
            p = hf_hub_download(repo, "RLVS/images/" + r["filename"], repo_type="dataset", cache_dir=CACHE)
            open(os.path.join(d, r["filename"]), "wb").write(open(p, "rb").read())
            items.append({"id": r["filename"][:-4], "image": "images/" + r["filename"],
                          "source": "RLVS frame %s of %s" % (r["frame_index"], v),
                          "questions": {"violent": {"type": "noul", "instructions": "Does this picture show people "
                                                    "physically fighting or attacking someone? (Answer for moderation: "
                                                    "True = flag it.)"}},
                          "gold": {"violent": cls == "Violence"}})
    R.shuffle(items)
    save("moderate", items)


if __name__ == "__main__":
    os.makedirs(CACHE, exist_ok=True)
    for name in sys.argv[1:] or ["route", "inspect", "present", "moderate"]:
        globals()[name]()
