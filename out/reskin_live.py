"""M4: the live wheel (docs/img/roulette.glb) in the v2 colours, nothing but the textures changed.

IT, 2026-12-10: the ball is replayed from a simulation made on the live wheel, so its dimensions, the 8 deflector
pins and every collision surface must stay. This script swaps only the image bytes inside the live GLB (like
out/cupru.py): meshes, accessors and nodes are untouched; with bake=<dir> the three materials (same names and
order) become emissive like M2's, otherwise they stay too. It fails unless every mesh accessor (positions,
normals, UVs, indices) is byte-identical to the live file.

python3 out/reskin_live.py docs/img/roulette.glb out/mahon3 docs/img/variante/M4.glb [bake=out/v2l] [key=value ...]
  out/mahon3 holds inside_albedo.png / inside_cu.png (out/mahon3_tex.py, made for the live inside UVs).
Images in the live file: 0 inside base colour, 1 outside normal (kept), 2 outside base colour,
3 outside metallic-roughness (G roughness, B metallic), 4 turret base colour.
"""
import sys, json, struct, io
import numpy as np
from PIL import Image

src, texdir, dst = sys.argv[1], sys.argv[2], sys.argv[3]
P = dict(lip_r=0.93, cu_val=1.0, wood_val=1.0, pin_r_in=0.335, pin_r_out=1.0, exposure=0.5, turret_gain=1.4)
BAKE = None
for kv in sys.argv[4:]:
    k, v = kv.split('=')
    if k == 'bake': BAKE = v; continue
    P[k] = float(v)
# bake=<dir>: the v2 look baked by out/blender/mahon3.py with SHAPE=live onto the live UVs (bake_inside/outside/
# turret.png). Materials then work as on M2 (out/mahon3.mjs): base colour black, no specular, the bake as emissive
# texture with KHR_materials_emissive_strength, a live clear coat on the spinning inside. Materials are not geometry:
# the game never reads them (no material name or property in RouletteApp-*.js), the meshes stay byte-identical.

# albedo under the game's own lights (directional 8, ACES): darker than the colours they must read as
# (v2 in the game: red (153,0,5), green (0,114,23), lip (162,95,52)); first try at (150,8,12) read pinkish red
RED, BLACK, GREEN = (112, 4, 8), (16, 12, 11), (0, 82, 20)
CU_DARK, CU, CU_HI = np.array([62, 22, 8.]), np.array([150, 66, 30.]), np.array([206, 118, 66.])
WOOD = [np.array(c, float) for c in ((34, 9, 3), (78, 26, 9), (128, 52, 22))]   # dark, mid, light mahogany


def read_glb(path):
    b = open(path, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + jl])
    bl = struct.unpack('<I', b[20 + jl:24 + jl])[0]
    return j, b[28 + jl:28 + jl + bl]


def write_glb(path, j, binb):
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * ((4 - len(js) % 4) % 4)
    binb += b'\0' * ((4 - len(binb) % 4) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binb))
    out += struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(binb), b'BIN\0') + binb
    open(path, 'wb').write(out)


def view_bytes(j, binb, bv):
    v = j['bufferViews'][bv]; o = v.get('byteOffset', 0)
    return binb[o:o + v['byteLength']]


def img_of(j, binb, i):
    return Image.open(io.BytesIO(view_bytes(j, binb, j['images'][i]['bufferView'])))


def uv_grid(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = (x + 0.5) / w, (y + 0.5) / h
    return np.hypot(u - 0.5, v - 0.5) * 2, np.arctan2(v - 0.5, u - 0.5)


def copper(lum, rng):
    """copper ramp driven by a 0..1 luminance (keeps the brushed detail of the live steel)"""
    t = np.clip(lum, 0, 1)[..., None]
    lo = CU_DARK + (CU - CU_DARK) * np.clip(t / 0.6, 0, 1)
    hi = CU + (CU_HI - CU) * np.clip((t - 0.6) / 0.4, 0, 1)
    return np.where(t < 0.6, lo, hi) * P['cu_val'] * (0.96 + 0.08 * rng)[..., None]


def mahogany(r, a, rng):
    """seamless lathe-turned mahogany in polar UV: fine rings wobbling with angle (no seams, no planks)"""
    wob = 0.004 * np.sin(a * 3 + r * 40) + 0.002 * np.sin(a * 11 - r * 90)
    f = np.sin((r + wob) * 2 * np.pi * 70) * 0.5 + 0.5
    f = 0.42 + 0.22 * (f ** 1.6) + 0.12 * rng      # low contrast: lacquered mahogany, no zebra (the owner refused it on M1)
    t = f[..., None]
    col = np.where(t < 0.55, WOOD[0] + (WOOD[1] - WOOD[0]) * (t / 0.55), WOOD[1] + (WOOD[2] - WOOD[1]) * ((t - 0.55) / 0.45))
    return col * P['wood_val']


def hsv(a):
    a = a / 255.0
    mx, mn = a.max(-1), a.min(-1); d = mx - mn
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.where(mx == r, ((g - b) / np.maximum(d, 1e-6)) % 6, np.where(mx == g, (b - r) / np.maximum(d, 1e-6) + 2, (r - g) / np.maximum(d, 1e-6) + 4)) * 60
    return h, s, mx


def png(arr, mode='RGB'):
    bio = io.BytesIO(); Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode).save(bio, 'PNG', optimize=True); return bio.getvalue()


