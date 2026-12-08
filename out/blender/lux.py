"""Luxury wheel variants L1 (guilloche gold, simple crown) and L2 (Art Deco octagon).

blender -b --factory-startup --python lux.py -- <roulette.glb> <out_dir> <L1|L2> [res] [crown.glb]

Same pipeline as render.py (import the original wheel, recolour its own textures by
masking the wood, add parts, render, save .blend) but with finishes taken from the
approved Higgsfield concepts 1 and 2:
  L1: black piano lacquer, champagne-gold guilloche ball track, polished gold bezel,
      8 gold deflectors pointing at the centre, simple gold crown on the turret.
  L2: octagonal black lacquer body with gold edge lines and faceted corner caps,
      radially brushed (sunburst) champagne-gold track, stepped Art Deco gold spindle.
Materials are tuned for the live game's lights (no env map): metal 0.45, no pure black.
"""
import bpy, bmesh, sys, math, os
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index("--") + 1:]
glb, out_dir, variant = args[0], args[1], args[2]
res = int(args[3]) if len(args) > 3 else 1200
crown_glb = args[4] if len(args) > 4 else None
TEX = 2048

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
scn = bpy.context.scene
objs = bpy.data.objects

GOLD = np.array([0.56, 0.33, 0.05])       # champagne gold: warm and saturated, luminance ~0.35 (tuned on game screenshots, out/light_stats.py)
GOLD_DEEP = np.array([0.48, 0.27, 0.02])  # polished gold: kept dark, the bezel ring was the brightest thing on screen (out/blown_map.py)
LACQUER = np.array([0.050, 0.036, 0.024])  # warm brown-black instead of neutral grey-black


def bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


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
    return (r >= g) & (g > b * 1.15) & (sat > 0.35) & (mx > 0.05) & ((g - b) > (r - g) * 0.25)


