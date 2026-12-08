"""Open a saved variant .blend and render it straight from above (to check symmetry)."""
import bpy, sys, os
out = sys.argv[sys.argv.index("--") + 1]
scn = bpy.context.scene
cam = scn.camera
cam.constraints.clear()
cam.location = (0, 0, 2.2); cam.rotation_euler = (0, 0, 0)
scn.render.resolution_x = scn.render.resolution_y = 900
scn.render.filepath = out
bpy.ops.render.render(write_still=True)
print("DONE", out)
