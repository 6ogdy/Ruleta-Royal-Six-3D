"""Key geometry of the 2D game assets, as fractions of width/height, to keep new art drop-in.
uv run --no-project --with numpy --with pillow python out/asset_geom.py <png>..."""
import sys
import numpy as np
from PIL import Image
for f in sys.argv[1:]:
    a = np.asarray(Image.open(f).convert("RGBA")).astype(np.float32) / 255
    H, W = a.shape[:2]
    al = a[..., 3] > 0.5
    ys, xs = np.nonzero(al)
    bb = (xs.min() / W, ys.min() / H, xs.max() / W, ys.max() / H)
    rgb = a[..., :3]
    # bright gold plate: high r,g, lower b, bright
    gold = al & (rgb[..., 0] > 0.75) & (rgb[..., 1] > 0.55) & (rgb[..., 2] < 0.55)
    gy, gx = np.nonzero(gold)
    # transparent holes inside the silhouette (cylinder window): rows/cols fully enclosed
    hole = ~al
    mid = hole[:, W // 2]
    runs, start = [], None
    for y in range(H):
        if mid[y] and start is None: start = y
        if not mid[y] and start is not None: runs.append((start / H, y / H)); start = None
    print(f.split('/')[-1], f"{W}x{H}", "alpha bbox", tuple(round(v, 3) for v in bb))
    if len(gx):
        # the plate = the largest gold blob in the lower half
        low = gy > H * 0.55
        if low.any():
            print("   gold in lower half bbox", tuple(round(v, 3) for v in (gx[low].min() / W, gy[low].min() / H, gx[low].max() / W, gy[low].max() / H)))
    print("   transparent runs down the centre column", [(round(s, 3), round(e, 3)) for s, e in runs][:6])
