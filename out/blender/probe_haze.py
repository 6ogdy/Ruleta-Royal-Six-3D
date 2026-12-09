# Runs mahon3.py's scene, then renders the game view with one change, to find the grey veil on the bowl.
# blender -b --factory-startup --python out/blender/probe_haze.py -- <glb> <tex> <out> <variant>
#   variants: nostrip (hide the turret strips), nocoat (no clear coat on the outside), base (as is)
import bpy, sys, os, runpy
args = sys.argv[sys.argv.index("--") + 1:]
var = args[3]
sys.argv = sys.argv[:sys.argv.index("--") + 1] + args[:3] + ["none", "32"]
runpy.run_path(os.path.join(os.path.dirname(__file__), "mahon3.py"), run_name="__main__")
scn = bpy.context.scene
if var == "nostrip":
    for o in bpy.data.objects:
        if o.name.startswith("Strip"): o.hide_render = True
if var == "nocoat":
    m = bpy.data.materials["Mahogany_outside"]; b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    for l in list(b.inputs["Coat Weight"].links): m.node_tree.links.remove(l)
    b.inputs["Coat Weight"].default_value = 0
from mathutils import Vector
c = bpy.data.cameras.new("g"); c.lens = 85; o = bpy.data.objects.new("g", c); o.location = (0, -1.45, 2.7); scn.collection.objects.link(o)
o.rotation_euler = (Vector((0, 0, 0.05)) - o.location).to_track_quat("-Z", "Y").to_euler(); scn.camera = o
scn.render.resolution_x = scn.render.resolution_y = 700
scn.render.filepath = os.path.join(args[2], f"haze_{var}.png"); bpy.ops.render.render(write_still=True); print("done", var)
