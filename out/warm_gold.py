"""Warm and saturate a gold game asset (keeps alpha).
uv run --no-project --with numpy --with pillow python out/warm_gold.py <in.png> <out.png> [r g b] [saturation]
Defaults (cylinder, casino-bright): tint 1.0 0.86 0.55, saturation 1.35."""
import sys
import numpy as np
from PIL import Image
args = sys.argv[3:]
tint = np.array([float(x) for x in args[:3]]) if len(args) >= 3 else np.array([1.0, 0.86, 0.55])
sat = float(args[3]) if len(args) >= 4 else 1.35
a = np.asarray(Image.open(sys.argv[1]).convert("RGBA")).astype(np.float32) / 255
rgb = a[..., :3] * tint
l = (rgb @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
rgb = l + (rgb - l) * sat
a[..., :3] = np.clip(rgb * 1.05, 0, 1)
Image.fromarray((a * 255).astype(np.uint8), "RGBA").save(sys.argv[2], optimize=True)
print("ok", sys.argv[2], "tint", tint.tolist(), "sat", sat)
