"""Import roulette.glb, recolour it to one palette variant, render a still, save a .blend.

blender -b --factory-startup --python render.py -- <glb> <out_dir> <variant> [res]

The wheel has three meshes (names from the glTF):
  geo1_outside_0  material "outside"       wood rim + grey wood track (+ metal/rough map)
  geo1_inside_0   material "Material.001"  pocket rings + wooden cone
  geo1_turret_0   material "Gold Texture"  centre turret
Wood is found by colour (orange-brown hue), so the grain survives the recolour.
"""
import bpy, sys, math, os
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
glb, out_dir, variant = args[0], args[1], args[2]
res = int(args[3]) if len(args) > 3 else 900
TEX = 2048  # working texture size (sources are 4096)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
scn = bpy.context.scene

GOLD = np.array([0.88, 0.56, 0.15])  # deeper gold: with metal 0.45 the light gold read as cream
BLACK = np.array([0.05, 0.045, 0.04])  # not pure black: under the live lights (no env map) pure black reads as a hole
BURGUNDY = np.array([0.20, 0.010, 0.025])

# per variant: colour for outer wood ring, inner wood ring, wooden cone, turret; metal flags
VARIANTS = {
    "acum": None,
    "A": dict(outer=("lacquer", BLACK), inner=("metal", GOLD), cone=("lacquer", BLACK), turret=GOLD),
    "B": dict(outer=("metal", GOLD), inner=("lacquer", BLACK), cone=("metal", GOLD), turret=GOLD),
    "C": dict(outer=("lacquer", BURGUNDY), inner=("metal", GOLD), cone=("lacquer", BLACK), turret=GOLD),
}
V = VARIANTS[variant]


