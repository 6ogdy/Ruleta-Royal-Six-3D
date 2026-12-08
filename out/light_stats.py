"""Brightness of the wheel area (x 470-1450, y 90-960) in game screenshots.
uv run --no-project --with numpy --with pillow python out/light_stats.py <png>..."""
import sys
import numpy as np
from PIL import Image
for f in sys.argv[1:]:
    a = np.asarray(Image.open(f).convert("RGB").crop((470, 90, 1450, 960))).astype(np.float32) / 255
    # relative luminance (sRGB-ish weights), ignore near-black background
    l = a @ np.array([0.2126, 0.7152, 0.0722])
    m = l > 0.06
    print(f"{f.split('/')[-1]:<22} mean {l[m].mean():.3f}  p50 {np.percentile(l[m],50):.3f}  p95 {np.percentile(l[m],95):.3f}  blown(>0.9) {100*(l>0.9).mean():.2f}%")
