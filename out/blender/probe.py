"""Profile the wheel: radial height profile per mesh, and close-up renders of the ball track."""
import bpy, sys, math, os
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
glb, out_dir = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
scn = bpy.context.scene

for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    me = o.data
    co = np.array([o.matrix_world @ v.co for v in me.vertices])
    r = np.hypot(co[:, 0], co[:, 1]); z = co[:, 2]
    print("OBJ", o.name, "verts", len(co), "r", r.min().round(4), r.max().round(4), "z", z.min().round(4), z.max().round(4))
    # profile: max z per radius bin
    bins = np.linspace(0, r.max(), 26)
    prof = []
    for a, b in zip(bins[:-1], bins[1:]):
        m = (r >= a) & (r < b)
        if m.any():
            prof.append(f"{a:.3f}:{z[m].min():.3f}-{z[m].max():.3f}({m.sum()})")
    print("PROF", o.name, " ".join(prof))
    # count angular segments (unique angles at outer edge)
    ang = np.degrees(np.arctan2(co[:, 1], co[:, 0]))
    edge = r > r.max() * 0.97
    print("SEG", o.name, len(np.unique(ang[edge].round(1))))

# loose parts in outside mesh (diamonds would be separate islands)
import bmesh
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    seen = set(); islands = []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]; isl = []
        seen.add(v.index)
        while stack:
            x = stack.pop(); isl.append(x.index)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w.index not in seen:
                    seen.add(w.index); stack.append(w)
        islands.append(isl)
    sizes = sorted(len(i) for i in islands)
    print("ISL", o.name, len(islands), sizes[:12], "...", sizes[-3:])

# close-up top render of the track
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scn.collection.objects.link(cam)
cam.location = (0, 0, 1.6); cam.rotation_euler = (0, 0, 0); cam.data.lens = 50
scn.camera = cam
sun = bpy.data.objects.new("S", bpy.data.lights.new("S", "SUN")); sun.data.energy = 4; scn.collection.objects.link(sun)
sun.rotation_euler = (math.radians(30), 0, math.radians(20))
scn.render.engine = "BLENDER_EEVEE_NEXT"; scn.eevee.taa_render_samples = 16
scn.render.resolution_x = scn.render.resolution_y = 1000
scn.render.filepath = os.path.join(out_dir, "probe_top.png")
bpy.ops.render.render(write_still=True)
# low side view for profile
cam.location = (0, -1.9, 0.35); cam.rotation_euler = (math.radians(84), 0, 0)
scn.render.resolution_y = 500
scn.render.filepath = os.path.join(out_dir, "probe_side.png")
bpy.ops.render.render(write_still=True)
print("DONE")