def arr(img):
    img.scale(TEX, TEX)
    a = np.empty(TEX * TEX * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(TEX, TEX, 4)


def put(img, a):
    img.pixels.foreach_set(a.ravel())
    img.pack()


def wood_mask(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    # orange-brown: red highest, blue lowest, clearly saturated (red pockets have g~b, so excluded)
    return (r >= g) & (g > b * 1.15) & (sat > 0.35) & (mx > 0.05) & ((g - b) > (r - g) * 0.25)


def grain(rgb, m):
    lum = rgb[..., :3] @ np.array([0.3, 0.59, 0.11])
    l = lum[m]
    return np.clip((lum - l.mean()) / (l.std() * 4 + 1e-4) + 1.0, 0.6, 1.4)


def radius(shape):
    y, x = np.mgrid[0:shape[0], 0:shape[1]]
    c = (shape[0] - 1) / 2
    return np.hypot(x - c, y - c) / shape[0]


def recolor(a, m, kind, col, g, mr=None):
    a[..., :3][m] = (col[None, :] * g[m][:, None]) if kind == "lacquer" else (col[None, :] * (0.85 + 0.15 * g[m][:, None]))
    if mr is not None:  # glTF metal/rough: G = roughness, B = metallic
        mr[..., 1][m] = 0.38 if kind == "lacquer" else 0.35
        mr[..., 2][m] = 0.0 if kind == "lacquer" else 0.45  # live scene has no env map: full metal renders dark


def bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def base_img(mat):
    return bsdf(mat).inputs["Base Color"].links[0].from_node.image


if V:
    # outside: outer ring vs inner ring split by distance from texture centre (measured: rings at r~0.30-0.39 and 0.20-0.25)
    mo = bpy.data.materials["outside"]
    im = base_img(mo); a = arr(im)
    mr_node = next(n for n in mo.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.name.startswith("outside_baseColor 1"))
    mr = arr(mr_node.image)
    w = wood_mask(a[..., :3]); g = grain(a, w); r = radius(a.shape)
    recolor(a, w & (r > 0.27), *V["outer"], g, mr)
    recolor(a, w & (r <= 0.27), *V["inner"], g, mr)
    grey = ~w & (a[..., :3].max(-1) > 0.08) & (r < 0.40)
    a[..., :3][grey] *= 0.45  # darker grey track
    put(im, a); put(mr_node.image, mr)
    bsdf(mo).inputs["Coat Weight"].default_value = 0.25

    mi = bpy.data.materials["Material.001"]
    im = base_img(mi); a = arr(im)
    w = wood_mask(a[..., :3]); g = grain(a, w)
    kind, col = V["cone"]
    recolor(a, w, kind, col, g)
    put(im, a)
    b = bsdf(mi)
    if kind == "metal":  # cone is one material with the pockets, so a metal cone needs a mask
        mimg = bpy.data.images.new("cone_metal", TEX, TEX)
        mm = np.zeros((TEX, TEX, 4), np.float32); mm[..., 3] = 1; mm[..., :3][w] = 1
        put(mimg, mm)
        t = mi.node_tree.nodes.new("ShaderNodeTexImage"); t.image = mimg
        t.image.colorspace_settings.name = "Non-Color"
        uv = bsdf(mi).inputs["Base Color"].links[0].from_node.inputs["Vector"]
        if uv.links:
            mi.node_tree.links.new(uv.links[0].from_socket, t.inputs["Vector"])
        mi.node_tree.links.new(t.outputs["Color"], b.inputs["Metallic"])
        b.inputs["Roughness"].default_value = 0.35
    else:
        b.inputs["Roughness"].default_value = 0.38
        b.inputs["Coat Weight"].default_value = 0.3

    mt = bpy.data.materials["Gold Texture"]
    bt = bsdf(mt)
    for l in list(bt.inputs["Base Color"].links):
        mt.node_tree.links.remove(l)
    bt.inputs["Base Color"].default_value = (*V["turret"], 1)
    bt.inputs["Metallic"].default_value = 0.45
    bt.inputs["Roughness"].default_value = 0.32

# ---------------- shape ----------------
# S0 original form, S1 crown turret, S2 octagonal body, S3 jewel rim (gold studs + trim).
# Every shape except "orig" replaces the 8 diamonds: the model's own are uneven
# (radial ones at r=0.40 and 0.0119 high, track ones at r=0.39 and 0.0077 high,
# plus 24 stray loose triangles) and sit at 29.4+45k deg, off-centre between the
# track seams at 0/90/180/270.
shape = args[4] if len(args) > 4 else "orig"
import bmesh

GOLDM = bpy.data.materials.new("GoldMetal"); GOLDM.use_nodes = True
gb = bsdf(GOLDM); gb.inputs["Base Color"].default_value = (*GOLD, 1)
gb.inputs["Metallic"].default_value = 0.45; gb.inputs["Roughness"].default_value = 0.3
RUBY = bpy.data.materials.new("Ruby"); RUBY.use_nodes = True
rb = bsdf(RUBY); rb.inputs["Base Color"].default_value = (0.55, 0.0, 0.03, 1)
rb.inputs["Roughness"].default_value = 0.05; rb.inputs["Coat Weight"].default_value = 1.0
VELVET = bpy.data.materials.new("Velvet"); VELVET.use_nodes = True
vb = bsdf(VELVET); vb.inputs["Base Color"].default_value = (0.16, 0.004, 0.015, 1)
vb.inputs["Roughness"].default_value = 0.85; vb.inputs["Sheen Weight"].default_value = 0.6


def add(obj, mat):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def last():
    return bpy.context.active_object


if shape != "orig":
    # remove the old diamonds and the loose triangles around them
    out_o = bpy.data.objects["geo1_outside_0"]
    bm = bmesh.new(); bm.from_mesh(out_o.data); bm.verts.ensure_lookup_table()
    M = out_o.matrix_world; seen = set(); kill = []
    for v in bm.verts:
        if v.index in seen:
            continue
        st = [v]; cur = []; seen.add(v.index)
        while st:
            x = st.pop(); cur.append(x)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w.index not in seen:
                    seen.add(w.index); st.append(w)
        if len(cur) <= 60:
            c = sum(((M @ q.co) for q in cur), Vector()) / len(cur)
            if 0.36 < math.hypot(c.x, c.y) < 0.44:
                kill += cur
    bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(out_o.data); bm.free()
    print("removed diamond verts", len(kill))

    # 8 new diamonds: same size, same radius, centred between seams (22.5+45k)
    # all pointing at the centre, tilted to the track slope (z 0.058 at r=0.39 -> 0.067 at r=0.41)
    slope = math.atan2(0.067 - 0.058, 0.02)
    for k in range(8):
        a = math.radians(22.5 + 45 * k); r = 0.395
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1, radius2=0, depth=1, location=(0, 0, 0))
        d = add(last(), GOLDM)  # 4-sided cone = pyramid with corners on local x/y -> rhombus
        d.name = f"Diamond{k}"
        d.location = (r * math.cos(a), r * math.sin(a), 0.0675)
        d.rotation_euler = (slope, 0, a - math.pi / 2)  # XYZ: tilt with the track, then turn so local y points outward
        d.scale = (0.011, 0.028, 0.016)  # all 8 identical: long axis (local y) points at the wheel centre
        bpy.context.view_layer.update()
        ya = d.matrix_world.to_3x3().col[1].xy.normalized()
        print("DIAMOND", k, round(math.degrees(a), 1), "radius", round(d.location.xy.length, 4), "axis-vs-centre deg", round(math.degrees(ya.angle(Vector((math.cos(a), math.sin(a))))), 2))

if shape == "S1":
    bpy.data.objects.remove(bpy.data.objects["geo1_turret_0"])
    before = set(bpy.data.objects)
    z0 = 0.121
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.052, depth=0.034, location=(0, 0, z0 + 0.017))
    add(last(), GOLDM)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.05, location=(0, 0, z0 + 0.03))
    cap = add(last(), VELVET); cap.scale = (1, 1, 1.15)
    for k in range(8):
        a = math.radians(45 * k)
        x, y = 0.05 * math.cos(a), 0.05 * math.sin(a)
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.014, radius2=0.0, depth=0.05, location=(x, y, z0 + 0.034 + 0.025))
        add(last(), GOLDM)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.0065, location=(x, y, z0 + 0.034 + 0.052))
        add(last(), GOLDM)
        b = math.radians(45 * k + 22.5)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.0065, location=(0.0525 * math.cos(b), 0.0525 * math.sin(b), z0 + 0.017))
        add(last(), RUBY)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.013, location=(0, 0, z0 + 0.105))
    add(last(), GOLDM)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z0 + 0.128)); c1 = add(last(), GOLDM); c1.scale = (0.006, 0.006, 0.03)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z0 + 0.132)); c2 = add(last(), GOLDM); c2.scale = (0.02, 0.006, 0.006)
    for ob in set(bpy.data.objects) - before:  # crown 1.7x bigger, still standing on the cone top
        ob.location = (ob.location.x * 1.7, ob.location.y * 1.7, z0 + (ob.location.z - z0) * 1.7)
        ob.scale = ob.scale * 1.7

