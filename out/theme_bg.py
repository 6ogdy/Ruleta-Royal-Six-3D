"""Recolour the game's own background image from maroon to black with gold (gold lines kept).

uv run --no-project --with numpy --with pillow python out/theme_bg.py <in.png> <out.png>
"""
import sys
import numpy as np
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src)
mode = im.mode
a = np.asarray(im.convert("RGBA")).astype(np.float32) / 255
rgb, alpha = a[..., :3], a[..., 3:]
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
mx, mn = rgb.max(-1), rgb.min(-1)
sat = (mx - mn) / np.maximum(mx, 1e-4)
# maroon/red/orange-red: green clearly below red (gold has g/r ~0.7+, so it is kept)
w = np.clip((0.58 - g / np.maximum(r, 1e-4)) / 0.15, 0, 1) * np.clip((sat - 0.15) / 0.15, 0, 1)
lum = rgb @ np.array([0.30, 0.59, 0.11])
tone = np.stack([lum * 1.18, lum * 1.0, lum * 0.72], -1) * 0.62
out = rgb * (1 - w[..., None]) + tone * w[..., None]
res = np.concatenate([out, alpha], -1)
Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8), "RGBA").convert(mode if mode in ("RGB", "RGBA") else "RGBA").save(dst)
print("recoloured share:", round(float((w > 0.5).mean()), 3))
