# Radial profile of the live wheel parts (file x100 baked in): per radius bin, min/max height.
# blender -b --factory-startup --python out/blender/probe_profile.py -- <roulette.glb>
import bpy, sys, math
from mathutils import Matrix
glb = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
for o in bpy.data.objects:
    if o.type == "MESH":
        print("OBJ", o.name, "world scale", [round(x, 4) for x in o.matrix_world.to_scale()])
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        R = max(math.hypot(v.x, v.y) for v in vs)
        print("  rmax %.4f zmin %.4f zmax %.4f nverts %d" % (R, min(v.z for v in vs), max(v.z for v in vs), len(vs)))
        bins = {}
        for v in vs:
            b = round(math.hypot(v.x, v.y) / R, 2); lo, hi = bins.get(b, (9, -9)); bins[b] = (min(lo, v.z), max(hi, v.z))
        for b in sorted(bins): print("  r/R %.2f  r %.4f  z %.4f .. %.4f" % (b, b * R, *bins[b]))