def polar(n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    c = (n - 1) / 2
    return np.hypot(x - c, y - c) / n, np.arctan2(y - c, x - c)


def guilloche(r, th):
    """Engine-turned pattern: two families of offset circles crossing (barleycorn look)."""
    k = 220.0
    a = np.sin(k * r + 2.2 * np.sin(36 * th))
    b = np.sin(k * r - 2.2 * np.sin(36 * th + 0.5))
    v = 0.5 + 0.25 * (a + b)
    return np.clip(v, 0, 1)


def sunburst(r, th):
    """Radial brushing: fine noise that changes around the circle, constant along the radius."""
    rng = np.random.default_rng(7)
    n = 4096
    line = rng.random(n).astype(np.float32)
    line = np.convolve(line, np.ones(3) / 3, mode="same")
    idx = ((th + math.pi) / (2 * math.pi) * n).astype(int) % n
    return 0.75 + 0.25 * line[idx] + 0.04 * np.sin(r * 900)


def finish(a, mr, m, kind, r, th):
    """Paint region m of base colour a and metal/rough map mr with a finish."""
    if kind == "lacquer":
        a[..., :3][m] = LACQUER
        mr[..., 1][m] = 0.30; mr[..., 2][m] = 0.0
    elif kind == "guilloche":
        v = guilloche(r, th)[m][:, None]
        a[..., :3][m] = GOLD[None, :] * (0.66 + 0.26 * v)  # mean 0.342 vs live 0.307: darker guilloche
        mr[..., 1][m] = 0.34 + 0.2 * (1 - v[:, 0]); mr[..., 2][m] = 0.45
    elif kind == "sunburst":
        v = sunburst(r, th)[m][:, None]
        a[..., :3][m] = GOLD[None, :] * v
        mr[..., 1][m] = 0.38 + 0.1 * (1 - v[:, 0]); mr[..., 2][m] = 0.45


# ---------- recolour the wheel's own textures ----------
mo = bpy.data.materials["outside"]
img_o = bsdf(mo).inputs["Base Color"].links[0].from_node.image
mr_node = next(n for n in mo.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.name.startswith("outside_baseColor 1"))
a = arr(img_o); mr = arr(mr_node.image)
w = wood_mask(a[..., :3]); r, th = polar(TEX)
# bands measured on outside_baseColor.png (out/band_probe.py): track r 0.198-0.248, rim r 0.298-0.385.
# Masking by band, not by wood colour: dark knots in the wood left black streaks on the gold.
seam = np.abs(((th + math.pi / 4) % (math.pi / 2)) - math.pi / 4) * r * TEX < 2.5   # the 4 panel seams
finish(a, mr, (r > 0.298) & (r < 0.385), "lacquer", r, th)                                          # outer rim
finish(a, mr, (r > 0.198) & (r < 0.248) & ~seam, "guilloche" if variant == "L1" else "sunburst", r, th)  # ball track
grey = ~w & (a[..., :3].max(-1) > 0.08) & (r < 0.40)
a[..., :3][grey] *= np.array([0.46, 0.38, 0.28])  # darker and warm                                                        # grey wood ring -> near black
put(img_o, a); put(mr_node.image, mr)
bsdf(mo).inputs["Coat Weight"].default_value = 0.15
bsdf(mo).inputs["Coat Roughness"].default_value = 0.08

mi = bpy.data.materials["Material.001"]
img_i = bsdf(mi).inputs["Base Color"].links[0].from_node.image
a = arr(img_i); w = wood_mask(a[..., :3])
a[..., :3][w] = LACQUER
# deeper red and true black pockets (the source red reads pink under ACES)
red = (a[..., 0] > 0.35) & (a[..., 1] < 0.2) & (a[..., 2] < 0.2)
a[..., :3][red] = np.array([0.58, 0.02, 0.025])  # vivid casino red
put(img_i, a)
bi = bsdf(mi); bi.inputs["Roughness"].default_value = 0.42; bi.inputs["Coat Weight"].default_value = 0.12  # cone glare was the brightest spot

# ---------- helper materials ----------
def mat(name, rgb, metal, rough, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = bsdf(m); b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    return m

POLISHED = mat("PolishedGold", GOLD_DEEP, 0.45, 0.32)
EDGE = mat("EdgeGold", (0.30, 0.165, 0.015), 0.35, 0.55)  # rim bezel / octagon edges: still the brightest pixels at POLISHED, so matte and darker
CHAMP = mat("ChampagneGold", GOLD, 0.45, 0.28)
RUBY = mat("Ruby", (0.45, 0.0, 0.03), 0.0, 0.06, 1.0)
BLACKM = mat("Lacquer", LACQUER, 0.0, 0.3, 0.4)


def add(o, m, smooth=True):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = smooth
    return o


def last():
    return bpy.context.active_object


# ---------- old diamonds out (same rule as render.py) ----------
out_o = objs["geo1_outside_0"]
bm = bmesh.new(); bm.from_mesh(out_o.data); bm.verts.ensure_lookup_table()
M = out_o.matrix_world; seen = set(); kill = []
for v in bm.verts:
    if v.index in seen:
        continue
    st = [v]; cur = []; seen.add(v.index)
    while st:
        x = st.pop(); cur.append(x)
        for e in x.link_edges:
            o2 = e.other_vert(x)
            if o2.index not in seen:
                seen.add(o2.index); st.append(o2)
    if len(cur) <= 60:
        c = sum(((M @ q.co) for q in cur), Vector()) / len(cur)
        if 0.36 < math.hypot(c.x, c.y) < 0.44:
            kill += cur
bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(out_o.data); bm.free()

# 8 faceted gold deflectors, all pointing at the centre (approved earlier)
slope = math.atan2(0.067 - 0.058, 0.02)
for k in range(8):
    ang = math.radians(22.5 + 45 * k); rr = 0.395
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1, radius2=0, depth=1)
    d = add(last(), POLISHED, smooth=False)
    d.location = (rr * math.cos(ang), rr * math.sin(ang), 0.0675)
    d.rotation_euler = (slope, 0, ang - math.pi / 2)
    d.scale = (0.011, 0.028, 0.016)

# ---------- variant shapes ----------
if variant == "L1":
    # slim polished bezel on the rim top edge
    bpy.ops.mesh.primitive_torus_add(major_radius=0.503, minor_radius=0.010, major_segments=160, minor_segments=20, location=(0, 0, 0.140))
    add(last(), EDGE)
    # simple crown replaces the turret
    objs.remove(objs["geo1_turret_0"])
    if crown_glb:
        before = set(objs)
        bpy.ops.import_scene.gltf(filepath=crown_glb)
        parts = [o for o in set(objs) - before if o.type == "MESH"]
        bpy.ops.object.select_all(action="DESELECT")
        for p in parts:
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        if len(parts) > 1:
            bpy.ops.object.join()
        crown = bpy.context.active_object
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        vs = [crown.matrix_world @ v.co for v in crown.data.vertices]
        mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        s = 0.22 / max(mx.x - mn.x, mx.y - mn.y)          # crown 0.22 wide (cone top opening is r=0.046)
        crown.data.transform(Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))))
        crown.data.transform(Matrix.Scale(s, 4))
        crown.location = (0, 0, 0.116)
        crown.name = "Crown"
        # the turret left an open hole at the cone top: close it with a polished gold cap
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.056, depth=0.008, location=(0, 0, 0.118))
        add(last(), BLACKM)  # a gold cap read as a glowing bulb inside the crown
        # keep its generated texture (downsized: 2048 px maps made the GLB 22 MB) and make it read as gold
        for img in {n.image for s2 in crown.material_slots for n in s2.material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}:
            if img.size[0] > 1024:
                img.scale(1024, 1024)
            if img.colorspace_settings.name == "sRGB":  # base colour only: darken the generated gold like GOLD_DEEP
                px = np.empty(img.size[0] * img.size[1] * 4, np.float32); img.pixels.foreach_get(px)
                px = px.reshape(-1, 4); px[:, :3] *= np.array([0.74, 0.56, 0.30]); img.pixels.foreach_set(px.ravel())
            img.pack()
        for slot in crown.material_slots:
            slot.material.use_backface_culling = False  # thin generated shell: glTF doubleSided, else it looks hollow in the game
            b = bsdf(slot.material); b.inputs["Metallic"].default_value = 0.5
            for l in list(b.inputs["Metallic"].links) + list(b.inputs["Roughness"].links):
                slot.material.node_tree.links.remove(l)
            b.inputs["Roughness"].default_value = 0.34

