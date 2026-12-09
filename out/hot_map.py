# Where the image burns: marks pixels with min channel > T (near white) in cyan over a darkened copy,
# and prints how many fall in each zone by distance from the wheel centre.
# py out/hot_map.py <screenshot> <out.png> [T]
import sys, numpy as np
from PIL import Image
im = Image.open(sys.argv[1]).convert('RGB').crop((450, 70, 1450, 980)); T = int(sys.argv[3]) if len(sys.argv) > 3 else 215
a = np.asarray(im).astype(np.int32); hot = a.min(-1) > T
o = (a * 0.45).astype(np.uint8); o[hot] = (0, 255, 255)
Image.fromarray(o).save(sys.argv[2])
h, w = hot.shape; yy, xx = np.mgrid[0:h, 0:w]; cx, cy = 500, 450      # wheel centre in the crop (approx.)
r = np.hypot((xx - cx) / 490, (yy - cy) / 440)
for name, lo, hi in [('turela', 0, 0.12), ('con', 0.12, 0.4), ('buzunare+numere', 0.4, 0.62), ('pista', 0.62, 0.9), ('buza exterioara', 0.9, 1.1)]:
    m = (r >= lo) & (r < hi); print(f'{name:16s} pixeli arsi {int(hot[m].sum()):6d}  din {int(m.sum())}  ({100 * hot[m].mean():.2f}%)')
