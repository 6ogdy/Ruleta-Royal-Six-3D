# Faces of the live inside between the cone and the number ring, by face-centre radius: count, height, how steep,
# how many are frets (POCKET_3D rule) and whether POCKET_3D colours them (0.40-0.515 R_out). M4 showed a dark gap
# between the pockets and the numbers and dark slivers beside the frets (owner 2026-12-10).
# blender -b --factory-startup --python out/blender/probe_pocket_faces.py -- <abs roulette.glb>
import bpy, sys, math
glb = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
ins = next(o for o in bpy.data.objects if "inside" in o.name); out = next(o for o in bpy.data.objects if "outside" in o.name)
me = ins.data; uvd = me.uv_layers[0].data
R_out = max(math.hypot(*v.co.xy) for v in out.data.vertices) * out.matrix_world.to_scale()[0] / ins.matrix_world.to_scale()[0]
fretv = set()
for poly in me.polygons:
    for li in poly.loop_indices:
        u, v = uvd[li].uv
        if math.hypot(u - 0.5, v - 0.5) > 0.437 and math.hypot(*me.vertices[me.loops[li].vertex_index].co.xy) / R_out < 0.70: fretv.add(me.loops[li].vertex_index)
rows = {}
for p in me.polygons:
    rn = math.hypot(p.center.x, p.center.y) / R_out
    if not 0.36 <= rn <= 0.68: continue
    b = round(rn * 200) / 200
    fr = all(me.loops[li].vertex_index in fretv for li in p.loop_indices)
    part = any(me.loops[li].vertex_index in fretv for li in p.loop_indices) and not fr
    r = rows.setdefault(b, [0, 0, 0, 0, 9, -9])
    r[0] += 1; r[1] += fr; r[2] += part; r[3] += abs(p.normal.z) < 0.5
    r[4] = min(r[4], p.center.z); r[5] = max(r[5], p.center.z)
print("R_out (inside object units) %.5f" % R_out)
print("r/R   faces fret partly-fret steep  z-range  coloured-by-POCKET_3D")
for b in sorted(rows):
    n, fr, part, st, z0, z1 = rows[b]
    print("%.3f %5d %4d %5d %5d  %.5f-%.5f  %s" % (b, n, fr, part, st, z0, z1, "yes" if 0.40 <= b <= 0.515 else ""))
