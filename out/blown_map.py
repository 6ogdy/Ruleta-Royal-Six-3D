"""Paint the brightest pixels (luminance > 0.75) red on top of a dimmed copy, to see where they are."""
import sys
import numpy as np
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
a = np.asarray(Image.open(src).convert("RGB").crop((470, 90, 1450, 960))).astype(np.float32) / 255
l = a @ np.array([0.2126, 0.7152, 0.0722])
out = a * 0.35
out[l > 0.75] = [1, 0, 0]
Image.fromarray((out * 255).astype(np.uint8)).save(dst)
ys, xs = np.nonzero(l > 0.75)
print("bright px:", len(xs))
