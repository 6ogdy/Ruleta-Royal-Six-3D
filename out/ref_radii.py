# Radii of the reference top view (out/ref/gpt26/1_sus.png) as fractions of the wheel's outer radius.
# Wheel disc = pixels brighter than the background; then mean colour per radius ring.
import sys, numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.float32)
m = a.max(-1) > 45
ys, xs = np.nonzero(m)
cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2; R = ((xs.max() - xs.min()) + (ys.max() - ys.min())) / 4
print('centre %.1f %.1f  R %.1f  bbox w %d h %d' % (cx, cy, R, xs.max() - xs.min(), ys.max() - ys.min()))
h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; rr = np.hypot(xx - cx, yy - cy) / R
red = (a[..., 0] > 130) & (a[..., 1] < 60) & (a[..., 2] < 60)
dark = a.max(-1) < 35
green = (a[..., 1] > 100) & (a[..., 0] < 80)
cu = (a[..., 0] > 170) & (a[..., 1] > 100)      # bright metal
for i in range(0, 101):
    r0 = i / 100; k = (rr >= r0) & (rr < r0 + 0.01)
    c = a[k].mean(0)
    print('%.2f  rgb %3d %3d %3d  red %.2f dark %.2f green %.2f metal %.2f' % (r0, *c, red[k].mean(), dark[k].mean(), green[k].mean(), cu[k].mean()))