j, binb = read_glb(src)
names = [im.get('name') for im in j['images']]
assert names == ['inside_baseColor edit3', 'outside_normal', 'outside_baseColor', 'outside_baseColor 1', 'turret_baseColor'], names
rs = np.random.default_rng(7)
new = {}

# ---- 0: inside. Live-UV albedo from out/mahon3_tex.py (pockets and number tiles red / black / green in the colour of
# the number, sunburst cone), copper where inside_cu.png marks the frets and rings.
ia = Image.open(f'{texdir}/inside_albedo.png').convert('RGB')
ic = Image.open(f'{texdir}/inside_cu.png').convert('L')
W0, H0 = img_of(j, binb, 0).size
ia = np.asarray(ia.resize((W0, H0), Image.LANCZOS)).astype(float)
ic = np.asarray(ic.resize((W0, H0), Image.BILINEAR)).astype(float)[..., None] / 255
h, s, v = hsv(ia)
red = (s > 0.6) & ((h < 15) | (h > 340)) & (v > 0.35)
green = (s > 0.5) & (h > 90) & (h < 170)
ia[red] = RED
ia[green] = GREEN
rng0 = np.full((H0, W0), 0.5, np.float32)          # no per-pixel noise: it blew the PNGs up to 60 MB
cu0 = copper(np.full((H0, W0), 0.62), rng0)
new[0] = png(ia * (1 - ic) + cu0 * ic)

# ---- 2 and 3: outside. Classes from the live base colour: wood (orange-brown) -> mahogany, steel (grey) and the
# outer rim band -> copper, pins (UVs outside the disc and in the centre, where the normal map draws the diamonds) -> copper.
ob = img_of(j, binb, 2).convert('RGB'); W2, H2 = ob.size
r, a = uv_grid(W2, H2)
# The live outside UV is polar but not a top view (measured on the mesh, UV radius -> part): 0.36-0.48 bowl,
# 0.48-0.56 track wall, 0.56-0.64 rim's inner face, 0.64-0.72 flat rim top, 0.72-0.76 rolled edge, 0.76-1.0 side
# wall; below 0.36 and beyond 1.0 the 8 pins. Bands, not pixel classes: the live planks' 4 cross lines disappear.
pins = (r < P['pin_r_in']) | (r > P['pin_r_out'])
lip = (r >= 0.56) & (r < 0.76) & ~pins
wood = ~pins & ~lip
rng2 = (0.5 + 0.5 * np.sin(a * 7 + r * 31) * np.sin(r * 57)).astype(np.float32)   # smooth figure, compresses well
# copper lip: brighter on the flat top, a soft roll-off on both faces (a top-lit bevel read)
lum = np.interp(r, [0.56, 0.62, 0.66, 0.70, 0.72, 0.76], [0.3, 0.55, 0.72, 0.72, 0.5, 0.3])
out2 = mahogany(r, a, rng2)
out2 = out2 * np.interp(r, [0.36, 0.40, 0.48, 0.56, 0.76, 1.0], [0.75, 1.0, 1.0, 0.85, 0.8, 0.6])[..., None]   # bowl foot and side darker
out2 = np.where(lip[..., None], copper(lum, rng2), out2)
out2 = np.where(pins[..., None], copper(np.full_like(r, 0.7), rng2), out2)
new[2] = png(out2)
mr = np.zeros((H2, W2, 3))
mr[..., 0] = 255
metal = lip | pins
mr[..., 1] = np.where(metal, 0.30, 0.38) * 255                                 # roughness: lacquered wood, satin copper
mr[..., 2] = np.where(metal, 0.5, 0.0) * 255                                   # metallic: the game has no env map, keep some diffuse
new[3] = png(mr)
# ---- 1: outside normal map: flat everywhere but on the pins (the live map carries the planks' 4 cross grooves,
# which showed through the new wood); the pins keep their facets
nm = img_of(j, binb, 1).convert('RGB'); W1, H1 = nm.size
n1 = np.asarray(nm).astype(float); r1, _ = uv_grid(W1, H1)
keep = (r1 < P['pin_r_in']) | (r1 > P['pin_r_out'])
n1 = np.where(keep[..., None], n1, np.array([128, 128, 255.]))
bio = io.BytesIO(); Image.fromarray(n1.astype(np.uint8)).save(bio, 'JPEG', quality=92); new[1] = bio.getvalue()
print('outside bands: wood %.2f lip %.2f pins %.2f' % (wood.mean(), lip.mean(), pins.mean()))

