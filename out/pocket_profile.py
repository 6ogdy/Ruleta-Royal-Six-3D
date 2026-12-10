# Colour along a ray from the cone centre of inside_albedo.png, through the middle of the pocket tile nearest to `deg`.
# py out/pocket_profile.py out/mahon3/inside_albedo.png [deg]
import sys, math
import numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(int)
h, w, _ = a.shape
cx, cy = 0.4447 * w, (1 - 0.5543) * h          # out/cone_disc.py
deg = float(sys.argv[2]) if len(sys.argv) > 2 else 90
for deg in (deg, deg + 360 / 37 / 2):
    t = math.radians(deg); prev = None; start = 0
    print('angle %.1f' % deg)
    for rp in range(380, 1000, 2):
        x, y = int(cx + rp * math.cos(t)), int(cy - rp * math.sin(t))
        if not (0 <= x < w and 0 <= y < h): break
        r, g, b = a[y, x]
        c = 'red' if r > 120 and g < 60 else 'green' if g > r + 30 else 'wood' if g > 35 and r > g > b else 'dark' if r + g + b < 90 else 'other'
        if c != prev:
            if prev: print('  %-6s r %4d-%4d px (UV %.3f-%.3f)' % (prev, start, rp - 2, start / w, (rp - 2) / w))
            prev, start = c, rp
    print('  %-6s r %4d-... px' % (prev, start))
