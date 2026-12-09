# Side view of the reference (out/ref/gpt26/4_profil.png): wheel width, rim top, body bottom, turret top and
# turret width per height, all as fractions of the wheel's outer radius. py out/ref_profile.py <png>
import sys, numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.float32)
m = a.max(-1) > 45
ys, xs = np.nonzero(m); cx = (xs.min() + xs.max()) / 2; R = (xs.max() - xs.min()) / 2
print('size', a.shape[1], a.shape[0], 'x %d..%d  y %d..%d  R %.1f' % (xs.min(), xs.max(), ys.min(), ys.max(), R))
for y in range(ys.min(), ys.max() + 1, 8):
    row = np.nonzero(m[y])[0]
    if len(row): print('y %4d  (%.3f R above bottom)  half-width %.3f R' % (y, (ys.max() - y) / R, (row.max() - row.min()) / 2 / R))