if variant == "L2":
    # octagonal outer body (as S2) with gold edge lines and faceted corner caps
    o = objs["geo1_outside_0"]; M = o.matrix_world; Mi = M.inverted()
    for v in o.data.vertices:
        wv = M @ v.co; rr = math.hypot(wv.x, wv.y)
        if rr < 0.47:
            continue
        t = math.atan2(wv.y, wv.x); phi = (t % (math.pi / 4)) - math.pi / 8
        f = 1 + min(1, (rr - 0.47) / 0.03) * (1 / math.cos(phi) - 1)
        v.co = Mi @ Vector((wv.x * f, wv.y * f, wv.z))
    # measure the real octagon: corner radius of the top and bottom outer edges
    ws = [M @ v.co for v in o.data.vertices]
    def corner_r(zlo, zhi):
        return max(math.hypot(q.x, q.y) for q in ws if zlo <= q.z <= zhi)
    zt = max(q.z for q in ws if math.hypot(q.x, q.y) > 0.49)
    R_top, R_bot = corner_r(zt - 0.006, zt + 1), corner_r(-1, 0.01)
    print("octagon corners", round(R_top, 4), round(R_bot, 4), "top z", round(zt, 4))
    for z, R in ((zt, R_top), (0.004, R_bot)):
        pts = [Vector((R * math.cos(math.radians(45 * k)), R * math.sin(math.radians(45 * k)), z)) for k in range(9)]
        cu = bpy.data.curves.new("edge", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0045; cu.bevel_resolution = 3
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (*p, 1)
        ob = bpy.data.objects.new("GoldEdge", cu); scn.collection.objects.link(ob)
        ob.data.materials.append(EDGE)
        bpy.context.view_layer.objects.active = ob; bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True)
        bpy.ops.object.convert(target="MESH")
    for k in range(8):
        a8 = math.radians(45 * k)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.018, location=(R_top * 0.985 * math.cos(a8), R_top * 0.985 * math.sin(a8), zt + 0.004))
        add(last(), EDGE, smooth=False).scale = (1, 1, 0.7)
    # Art Deco stepped spindle replaces the turret
    objs.remove(objs["geo1_turret_0"])
    prof = [(0.0, 0.116), (0.050, 0.116), (0.050, 0.130), (0.036, 0.130), (0.036, 0.148), (0.024, 0.148),
            (0.024, 0.170), (0.012, 0.176), (0.010, 0.250), (0.020, 0.262), (0.020, 0.270), (0.010, 0.276),
            (0.016, 0.292), (0.0, 0.304)]
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in prof]
    for i in range(len(vs) - 1):
        bm.edges.new((vs[i], vs[i + 1]))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=64, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = bpy.data.meshes.new("spindle"); bm.to_mesh(me); bm.free()
    sp_o = bpy.data.objects.new("Spindle", me); scn.collection.objects.link(sp_o)
    add(sp_o, POLISHED)

# ---------- studio camera and lights (preview only; the game uses its own) ----------
target = bpy.data.objects.new("Target", None); scn.collection.objects.link(target); target.location = (0, 0, 0.12)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scn.collection.objects.link(cam)
cam.data.lens = 50; dist, el = 2.05, math.radians(38)
cam.location = (0, -dist * math.cos(el), 0.12 + dist * math.sin(el))
c = cam.constraints.new("TRACK_TO"); c.target = target; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
scn.camera = cam
for name, loc, e, s, col in (("Key", (0.7, -1.1, 2.0), 300, 1.4, (1, 1, 1)), ("Rim", (-0.5, 1.5, 1.0), 220, 1.2, (1, .85, .6)), ("Fill", (-1.6, -.7, .7), 60, 1.5, (1, .9, .8))):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); l.data.energy, l.data.size, l.data.color = e, s, col
    l.location = loc; l.rotation_euler = (Vector((0, 0, .12)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scn.collection.objects.link(l)
world = bpy.data.worlds.new("W"); scn.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.04, 0.035, 1)
scn.render.engine = "BLENDER_EEVEE_NEXT"; scn.eevee.taa_render_samples = 64
scn.render.resolution_x = scn.render.resolution_y = res; scn.render.film_transparent = True
scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Punchy"
scn.render.filepath = os.path.join(out_dir, f"roulette_{variant}.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, f"roulette_{variant}.blend"))
print("DONE", scn.render.filepath)
