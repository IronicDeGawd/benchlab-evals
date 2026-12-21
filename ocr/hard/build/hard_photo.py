# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
"""A rough phone photo of a page: steep angle, curled paper, dim uneven light, a hand shadow, shake blur, low resolution.
usage: hard_photo.py src.png dst.jpg"""
import sys
import numpy as np
from PIL import Image, ImageFilter

src, dst = sys.argv[1], sys.argv[2]
rs = np.random.RandomState(11)
page = np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
h, w = page.shape[:2]

# Curl: the paper bends, so text lines wave up and down and squeeze toward one edge.
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
sx = xx + 10 * np.sin(yy / 140.0)
sy = yy + 18 * np.sin(xx / 260.0 + 0.7) + 0.012 * (xx - w / 2) ** 2 / w * 8
sx, sy = np.clip(sx, 0, w - 1).astype(np.int32), np.clip(sy, 0, h - 1).astype(np.int32)
curled = Image.fromarray(page[sy, sx].astype(np.uint8))

# Steep perspective onto a dark desk, the far edge much narrower than the near one.
CW, CH = 1700, 1150
quad = np.array([[260, 140], [1430, 95], [1640, 1060], [60, 1110]], np.float64)
srcq = np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float64)
A, B = [], []
for (x, y), (u, v) in zip(quad, srcq):
    A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    B += [u, v]
co = tuple(np.linalg.solve(np.array(A), np.array(B)))
warped = curled.transform((CW, CH), Image.PERSPECTIVE, co, Image.BICUBIC)
mask = Image.new('L', (w, h), 255).transform((CW, CH), Image.PERSPECTIVE, co, Image.BILINEAR)
desk = Image.new('RGB', (CW, CH), (52, 40, 32))
im = np.asarray(Image.composite(warped, desk, mask)).astype(np.float32)

# Dim, uneven light and the soft shadow of a hand holding the phone.
Y, X = np.mgrid[0:CH, 0:CW].astype(np.float32)
light = 0.62 + 0.30 * (X / CW) - 0.12 * (Y / CH)
light *= 1 - 0.45 * np.exp(-(((X - 420) / 330.0) ** 2 + ((Y - 900) / 260.0) ** 2))
im = im * light[..., None]
im[..., 2] *= 0.88  # warm indoor bulb

out = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
k = np.zeros((5, 5)); k[2, :] = 1 / 5  # sideways hand shake (Pillow kernels stop at 5x5)
out = out.filter(ImageFilter.Kernel((5, 5), k.flatten().tolist(), scale=1)).filter(ImageFilter.GaussianBlur(0.8))
arr = np.asarray(out).astype(np.float32) + rs.normal(0, 7, (CH, CW, 1)) + rs.normal(0, 3, (CH, CW, 3))
Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(dst, quality=40, subsampling=2)
print(dst, CW, CH)
