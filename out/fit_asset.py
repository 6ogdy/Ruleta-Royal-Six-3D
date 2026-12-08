"""Make a generated image a drop-in replacement for a game asset.

uv run --no-project --with numpy --with pillow python out/fit_asset.py <generated.png> <original.png> <out.png> [--window]

1. The generated picture is stretched so its opaque bounding box lands exactly on the
   original's opaque bounding box (same canvas size), so CSS sizes and text positions still fit.
2. --window: wherever the original is transparent inside its own frame (the cylinder's reel
   window), the result is made transparent too, so the spinning reel shows through.
"""
import sys
import numpy as np
from PIL import Image

gen_p, orig_p, out_p = sys.argv[1:4]
window = "--window" in sys.argv
orig = Image.open(orig_p).convert("RGBA")
W, H = orig.size
gen = Image.open(gen_p).convert("RGBA")


def bbox(im, thr=128):
    return im.getchannel("A").point(lambda a: 255 if a > thr else 0).getbbox()


ox0, oy0, ox1, oy1 = bbox(orig)
gx0, gy0, gx1, gy1 = bbox(gen)
piece = gen.crop((gx0, gy0, gx1, gy1)).resize((ox1 - ox0, oy1 - oy0), Image.LANCZOS)
out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
out.alpha_composite(piece, (ox0, oy0))

if window:
    oa = np.asarray(orig)[..., 3]
    a = np.asarray(out).copy()
    inner = np.zeros_like(oa, bool)
    # inside the frame: columns between the frame's inner rails, rows between cap and base
    inner[int(0.15 * H):int(0.95 * H), int(0.22 * W):int(0.78 * W)] = True
    hole = inner & (oa < 20)
    a[..., 3][hole] = 0
    out = Image.fromarray(a)
    print("window pixels forced transparent:", int(hole.sum()))

out.save(out_p, optimize=True)
print(out_p, out.size, "orig bbox", (ox0, oy0, ox1, oy1), "gen bbox", (gx0, gy0, gx1, gy1))
