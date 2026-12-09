# Orientation of each deflector diamond (faces whose UV is in the centre disc or outside the wheel disc),
# by principal axis of its vertices in XY, relative to the radial direction. Works on any outside GLB.
import bpy, bmesh, sys, math
glb = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = next(x for x in bpy.data.objects if x.name.startswith("geo1_outside"))
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); uvl = bm.loops.layers.uv[0]
slots = {}
for f in bm.faces:
    u = sum(l[uvl].uv.x for l in f.loops) / len(f.loops); v = sum(l[uvl].uv.y for l in f.loops) / len(f.loops)
    r = math.hypot(u - 0.5, v - 0.5) / 0.5
    if r < 0.40 or r > 1.0:
        c = f.calc_center_median(); a = math.degrees(math.atan2(c.y, c.x))
        slots.setdefault(round((a - 29.7) / 45) % 8, set()).update(f.verts)
for k in sorted(slots):
    ps = [v.co for v in slots[k]]; n = len(ps)
    cx = sum(p.x for p in ps) / n; cy = sum(p.y for p in ps) / n
    sxx = sum((p.x - cx) ** 2 for p in ps); syy = sum((p.y - cy) ** 2 for p in ps); sxy = sum((p.x - cx) * (p.y - cy) for p in ps)
    ax = 0.5 * math.atan2(2 * sxy, sxx - syy)                  # principal axis
    rad = math.atan2(cy, cx)
    rel = math.degrees((ax - rad + math.pi / 2) % math.pi - math.pi / 2)
    print("slot %d ang %.1f r %.4f pca_rel_to_radial %.1f verts %d" % (k, math.degrees(rad) % 360, math.hypot(cx, cy), rel, n))
