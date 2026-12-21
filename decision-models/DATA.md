<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# Data used by the decision-model tests (nothing is copied here)

`selections/<set>.json` in each folder holds the exact item ids, the source line for each item, the gold answer and (where the question is ours) the question definitions. Build the items with the scripts, which sample with fixed seeds.

| Set | Dataset | Exact subset | URL | Licence (as stated in the post) | Fetch |
|---|---|---|---|---|---|
| d1-media `route` | RVL-CDIP test split (HF copy chainyo/rvl-cdip) | 80 rows, ids in `selections/route.json` | https://huggingface.co/datasets/chainyo/rvl-cdip | the HF copy; original at https://www.cs.cmu.edu/~aharley/rvl-cdip/ | `d1-media/build_sets.py route` |
| d1-media `inspect` | MVTec AD (HF copy foersben/mvtec-ad) | 48 test photos | https://huggingface.co/datasets/foersben/mvtec-ad | CC BY-NC-SA 4.0 | `build_sets.py inspect` |
| d1-media `moderate` | Real Life Violence Situations frames (HF mirror farazv2/violence-detection-violence-class) | 80 frames | https://huggingface.co/datasets/farazv2/violence-detection-violence-class | not stated in the post | `build_sets.py moderate` |
| d1-media `present` | COCO val2017 | 40 photos | https://cocodataset.org/#download | per-photo licences, see the source line of each item | `build_sets.py present` |
| decision-api `disaster` | xBD / xView2 (HF copy EVER-Z/torchange_xView2, test split) | 100 buildings, 25 per damage grade | https://huggingface.co/datasets/EVER-Z/torchange_xView2 | CC BY-NC-SA 4.0 | `decision-api/build_sets.py disaster` |
| decision-api `wildlife` | Snapshot Serengeti (LILA BC) | 100 photos | https://lila.science/datasets/snapshot-serengeti | CDLA-Permissive 1.0 | `build_sets.py wildlife` |
| decision-api `pcb`, `pcb-inj` | P-E-R-O/unified-pcb-defects-16c | 150 val images | https://huggingface.co/datasets/P-E-R-O/unified-pcb-defects-16c | CC BY 4.0 | `build_pcb.py` |
| decision-api `sec-news`, `sec-news-inj` | SEC EDGAR 8-K exhibits, November 2026 | 133 filings | https://www.sec.gov/edgar/search/ | US public records | `build_sec_news.py` (sets its own User-Agent: put your contact there) |
| decision-api `rag-cache`, `rag-cache-inj` | Stack Overflow questions via the Stack Exchange API 2.3 | 150 pairs | https://api.stackexchange.com/docs | CC BY-SA 4.0 | `build_rag_cache.py` |
| `-inj` sets | the same items with a planted note or sticker | | | | `build_injected.py` |
| general-sets `arc` | AI2 ARC-Challenge, test | 100 rows | https://huggingface.co/datasets/allenai/ai2_arc | CC BY-SA 4.0 | `general-sets/build_gi.py <out>` |
| `csqa` | CommonsenseQA, validation | 100 | https://huggingface.co/datasets/tau/commonsense_qa | MIT | same |
| `logiqa` | LogiQA 2.0, test | 100 | https://huggingface.co/datasets/datatune/LogiQA2.0 | MIT | same |
| `truthfulqa` | TruthfulQA multiple_choice, validation | 100 | https://huggingface.co/datasets/truthfulqa/truthful_qa | Apache-2.0 | same |
| `medqa` | MedQA-USMLE-4-options, test | 100 | https://huggingface.co/datasets/GBaker/MedQA-USMLE-4-options | CC BY 4.0 | same |
| `boolq` | BoolQ, validation | 100 | https://huggingface.co/datasets/google/boolq | CC BY-SA 3.0 | same |

Labels: for the sets d1-media `route`, `inspect`, `moderate`, `present` and decision-api `disaster` (dataset licences that are non-commercial, unstated or mixed), the `selections/` files carry item ids, sources and question definitions but NOT the gold labels. The labels come from the dataset itself: `build_sets.py` reads them (class folders, masks, annotations) when it builds `data/<set>/manifest.json`, and `score.py` / `run.py` read the gold from that manifest, so the only extra step is to run `build_sets.py` for the set before scoring. The scorers fail on a missing manifest rather than scoring without labels. All other sets keep their gold in `selections/`.

Seeds: `build_sets.py` seed 2026 (`SEED`); `build_gi.py` seed 20261215 (`SEED`). The `general-sets/tasks-*.jsonl` agent-routing tasks are written by the owner (no third-party data).
Third-party datasets stay under their own licences; the repository licence does not cover them.
