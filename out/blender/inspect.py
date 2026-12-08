import bpy, sys, math
from mathutils import Vector

glb = sys.argv[sys.argv.index("--") + 1]
out = sys.argv[sys.argv.index("--") + 2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)

mins = Vector((1e9,) * 3); maxs = Vector((-1e9,) * 3)
for o in bpy.data.objects:
    if o.type == "MESH":
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mins = Vector(map(min, mins, w)); maxs = Vector(map(max, maxs, w))
        print("MESH", o.name, len(o.data.vertices), [s.material.name for s in o.material_slots if s.material])
for m in bpy.data.materials:
    if m.use_nodes:
        print("MAT", m.name, [n.type + ":" + n.name for n in m.node_tree.nodes])
print("BBOX", tuple(round(v, 4) for v in mins), tuple(round(v, 4) for v in maxs))
for img in bpy.data.images:
    print("IMG", img.name, img.size[:])
