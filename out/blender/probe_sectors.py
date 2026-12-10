# Where the number tiles start and end, against the frets, on the live inside mesh (M4 pockets were half a pocket off).
# blender -b --factory-startup --python out/blender/probe_sectors.py -- <abs roulette.glb> <abs inside_albedo.png>
import bpy, sys, math
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
from mathutils import Vector
glb, alb = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
ins = next(o for o in bpy.data.objects if "inside" in o.name); out = next(o for o in bpy.data.objects if "outside" in o.name)
me = ins.data; M = ins.matrix_world
vs = [M @ v.co for v in me.vertices]; polys = [list(p.vertices) for p in me.polygons]
bvh = BVHTree.FromPolygons(vs, polys)
R_out = max(math.hypot(*(out.matrix_world @ v.co).xy) for v in out.data.vertices)
uvd = me.uv_layers[0].data
im = bpy.data.images.load(alb); W, H = im.size; px = im.pixels[:]
def colour_at(r, t, top=1.0):
    loc, nrm, fi, d = bvh.ray_cast(Vector((r * math.cos(t), r * math.sin(t), top)), Vector((0, 0, -1)))
    if fi is None: return "-", None
    p = me.polygons[fi]; w = poly_3d_calc([vs[i] for i in p.vertices], loc)
    u = sum(wi * uvd[li].uv.x for wi, li in zip(w, p.loop_indices)); v = sum(wi * uvd[li].uv.y for wi, li in zip(w, p.loop_indices))
    i = (min(H - 1, int(v * H)) * W + min(W - 1, int(u * W))) * 4; r_, g_ = px[i], px[i + 1]
    return ("R" if r_ > 0.45 and g_ < 0.25 else "G" if g_ > r_ + 0.15 else "B"), loc.z
# fret angles: the tallest faces in the pocket band
step = 2 * math.pi / 37
hs = []
for k in range(3600):
    t = 2 * math.pi * k / 3600
    loc, nrm, fi, d = bvh.ray_cast(Vector((0.46 * R_out * math.cos(t), 0.46 * R_out * math.sin(t), 1)), Vector((0, 0, -1)))
    hs.append(loc.z if loc else -1)
zmax = max(hs); fret = [k / 10 for k, z in enumerate(hs) if z > zmax - 0.3 * (zmax - min(hs))]
print("R_out %.4f, fret samples near (deg):" % R_out, [round(a, 1) for a in fret[:40]])
for rr in (0.46, 0.58):
    seq = []; prev = None
    for k in range(3600):
        c, z = colour_at(rr * R_out, 2 * math.pi * k / 3600)
        if c != prev: seq.append((k / 10, c)); prev = c
    print("r %.2f R: colour changes (deg, colour):" % rr, [(round(a, 1), c) for a, c in seq[:24]])
# radial sweep through the middle of a red sector: where the number tile starts (owner: gap between pockets and numbers)
t = math.radians(9.7)
prev = None
for k in range(300):
    rr = 0.36 + k * 0.001
    c, z = colour_at(rr * R_out, t)
    if c != prev: print("radial r %.3f R: %s z %.5f" % (rr, c, z if z is not None else -1)); prev = c
