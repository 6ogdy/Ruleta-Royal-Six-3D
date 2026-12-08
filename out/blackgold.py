"""Turn the live screen's maroon background into black with gold, leaving UI colours alone.

uv run --with numpy --with pillow python out/blackgold.py <live.png> <out.png>
Only dark, red-hued pixels change (the maroon backdrop). Gold (hue ~40 deg), the bright
red reel cell, red history numbers and white text stay as they are.
"""
import sys
import numpy as np
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32) / 255
r, g, b = a[..., 0], a[..., 1], a[..., 2]
mx, mn = a.max(-1), a.min(-1)
sat = (mx - mn) / np.maximum(mx, 1e-4)
# red/magenta hue: red channel dominant and green the lowest-ish
redhue = (r > g * 1.25) & (r > b * 1.05) & (g <= b * 1.35 + 0.02)
w = np.clip((0.86 - mx) / 0.10, 0, 1) * np.clip((sat - 0.12) / 0.15, 0, 1) * redhue
# results bar (y>=990): keep the red result numbers, only darken its dark backdrop
w[990:] *= (mx[990:] < 0.5)
# bright red light streak left of the bonus numbers (x<440, y 560-980): nothing red belongs there
#  measured on the capture: streak (125,48,30) and (89,25,19): orange-red, g/r < 0.5
R, G = r[625:980, :440], g[625:980, :440]  # from y=625: below the cylinder bases
w[625:980, :440] = np.maximum(w[625:980, :440], np.clip((0.55 - G / np.maximum(R, 1e-4)) / 0.15, 0, 1) * (R > 0.12))
lum = 0.30 * r + 0.59 * g + 0.11 * b
# warm black, a touch of gold in the brighter parts of the old glow
tone = np.stack([lum * 1.18, lum * 1.0, lum * 0.72], -1) * 0.62
out = a * (1 - w[..., None]) + tone * w[..., None]
# bonus multipliers (x55, x50 ... under the bonus numbers): on the capture they are dark text
# (20,3,4) on maroon (56,7,13), so on black they vanish. Repaint the dark glyph pixels gold.
GOLDC = np.array([0.98, 0.80, 0.36])
for y0, y1 in ((772, 810), (892, 930)):
    lo = lum[y0:y1, 50:420]
    # glyph = clearly darker than the local background (41 px wide running mean)
    c = np.cumsum(np.pad(lo, ((0, 0), (21, 20)), mode='edge'), 1)
    bg = (c[:, 41:] - c[:, :-41]) / 41
    bg = np.concatenate([bg, bg[:, -1:]], 1)[:, :lo.shape[1]]
    k = np.clip((bg - lo - 0.012) / 0.02, 0, 1)
    reg = out[y0:y1, 50:420]
    out[y0:y1, 50:420] = reg * (1 - k[..., None]) + GOLDC * k[..., None]
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst)
print("changed pixels:", int((w > 0.5).sum()), "of", w.size)
