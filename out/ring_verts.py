# Heights of the live inside's vertices between the pocket wall and the inside's edge, in radius bins (glTF units,
# y up; radius as a fraction of the outside's radius). Shows the number ring's two face rings (owner: "2 chestii
# intr-o casuta"). py out/ring_verts.py docs/img/roulette.glb
import sys, json, struct
import numpy as np
b = open(sys.argv[1], 'rb').read()
n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bin0 = 20 + n + 8
def acc(i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
    k = {'VEC3': 3, 'VEC2': 2}[a['type']]; o = bin0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
    assert v.get('byteStride', 4 * k) == 4 * k, 'interleaved'
    return np.frombuffer(b, np.float32, a['count'] * k, o).reshape(-1, k)
mesh = {m['name']: m for m in j['meshes']}
P = acc(mesh['geo1_inside_0']['primitives'][0]['attributes']['POSITION'])
Ro = np.abs(acc(mesh['geo1_outside_0']['primitives'][0]['attributes']['POSITION'])[:, [0, 2]]).max()
r = np.hypot(P[:, 0], P[:, 2]) / Ro; y = P[:, 1] / Ro
print('outside R %.6f; inside verts %d' % (Ro, len(P)))
for lo in np.arange(0.50, 0.66, 0.005):
    s = (r >= lo) & (r < lo + 0.005)
    if s.any():
        ys = np.unique(np.round(y[s], 4))
        print('r %.3f-%.3f: %4d verts, y/R values %s' % (lo, lo + 0.005, s.sum(), ys[:8]))
