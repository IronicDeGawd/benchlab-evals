<!-- BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora. -->
# Data used by the OCR test (nothing is copied here)

| Page id | Source | Licence |
|---|---|---|
| h01, h02, h03 receipts | CORD v2 test #14, #20, #38, https://huggingface.co/datasets/naver-clova-ix/cord-v2 (ground truth = the CORD labels; h03 has one corrected spelling: item 4 "Garlic") | CC BY 4.0 |
| h04 book scan | "A modern Hercules" (Internet Archive), page 103, validated Wikisource text: https://en.wikisource.org/wiki/Page:%22A_modern_Hercules%22,_the_tale_of_a_sculptress_(IA_amodernherculest00wins).pdf/103 (running head not in the ground truth) | public domain scan; Wikisource text |
| h05 newspaper scan | "A Chicken in Every Pot" political ad, NARA 187095: https://en.wikisource.org/wiki/Page:%22A_Chicken_in_Every_Pot%22_political_ad_and_rebuttal_article_in_New_York_Times_-_NARA_-_187095.tif/1 | US National Archives; Wikisource text |
| h06 letter | Lovecraft letter to Henneberger, 1924: https://en.wikisource.org/wiki/Page:Lovecraft_letter_to_Henneberger_1924-02-02.pdf/1 | Wikisource |
| h07 rough photo | the manifest says "Newspaper page 10 shot badly" (steep angle, curl, dim light, hand shadow, shake, 1700 px, JPEG q40), made by `hard/build/hard_photo.py` from a source page image that is not included | derived |
| h08 low-res screenshot | the manifest says "Screenshot page 06 at 1024x640, JPEG q35" (source page image not included) | derived |

`hard/build/wikisource.py` and `wiki2md.py` fetch and convert the Wikisource pages. The CORD test split used is the HF parquet `test-00000-of-00001`; take rows 14, 20 and 38 (0-based test index) and keep the phone photos.
Wikisource text is available under CC BY-SA; check each page's licence line. Third-party material stays under its own licence; the repository licence does not cover it.
