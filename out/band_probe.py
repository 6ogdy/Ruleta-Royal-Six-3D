import sys
import numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert("RGB").resize((1024, 1024))).astype(np.float32) / 255
r, g, b = a[..., 0], a[..., 1], a[..., 2]
mx, mn = a.max(-1), a.min(-1)
sat = (mx - mn) / np.maximum(mx, 1e-4)
wood = (r >= g) & (g > b * 1.15) & (sat > 0.35) & (mx > 0.05)
y, x = np.mgrid[0:1024, 0:1024]
c = 511.5
rad = np.hypot(x - c, y - c) / 1024
for lo in np.arange(0.15, 0.42, 0.01):
    m = (rad >= lo) & (rad < lo + 0.01)
    print(f"r {lo:.2f}  wood {wood[m].mean():.2f}  lum {a[m].mean():.2f}")
