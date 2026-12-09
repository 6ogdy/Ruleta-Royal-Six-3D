# Mean RGB of small patches in several images: py out/patch_rgb.py x y half img1 [img2 ...]
import sys, numpy as np
from PIL import Image
x, y, h = map(int, sys.argv[1:4])
for f in sys.argv[4:]:
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
    print(f, a[y - h:y + h, x - h:x + h].reshape(-1, 3).mean(0).round(0))
