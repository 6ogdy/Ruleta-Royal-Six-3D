# Centre and radius of the cone's wood disc in inside_albedo.png (UV units, v up as in Blender).
# py out/cone_disc.py out/mahon3/inside_albedo.png
import sys
import numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
wood = (g > 35) & (r > g) & (g > b) & (r - g < 70)          # brown veneer, not red/black/green tiles, not the dark ground
ys, xs = np.nonzero(wood)
h, w = wood.shape
cx, cy = xs.mean(), ys.mean()
rad = np.sqrt(wood.sum() / np.pi)
print('pixels %d, centre px (%.1f, %.1f), radius px %.1f' % (wood.sum(), cx, cy, rad))
print('UV centre (%.4f, %.4f), UV radius %.4f' % (cx / w, 1 - cy / h, rad / w))
