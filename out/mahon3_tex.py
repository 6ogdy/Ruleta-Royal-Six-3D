# Albedo and copper masks for the Blender mahogany wheel (out/blender/mahon3.py), at 2048 px,
# drawn on the live wheel's own UV layout (docs/img/roulette.glb images 0.png and 2.png).
# py out/mahon3_tex.py out/tex_orig out/mahon3
# Outputs: inside_albedo.png, inside_cu.png, outside_albedo.png, outside_cu.png (sRGB / grey masks).
import sys, os, numpy as np
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
N = 2048

def grad(t, stops):
    t = np.clip(t, 0, 1); xs = [s[0] for s in stops]
    return np.stack([np.interp(t, xs, [s[1][c] for s in stops]) for c in range(3)], -1)

# mahogany albedo (sRGB): dark figure to light figure, red-brown, almost no blue
WOOD = [(0, (28, 15, 10)), (0.45, (72, 42, 32)), (0.8, (126, 80, 60)), (1, (165, 115, 95))]   # cone: brighter and browner than the track's albedo, because the cone is baked without the lacquer's reflections; in the game both should read the same wood       # cone: orange-brown, reference (71,15,2) in game light
OUTWOOD = [(0, (16, 5, 2)), (0.45, (42, 14, 5)), (0.8, (78, 30, 11)), (1, (112, 50, 20))]   # rim and track: darker, strong figure (reference (45,17,8))
def load(n): return np.asarray(Image.open(f'{src}/{n}').convert('RGB').resize((N, N), Image.LANCZOS)).astype(np.float32)
def save(a, n): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f'{dst}/{n}')
def ring(r, r0, r1, soft): return np.clip((r - r0) / soft, 0, 1) * np.clip((r1 - r) / soft, 0, 1)
def grain(a, lo=50, hi=125, k=0.75): return 0.5 + ((a[..., 0] - lo) / (hi - lo) - 0.5) * k

# ---------------- inside: lacquer, tiles, sunburst cone, copper rings and frets ----------------
a = load('0.png'); s = N / 4096
CX, CY = 1832.5 * s, 1825.0 * s                     # ring centre (out/ring_probe.py, at 4096)
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
rr = np.hypot(xx - CX, yy - CY) / s; th = np.degrees(np.arctan2(yy - CY, xx - CX)) % 360   # rr in 4096-px units
red = (a[..., 0] > 120) & (a[..., 1] < 40); green = (a[..., 1] > 90) & (a[..., 0] < 60)
o = np.empty_like(a); o[:] = (22, 9, 6)                                  # brown-black lacquer between the rings
tiles = ((rr > 1020) & (rr < 1280)) | ((rr > 1510) & (rr < 1740))
o[tiles] = (12, 10, 10); o[tiles & red] = (168, 10, 16); o[tiles & green] = (8, 104, 40)
R, K = 964.0, 32                                                        # cone radius, sunburst wedges
wood = grad(grain(a), WOOD)
W = 360.0 / K; k = np.floor(th / W); phi = np.radians(th - k * W - W / 2)
across = rr * np.sin(phi) * np.where(k % 2 == 0, 1, -1); along = rr * np.cos(phi)
off = ((k * 137) % 600) - 300
sx = np.clip((1832.5 + across * 1.6 + off) * s, 0, N - 1).astype(int); sy = np.clip((1825 + along * 0.14 - 90) * s, 0, N - 1).astype(int)
sun = wood[sy, sx] * np.where(k % 2 == 0, 1.12, 0.82)[..., None]                 # alternate light and dark wedges, as on the reference
sun = sun * (1 - 0.35 * (np.clip(np.abs(phi) * rr - (np.radians(W) / 2 * rr - 3), 0, 3) / 3))[..., None]
cone = rr < R; o[cone] = sun[cone]
# POCKET_FILL=1 (M4, owner 2026-12-10 "negrul din buzunare"): the lacquer band 1292-1500 between the pocket tiles and
# the number ring lies on the pockets' back half in the game, so red pockets read half black. It takes the colour of
# the pocket tile at the same angle (sampled at 1150), the copper line at 1276-1292 goes, the frets run to 1500.
FILL = os.environ.get("POCKET_FILL") == "1"
P1 = 1500 if FILL else 1292
if FILL:
    t = np.radians(th); px = np.clip((CX + 1150 * s * np.cos(t)), 0, N - 1).astype(int); py = np.clip((CY + 1150 * s * np.sin(t)), 0, N - 1).astype(int)
    band = (rr >= 1280) & (rr < 1500); o[band] = o[py, px][band]
cu = np.zeros((N, N), np.float32)
for r0, r1 in [(958, 990), (1012, 1028)] + ([] if FILL else [(1276, 1292)]) + [(1500, 1514), (1738, 1760)]:
    cu = np.maximum(cu, ring(rr, r0, r1, 3))
step = 360 / 37; d = ((th - 3.0 + step / 2) % step) - step / 2         # tile edges at 3.0 + k*step degrees
cu = np.maximum(cu, np.clip(1.5 - np.abs(np.radians(d)) * rr / 7, 0, 1) * ring(rr, 1012, P1, 3))
cu[rr > 1790] = 1                                                      # UV islands of the pocket frets (out/blender/probe5.py): polished copper
save(o, 'inside_albedo.png'); save(np.repeat(cu[..., None] * 255, 3, -1), 'inside_cu.png')
print('inside ok')

# ---------------- outside: all mahogany, copper lip and two thin copper lines ----------------
a = load('2.png')
rn = np.hypot(xx - N / 2, yy - N / 2) / (N / 2)
g = grain(a, k=0.7)
lo_, hi_ = np.percentile(g, [10, 90]); g = np.clip(g, lo_, hi_)       # cut the source's scratches (bright) and seam lines (dark): the reference track is clean lacquer
lum = a.mean(-1); greyish = np.abs(a[..., 0] - a[..., 2]) < 14
g = np.where(greyish, 0.5 + (lum - lum[greyish].mean()) / 120, g)      # the grey track keeps its own grain
side = rn > 0.785                                                     # side wall: the source has no wood here, borrow the track's grain
ang = np.arctan2(yy - N / 2, xx - N / 2); r2 = 0.47 + (rn - 0.785) * 0.55
bx = np.clip(N / 2 + r2 * np.cos(ang) * N / 2, 0, N - 1).astype(int); by = np.clip(N / 2 + r2 * np.sin(ang) * N / 2, 0, N - 1).astype(int)
g[side] = g[by, bx][side]
o = grad(g, OUTWOOD)
diam = (rn < 0.40) | (rn > 1.0)                                         # UVs of the deflector diamonds only
o[diam] = (46, 12, 5)
cu = np.zeros((N, N), np.float32)
# the outer copper band goes over the top of the side wall, as on the reference; no line at 0.430-0.446 (it ran past the diamond tips)
for r0, r1 in [(0.70, 0.84), (0.615, 0.633)]:       # outer lip: 0.70-0.735 is the part seen from above (from 0.735 or 0.765 it vanished); polished in out/blender/mahon3.py
    cu = np.maximum(cu, ring(rn, r0, r1, 0.002))
save(o, 'outside_albedo.png'); save(np.repeat(cu[..., None] * 255, 3, -1), 'outside_cu.png')
print('outside ok')