if shape == "S2":
    # octagonal outer body: push the outer rim (r>0.47) out to an octagon around the circle
    o = bpy.data.objects["geo1_outside_0"]; M = o.matrix_world; Mi = M.inverted()
    for v in o.data.vertices:
        w = M @ v.co; r = math.hypot(w.x, w.y)
        if r < 0.47:
            continue
        th = math.atan2(w.y, w.x)
        phi = (th % (math.pi / 4)) - math.pi / 8
        f = 1 + min(1, (r - 0.47) / 0.03) * (1 / math.cos(phi) - 1)
        v.co = Mi @ Vector((w.x * f, w.y * f, w.z))
    # gold studs on the 8 corners
    for k in range(8):
        a = math.radians(45 * k); r = 0.535
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.016, location=(r * math.cos(a), r * math.sin(a), 0.14))
        add(last(), GOLDM)

if shape == "S3":
    # jewel rim: gold trim ring on the outer edge + 37 gold studs, one per pocket, + rubies every 45 deg
    bpy.ops.mesh.primitive_torus_add(major_radius=0.505, minor_radius=0.012, major_segments=128, minor_segments=16, location=(0, 0, 0.138))
    add(last(), GOLDM)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.512, minor_radius=0.008, major_segments=128, minor_segments=12, location=(0, 0, 0.02))
    add(last(), GOLDM)
    for k in range(37):
        a = 2 * math.pi * k / 37
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.0075, location=(0.472 * math.cos(a), 0.472 * math.sin(a), 0.146))
        add(last(), GOLDM)
    for k in range(8):
        a = math.radians(45 * k + 22.5)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.015, location=(0.505 * math.cos(a), 0.505 * math.sin(a), 0.152))
        add(last(), RUBY)

# camera: identical for every variant, looking at the wheel centre from ~38 degrees
target = bpy.data.objects.new("Target", None); scn.collection.objects.link(target)
target.location = (0, 0, 0.12)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scn.collection.objects.link(cam)
cam.data.lens = 50
dist, el = 2.05, math.radians(38)
cam.location = (0, -dist * math.cos(el), 0.12 + dist * math.sin(el))
c = cam.constraints.new("TRACK_TO"); c.target = target; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
scn.camera = cam


def area(name, loc, energy, size, color=(1, 1, 1)):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
    l.data.energy, l.data.size, l.data.color = energy, size, color
    l.location = loc
    l.rotation_euler = (Vector((0, 0, 0.12)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scn.collection.objects.link(l)


area("Key", (0.7, -1.1, 2.0), 300, 1.4)
area("Rim", (-0.5, 1.5, 1.0), 220, 1.2, (1, 0.85, 0.6))
area("Fill", (-1.6, -0.7, 0.7), 60, 1.5, (1, 0.9, 0.8))

world = bpy.data.worlds.new("W"); scn.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.05, 0.04, 0.035, 1); bg.inputs[1].default_value = 0.5

scn.render.engine = "BLENDER_EEVEE_NEXT"
scn.eevee.taa_render_samples = 64
scn.render.resolution_x = scn.render.resolution_y = res
scn.render.film_transparent = True
scn.view_settings.view_transform = "AgX"
scn.view_settings.look = "AgX - Punchy"
tag = variant if shape == "orig" else f"{variant}_{shape}"
scn.render.filepath = os.path.join(out_dir, f"roulette_{tag}.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, f"roulette_{tag}.blend"))
print("DONE", scn.render.filepath)
