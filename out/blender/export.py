"""Open a variant .blend and export the wheel as one .glb the live game can load.

The live game (RouletteApp chunk) only reads three nodes by name:
geo1_inside_0 (spins), geo1_outside_0 (fixed), geo1_turret_0 (fixed).
So every added part is joined into one of them: parts near the centre (crown)
become the turret, everything else (diamonds, studs, trim) joins the outside.
"""
import bpy, sys
from mathutils import Vector

out = sys.argv[sys.argv.index("--") + 1]
objs = bpy.data.objects
extras = [o for o in objs if o.type == "MESH" and not o.name.startswith("geo1_")]
def reach(o):  # how far from the wheel axis the part's geometry goes (origin alone can sit at 0,0)
    return max(((o.matrix_world @ v.co).xy.length for v in o.data.vertices), default=0)


centre = [o for o in extras if reach(o) < 0.12]
ring = [o for o in extras if o not in centre]


def join(into, parts):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    into.select_set(True)
    bpy.context.view_layer.objects.active = into
    bpy.ops.object.join()


if ring:
    join(objs["geo1_outside_0"], ring)
if centre:
    if "geo1_turret_0" in objs:
        join(objs["geo1_turret_0"], centre)
    else:  # S1: the crown replaces the turret, so the crown becomes geo1_turret_0
        head = centre[0]
        if len(centre) > 1:
            join(head, centre[1:])
        mw = head.matrix_world.copy()
        head.parent = objs["geo1"]
        head.matrix_world = mw
        head.name = head.data.name = "geo1_turret_0"

# The live code clones each node and then overwrites its scale/position, so every
# geo1_* node must have an identity local transform: bake it into the mesh.
from mathutils import Matrix
for n in ("geo1_inside_0", "geo1_outside_0", "geo1_turret_0"):
    o = objs[n]
    if o.matrix_basis != Matrix.Identity(4):
        o.data.transform(o.matrix_basis)
        o.matrix_basis = Matrix.Identity(4)
        print("baked transform of", n)

names = sorted(o.name for o in objs if o.type == "MESH")
assert names == ["geo1_inside_0", "geo1_outside_0", "geo1_turret_0"], names
bpy.ops.object.select_all(action="DESELECT")
for o in objs:
    o.select_set(o.type == "MESH" or o.name == "geo1")
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_image_format="AUTO")
print("DONE", out, names)
