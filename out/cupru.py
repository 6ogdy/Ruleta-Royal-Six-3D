# Recolours the baked emissive textures of M1.glb to the reference: gold -> polished copper,
# bowl wood a little browner. Swaps only the image bytes inside the GLB (no other change).
# python cupru.py <in.glb> <out.glb> [params as key=value]
import sys, json, struct, io
import numpy as np
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
P = dict(cu_hue=20.0, cu_sat=0.78, cu_val=1.0, wood_shift=6.0, wood_sat=0.95, wood_val=1.0)
for kv in sys.argv[3:]:
    k, v = kv.split('='); P[k] = float(v)

def rgb2hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(-1); mn = a.min(-1); d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rm = m & (mx == r); gm = m & (mx == g) & ~rm; bm = m & ~rm & ~gm
    h[rm] = ((g - b)[rm] / d[rm]) % 6
    h[gm] = (b - r)[gm] / d[gm] + 2
    h[bm] = (r - g)[bm] / d[bm] + 4
    h = h * 60
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    return h, s, mx

def hsv2rgb(h, s, v):
    h = (h % 360) / 60; i = np.floor(h); f = h - i
    p = v * (1 - s); q = v * (1 - s * f); t = v * (1 - s * (1 - f))
    i = i.astype(int) % 6
    out = np.zeros(h.shape + (3,))
    for k, (R, G, B) in enumerate([(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]):
        m = i == k
        out[m] = np.stack([R[m], G[m], B[m]], -1)
    return out

def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def recolour(img, wood=True, frets=False):
    a = np.asarray(img.convert('RGB')).astype(np.float64) / 255
    h, s, v = rgb2hsv(a)
    # metal: gold hues 26..70, any lightness; weight fades in/out so edges do not band
    wm = smooth(h, 24, 30) * (1 - smooth(h, 64, 72)) * smooth(s, 0.12, 0.25)
    h2 = h * (1 - wm) + P['cu_hue'] * wm
    # copper keeps the gold's lightness; near-white highlights stay pale (saturation follows the gold's own)
    s2 = s * (1 - wm) + np.clip(s * P['cu_sat'] / 0.85, 0, 1) * wm
    v2 = v * (1 - wm) + np.clip(v ** P.get('cu_gamma', 1.0) * P['cu_val'], 0, 1) * wm
    if frets and P.get('fret_val', 1.0) != 1.0:
        # pocket frets: UV islands outside the inside's disc (HANDOFF: rr > 1790 of 4096); the reference has thin dark separators
        H, W = v.shape; yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot(xx - W / 2, yy - H / 2) / (W / 2)
        fm = (rr > 1790 / 2048) * wm
        v2 = v2 * (1 - fm) + v2 * P['fret_val'] * fm
    if wood:
        # wood: deep red hues 340..24 that are dark (pocket red is bright and lives in the inside texture)
        hh = np.where(h > 300, h - 360, h)
        ww = (1 - smooth(hh, 20, 26)) * smooth(hh, -25, -15) * (1 - smooth(v, 0.55, 0.7)) * (1 - wm)
        h2 = np.where(ww > 0, (hh + P['wood_shift'] * ww) % 360, h2)
        s2 = s2 * (1 - ww) + s * P['wood_sat'] * ww
        v2 = v2 * (1 - ww) + v * P['wood_val'] * ww
    out = hsv2rgb(h2, np.clip(s2, 0, 1), np.clip(v2, 0, 1))
    if wood and P.get('glints', 0) > 0:
        out = glints(out)
    return Image.fromarray((out * 255 + 0.5).clip(0, 255).astype(np.uint8))

def glints(out):
    # lamp reflections like the reference's top view: N short streaks along the lip and softer ones on
    # the outer bowl. The outside never spins and the camera is fixed, so they can be baked.
    h, w = out.shape[:2]; c, R = 1023.5 * w / 2048, 936.5 * w / 2048
    yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot(xx - c, yy - c) / R; th = np.arctan2(yy - c, xx - c)
    N = int(P['glints']); step = 2 * np.pi / N
    d = (th - P.get('g_off', 0.1)) % step; d = np.minimum(d, step - d)          # angular distance to nearest glint
    def band(r0, rw, aw, gain, col):
        g = np.exp(-((r - r0) / rw) ** 2) * np.exp(-(d / aw) ** 2) * gain
        return g[..., None] * np.array(col)[None, None, :]
    add = band(P.get('g_lip', 0.635), 0.012, 0.035, P.get('g_lipgain', 0.9), (1.0, 0.86, 0.74))
    add += band(P.get('g_bowl', 0.565), 0.018, 0.05, P.get('g_bowlgain', 0.35), (0.85, 0.5, 0.38))
    return 1 - (1 - out) * (1 - np.clip(add, 0, 1))                                # screen blend

b = open(src, 'rb').read()
jl = struct.unpack('<I', b[12:16])[0]
J = json.loads(b[20:20 + jl])
bin0 = 20 + jl + 8
binlen = struct.unpack('<I', b[20 + jl:24 + jl])[0]
BIN = b[bin0:bin0 + binlen]

views = [BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in J['bufferViews']]
mats = {m['name']: m for m in J['materials']}
tex_of = {}
for name, m in mats.items():
    t = m.get('emissiveTexture')
    if t: tex_of[name] = J['textures'][t['index']]['source']
print('materials -> image', tex_of)
for name, img_i in tex_of.items():
    bv = J['images'][img_i]['bufferView']
    im = Image.open(io.BytesIO(views[bv]))
    im2 = recolour(im, wood=(name == 'outside'), frets=(name == 'inside'))
    buf = io.BytesIO(); im2.save(buf, 'PNG', optimize=False, compress_level=6)
    views[bv] = buf.getvalue()
    im2.convert('RGB').resize((600, 600)).save(dst + f'.{name}.prev.png')

# rebuild the binary chunk, 4-byte aligned
nb = bytearray()
for i, v in enumerate(J['bufferViews']):
    while len(nb) % 4: nb.append(0)
    v['byteOffset'] = len(nb); v['byteLength'] = len(views[i]); nb += views[i]
while len(nb) % 4: nb.append(0)
J['buffers'][0]['byteLength'] = len(nb)
js = json.dumps(J, separators=(',', ':')).encode()
while len(js) % 4: js += b' '
out = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + 8 + len(nb)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(nb)) + b'BIN\x00' + bytes(nb)
open(dst, 'wb').write(out)
print('written', dst, len(out), P)
