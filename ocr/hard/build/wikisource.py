# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""Fetch a proofread Wikisource scan page: the scan image and its validated transcription (body only)."""
import json, re, sys, urllib.parse, urllib.request
UA = {"User-Agent": "ocr-bench/1.0 (personal OCR benchmark; contact via github IronicDeGawd)"}
API = "https://en.wikisource.org/w/api.php?"

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()

def fetch(title, out_stem, width=2000):
    q = API + urllib.parse.urlencode({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
                                      "titles": title, "format": "json"})
    page = next(iter(json.loads(get(q))["query"]["pages"].values()))
    text = page["revisions"][0]["slots"]["main"]["*"]
    body = re.sub(r"<noinclude>.*?</noinclude>", "", text, flags=re.S).strip()
    m = re.match(r"Page:(.+?)(?:/(\d+))?$", title)
    fname, num = m.group(1), m.group(2)
    q = API + urllib.parse.urlencode({"action": "query", "titles": "File:" + fname, "prop": "imageinfo",
                                      "iiprop": "url", "format": "json",
                                      **({"iiurlparam": f"page{num}-{width}px"} if num and not fname.endswith(".tif")
                                         else {"iiurlwidth": width})})
    info = next(iter(json.loads(get(q))["query"]["pages"].values()))["imageinfo"][0]
    img = get(info.get("thumburl") or info["url"])
    ext = ".png" if img[:4] == b"\x89PNG" else ".jpg"
    open(out_stem + ext, "wb").write(img)
    open(out_stem + ".wiki.txt", "w").write(body)
    print(out_stem + ext, len(img), "bytes;", len(body), "chars")

if __name__ == "__main__":
    fetch(sys.argv[1], sys.argv[2])
