# Colour and grain of the cone, the bowl, the copper rim and the gold lines in one game screenshot of the wheel
# (owner 2026-12-10: bowl wood "fix ca cea din centru", lines "in aceeasi culoare cupru ca si rama").
# py out/wood_match.py <shot.png> -- boxes are for the 908x908 zoom of the game view (centre of the cone ~ (440,450)).
import sys
import numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(float)
def box(name, x0, y0, x1, y1):
    p = a[y0:y1, x0:x1]
    lum = p.mean(2)
    grain = np.abs(np.diff(lum, axis=1)).mean() + np.abs(np.diff(lum, axis=0)).mean()   # pixel-to-pixel change, both axes (the streaks run radially)
    print('%-14s median %s  mean %s  grain %.2f  spread p10-p90 %.0f' % (name, tuple(int(v) for v in np.median(p.reshape(-1, 3), 0)),
          tuple(int(v) for v in p.reshape(-1, 3).mean(0)), grain, np.percentile(lum, 90) - np.percentile(lum, 10)))
box('cone left', 300, 430, 350, 500)
box('cone below', 400, 520, 480, 560)
box('bowl left', 80, 380, 140, 480)
box('bowl right', 760, 380, 820, 470)
box('bowl top', 380, 120, 480, 170)
box('rim left', 18, 420, 40, 480)
box('rim bottom', 400, 790, 480, 810)
# gold lines: the brightest yellowish pixels in a column through the number ring
for col in (445,):
    c = a[180:300, col]
    g = [i + 180 for i, (r, gg, b) in enumerate(c) if r > 110 and gg > 75 and b < 90 and r > gg]
    if g: print('gold rows in column %d: %s colour %s' % (col, g, tuple(int(v) for v in np.median(a[g, col], 0))))