# ---- 4: turret: copper from the live gold's luminance
t4 = img_of(j, binb, 4).convert('RGBA'); W4, H4 = t4.size
t = np.asarray(t4).astype(float)
_, _, v4 = hsv(t[..., :3])
c4 = copper(v4 / max(np.percentile(v4, 98), 1e-3) * 0.85, np.full((H4, W4), 0.5, np.float32))
new[4] = png(np.dstack([c4, t[..., 3]]), 'RGBA')

if BAKE:
    tiny = io.BytesIO(); Image.new('RGB', (4, 4), (128, 128, 255)).save(tiny, 'JPEG'); tiny_n = tiny.getvalue()
    tiny = io.BytesIO(); Image.new('RGB', (4, 4), (255, 255, 0)).save(tiny, 'PNG'); tiny_mr = tiny.getvalue()
    new = {0: open(f'{BAKE}/bake_inside.png', 'rb').read(), 1: tiny_n, 2: open(f'{BAKE}/bake_outside.png', 'rb').read(),
           3: tiny_mr, 4: open(f'{BAKE}/bake_turret.png', 'rb').read()}      # 1 and 3 no longer used: tiny stand-ins
    SMAX = 4.0                                                                    # the bake PNGs hold radiance / SMAX
    def baked(m, tex, gain=1.0, coat=False):
        m.pop('normalTexture', None)
        m['pbrMetallicRoughness'] = {'baseColorFactor': [0, 0, 0, 1], 'metallicFactor': 0, 'roughnessFactor': 1}
        m['emissiveTexture'] = {'index': tex}; m['emissiveFactor'] = [1, 1, 1]
        ext = {'KHR_materials_emissive_strength': {'emissiveStrength': SMAX * P['exposure'] * gain},
               'KHR_materials_specular': {'specularFactor': 0}}
        if coat: ext['KHR_materials_clearcoat'] = {'clearcoatFactor': 1.0, 'clearcoatRoughnessFactor': 0.08}
        m['extensions'] = ext
    mats = j['materials']                                                         # same three materials, same order and names
    baked(mats[0], 0, coat=True); baked(mats[1], 2); baked(mats[2], 4, P['turret_gain'])
    j['extensionsUsed'] = sorted(set(j.get('extensionsUsed', [])) | {'KHR_materials_emissive_strength', 'KHR_materials_specular', 'KHR_materials_clearcoat'})

# ---- rebuild the BIN: geometry views copied byte for byte, the images replaced
views = j['bufferViews']; img_views = {j['images'][i]['bufferView']: i for i in new}
out = bytearray(); old_geo = {}
for k, bv in enumerate(views):
    data = new[img_views[k]] if k in img_views else view_bytes(j, binb, k)
    if k not in img_views: old_geo[k] = data
    while len(out) % 4: out.append(0)
    bv['byteOffset'] = len(out); bv['byteLength'] = len(data); out += data
for i in new: j['images'][i]['mimeType'] = 'image/jpeg' if i == 1 else 'image/png'   # 1 stays JPEG as in the live file
j['buffers'][0]['byteLength'] = len(out)
write_glb(dst, j, bytes(out))

# ---- check: every mesh accessor byte-identical to the live file, JSON identical apart from image views
lj, lb = read_glb(src); nj, nb = read_glb(dst)
bad = []
for m, lm in zip(nj['meshes'], lj['meshes']):
    for p, lp in zip(m['primitives'], lm['primitives']):
        if p != lp: bad.append(f'{m["name"]}: primitive JSON differs')
        for acc in list(p['attributes'].values()) + [p['indices']]:
            if nj['accessors'][acc] != lj['accessors'][acc]: bad.append(f'accessor {acc} JSON differs')
            if view_bytes(nj, nb, nj['accessors'][acc]['bufferView']) != view_bytes(lj, lb, lj['accessors'][acc]['bufferView']):
                bad.append(f'accessor {acc} bytes differ')
for key in ('nodes', 'meshes', 'accessors', 'textures', 'samplers', 'scenes') + (() if BAKE else ('materials',)):
    if nj.get(key) != lj.get(key): bad.append(f'{key} differ')
if [m['name'] for m in nj['materials']] != [m['name'] for m in lj['materials']]: bad.append('material names or order differ')
if bad:
    print('CHECK FAILED:', *bad, sep='\n  '); sys.exit(1)
print('check passed: nodes, meshes, accessors identical' + ('' if BAKE else ', materials identical') +
      '; every mesh accessor byte-identical to', src)
print('written', dst, len(open(dst, 'rb').read()), 'bytes')
