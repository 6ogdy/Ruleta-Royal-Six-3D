# Recolours the original wheel textures (docs/img/roulette.glb) to the client's reference:
# deep glossy mahogany wood, polished copper rim, dark mahogany ball track.
import sys, numpy as np
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]

def grad(t, stops):
    t = np.clip(t, 0, 1); xs = [s[0] for s in stops]
    return np.stack([np.interp(t, xs, [s[1][c] for s in stops]) for c in range(3)], -1)

MAHOG = [(0, (22, 6, 4)), (0.45, (66, 18, 10)), (0.8, (104, 34, 18)), (1, (140, 58, 32))]
COPPER = [(0, (92, 44, 22)), (0.5, (176, 98, 56)), (1, (236, 170, 120))]

def load(n): return np.asarray(Image.open(f'{src}/{n}').convert('RGB')).astype(np.float32)
def classify(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    warm = (r > g + 8) & (g > b) & (r > 40)
    red = (r > 120) & (g < 40)            # pocket red: keep
    gold = warm & ~red & (g > r * 0.58) & (r > 110)
    wood = warm & ~red & ~gold
    grey = ~warm & ~red & (np.abs(r - g) < 10)
    return red, gold, wood, grey

def wood_tone(a, lo, hi):
    return grad((a[..., 0] - lo) / (hi - lo), MAHOG)

# inside: pockets ring + cone
a = load('0.png'); red, gold, wood, grey = classify(a); o = a.copy()
o[wood] = wood_tone(a, 50, 125)[wood]
o[red] = np.array([200, 16, 22], np.float32)
Image.fromarray(o.clip(0, 255).astype(np.uint8)).save(f'{dst}/inside.jpg', quality=90)

# outside: rims, ball track, copper band
a = load('2.png'); red, gold, wood, grey = classify(a); o = a.copy()
h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; rn = np.hypot(xx - w / 2, yy - h / 2) / (w / 2)
band = ((rn > 0.695) & (rn < 0.785)) | ((rn > 0.598) & (rn < 0.648))   # outer rounded lip and inner lip of the rim
wood = (wood | gold) & ~band; grey = grey & ~band; gold = band
o[wood] = wood_tone(a, 50, 125)[wood]
o[gold] = grad(0.55 + (a[..., :3].mean(-1) - 60) / 400, COPPER)[gold]
L = a[..., 0] / 255.0
o[grey] = grad(L * 1.6, [(0, (14, 5, 4)), (0.5, (60, 20, 12)), (1, (96, 36, 22))])[grey]   # grey wood track -> dark mahogany
Image.fromarray(o.clip(0, 255).astype(np.uint8)).save(f'{dst}/outside.jpg', quality=90)

# outside metallic-roughness (G = roughness, B = metallic): lacquered wood glossy, copper metallic
mr = np.zeros_like(a); mr[..., 1] = 0.28 * 255; mr[..., 2] = 0
mr[gold, 1] = 0.25 * 255; mr[gold, 2] = 0.55 * 255
Image.fromarray(mr.astype(np.uint8)).save(f'{dst}/outside_mr.png')
for n, m in [('gold', gold), ('wood', wood), ('grey', grey)]:
    Image.fromarray((m * 255).astype(np.uint8)).resize((512, 512)).save(f'{dst}/mask_{n}.png')
print('ok', gold.mean(), wood.mean(), grey.mean())

# cone: radial sunburst veneer (16 book-matched wedges) as on the reference wheel
inside = np.asarray(Image.open(f'{dst}/inside.jpg')).astype(np.float32)
CX, CY, R, N = 1832.5, 1825.0, 964.0, 16
h, w = inside.shape[:2]
y0, y1, x0, x1 = int(CY - R), int(CY + R) + 1, int(CX - R), int(CX + R) + 1
yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
dx, dy = xx - CX, yy - CY; rr = np.hypot(dx, dy); th = np.arctan2(dy, dx) % (2 * np.pi)
W = 2 * np.pi / N; k = np.floor(th / W); phi = th - k * W - W / 2
across = rr * np.sin(phi) * np.where(k % 2 == 0, 1, -1); along = rr * np.cos(phi)
off = ((k * 137) % 600) - 300
sx = np.clip(CX + across * 1.3 + off, 0, w - 1).astype(int); sy = np.clip(CY + along * 0.18 - 90, 0, h - 1).astype(int)
sun = inside[sy, sx]
seam = np.clip(np.abs(phi) * rr - (W / 2 * rr - 2.5), 0, 2.5) / 2.5            # 0..1 at the wedge edge
sun = sun * (1 - 0.55 * seam[..., None])
m = rr < R - 2
reg = inside[y0:y1, x0:x1]; reg[m] = sun[m]
Image.fromarray(inside.clip(0, 255).astype(np.uint8)).save(f'{dst}/inside.jpg', quality=90)
Image.fromarray(inside.clip(0, 255).astype(np.uint8)).resize((600, 600)).save(f'{dst}/prev_inside.png')
print('sunburst ok')

# turret: baked polished-copper look (the game has no environment map, so a plain metal reads flat)
U, V = 512, 1024
u = np.linspace(0, 1, U)[None, :]; v = np.linspace(0, 1, V)[:, None]
side = 0.5 + 0.5 * np.cos(2 * np.pi * (u - 0.12))                       # one bright side, like a key light
side = side ** 3.2 + 0.35 * np.clip(np.cos(2 * np.pi * (u - 0.62)), 0, 1) ** 4   # small rim light opposite
bands = 0.5 + 0.5 * np.sin(v * np.pi * 26) ** 2                           # soft bands along the profile
t = np.clip(0.12 + 0.88 * side * (0.55 + 0.45 * bands), 0, 1)
cop = grad(t, [(0, (34, 10, 4)), (0.3, (110, 42, 18)), (0.7, (208, 116, 68)), (0.92, (250, 186, 140)), (1, (255, 226, 196))])
Image.fromarray(cop.astype(np.uint8)).save(f'{dst}/turret.jpg', quality=92)
print('turret ok')
