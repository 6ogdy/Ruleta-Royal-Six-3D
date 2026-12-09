"""Mahogany and copper wheel after the client's reference, rebuilt in Blender (variant M1).

blender -b --factory-startup --python out/blender/mahon3.py -- <roulette.glb> <tex_dir> <out_dir> [preview|bake] [samples]

Keeps the live wheel's inside and outside meshes untouched (the ball replay, the pockets and the
number text are placed on them), builds a new polished copper turret after
out/ref/gpt26/5_turela.png, gives everything real materials (lacquered mahogany with a clear coat,
polished copper, red and black lacquer) and lights them like the reference: warm ceiling spots.
preview: renders two views (game camera and three-quarter) to <out_dir>.
bake:    bakes the full lighting of each part into <out_dir>/bake_<part>.exr (the game has no
         environment map, so the look travels as an emissive texture), saves turret.glb and the .blend.
Units: the file's parent node scales x100; it is baked in (outer radius 0.51 m), turret.glb goes back to file units.
"""
import bpy, bmesh, sys, math, os
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index("--") + 1:]
glb, tex, out = args[0], args[1], args[2]
mode = args[3] if len(args) > 3 else "preview"
samples = int(args[4]) if len(args) > 4 else 64
os.makedirs(out, exist_ok=True)
S = 100.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
scn = bpy.context.scene
objs = bpy.data.objects
for o in objs:                       # the file's parent node geo1 carries scale 100: bake it into the meshes
    if o.type == "MESH":
        mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = Matrix.Identity(4)
for o in list(objs):
    if o.type != "MESH": bpy.data.objects.remove(o)
inside, outside = objs["geo1_inside_0"], objs["geo1_outside_0"]

# the live number ring faces point down (the game draws both sides); turn them up so Cycles bakes their front.
# Only for the bake: the GLB keeps the game's own inside mesh.
bm = bmesh.new(); bm.from_mesh(inside.data)
bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < -0.5]); bm.to_mesh(inside.data); bm.free()

# ---------------- deflector diamonds: 8 identical ones, every 45 degrees, long axis exactly radial ----------------
# The live wheel has 4 lying across the track and 4 along it (out/blender/probe_diam.py). Keep one of the radial
# ones (they fit the track slope), turn it exactly radial, and copy it into all 8 slots.
# Diamond faces are the ones whose UVs fall outside the wheel disc (UV radius < 0.40 or > 1.0).
REMOVE_DIAMONDS = True
def diamonds():
    bm = bmesh.new(); bm.from_mesh(outside.data); uvl = bm.loops.layers.uv[0]
    def uvr(f):
        u = sum(l[uvl].uv.x for l in f.loops) / len(f.loops); v = sum(l[uvl].uv.y for l in f.loops) / len(f.loops)
        return math.hypot(u - 0.5, v - 0.5) / 0.5
    A0 = 29.7                                                   # first slot angle (degrees), measured
    slots = {k: [] for k in range(8)}
    for f in bm.faces:
        r = uvr(f)
        if r < 0.40 or r > 1.0:
            c = f.calc_center_median(); a = math.degrees(math.atan2(c.y, c.x))
            slots[round((a - A0) / 45) % 8].append(f)
    allf = [f for fs in slots.values() for f in fs]
    if REMOVE_DIAMONDS:                                                        # owner: no deflectors at all, as on the reference
        before = sum(1 for e in bm.edges if e.is_boundary)
        bmesh.ops.delete(bm, geom=allf, context="FACES")
        holes = [e for e in bm.edges if e.is_boundary]
        print("diamonds removed; boundary edges before", before, "after", len(holes))
        bm.normal_update(); bm.to_mesh(outside.data); bm.free(); outside.data.update(); return
    sp = bmesh.ops.split(bm, geom=allf, use_only_faces=True)["geom"]          # the diamonds share vertices with the track: cut them loose first
    newf = set(g for g in sp if isinstance(g, bmesh.types.BMFace))
    for k in slots:                                                            # split replaces the faces: re-collect them by slot
        slots[k] = []
    for f in newf:
        c = f.calc_center_median(); a = math.degrees(math.atan2(c.y, c.x)); slots[round((a - A0) / 45) % 8].append(f)
    def centre(fs):
        vs = {v for f in fs for v in f.verts}; return sum((v.co for v in vs), Vector()) / len(vs), vs
    def axis(vs):                                               # principal axis in XY (the farthest-pair axis was 8.5 degrees off)
        ps = [v.co for v in vs]; n = len(ps); cx = sum(p.x for p in ps) / n; cy = sum(p.y for p in ps) / n
        sxx = sum((p.x - cx) ** 2 for p in ps); syy = sum((p.y - cy) ** 2 for p in ps); sxy = sum((p.x - cx) * (p.y - cy) for p in ps)
        return 0.5 * math.atan2(2 * sxy, sxx - syy)
    src = 1                                                     # slot at 74.7 degrees: radial type
    c, vs = centre(slots[src]); rel = (axis(vs) - math.atan2(c.y, c.x)) % math.pi
    if rel > math.pi / 2: rel -= math.pi
    bmesh.ops.rotate(bm, verts=list(vs), cent=c, matrix=Matrix.Rotation(-rel, 3, "Z"))   # exactly radial
    print("diamond faces per slot", [len(slots[k]) for k in range(8)])
    print("diamond source slot", src, "turned by %.2f deg" % -math.degrees(rel))
    # UVs: each diamond gets its own cell in a 3x3 grid inside the UV centre disc, which nothing else uses
    # (moving islands onto the old diamonds' spots put them over track texels and the bake painted a dark block there)
    us = [l[uvl].uv.copy() for f in slots[src] for l in f.loops]
    lo = Vector((min(u.x for u in us), min(u.y for u in us))); hi = Vector((max(u.x for u in us), max(u.y for u in us)))
    CELL = 0.085; sc = (CELL * 0.9) / max(hi.x - lo.x, hi.y - lo.y); mid = (lo + hi) / 2
    cells = [Vector((0.5 + dx * CELL, 0.5 + dy * CELL)) for dy in (-1, 0, 1) for dx in (-1, 0, 1)][:8]
    for k in range(8):
        if k != src: bmesh.ops.delete(bm, geom=slots[k], context="FACES")
    copies = {src: slots[src]}
    for k in range(8):
        if k == src: continue
        new = bmesh.ops.duplicate(bm, geom=slots[src])["geom"]
        nv = [g for g in new if isinstance(g, bmesh.types.BMVert)]; copies[k] = [g for g in new if isinstance(g, bmesh.types.BMFace)]
        bmesh.ops.rotate(bm, verts=nv, cent=Vector(), matrix=Matrix.Rotation(math.radians(45 * (k - src)), 3, "Z"))
    for k, fs in copies.items():
        for f in fs:
            for l in f.loops: l[uvl].uv = (l[uvl].uv - mid) * sc + cells[k]
    bm.normal_update(); bm.to_mesh(outside.data); bm.free()
    outside.data.update()
diamonds()

# ---------------- proportions of the reference top view (out/ref_radii.py on 1_sus.png, outer radius = 1) ----------------
# reference: number ring and its copper edge end at 0.73, wood bowl 0.74-0.90, rim 0.91-0.99. Live wheel: inside ends at 0.653.
# The ball replay is fixed in world units (out/ball_phases.py: track 0.842, pocket 0.487 of the rim radius), so only
# the inside grows (x and y, heights kept: the pocket at 0.487 stays inside the pocket band 0.46-0.58) and the bowl
# between it and the ball track (r < KEEP) is squeezed; the track, the wall and the rim do not move.
RING = 0.73; KEEP = 0.80
def rmax(o): return max(math.hypot(v.co.x, v.co.y) for v in o.data.vertices)
R_out, R_in = rmax(outside), rmax(inside)
F = RING * R_out / R_in
inside.data.transform(Matrix.Diagonal((F, F, 1, 1)))
print("inside scaled x%.4f: ring ends at %.4f of the rim" % (F, rmax(inside) / R_out))

# ---------------- outside: new lathe after the reference (4_profil, 6_sectiune), owner 2026-12-10 ----------------
# Reference structure: one thick metal lip (flat top, rounded outer bulge that overhangs), a thin metal band under it,
# a convex wood side wall rounded at the bottom, a recessed wood plinth (0.885 R), and inside one glossy concave wood bowl
# that runs from the number ring straight into the lip's inner metal face (no ledge, no ring at the track wall).
# Heights from 4_profil (lip at 0.37-0.39 R above the floor). The ball (replayed, out/ball_phases.py) rolls with its centre
# at r 0.842 R, height 0.184 world (0.0943 here), radius 0.025 world (0.0128): the bowl keeps >= 0.0128 from that centre.
# (r, z, metal) in units of R_out for r and metres (x100 file units) for z; listed from the inner edge outwards.
z_in = max(v.co.z for v in inside.data.vertices if math.hypot(v.co.x, v.co.y) > 0.99 * R_in * F)   # inside's rim height
# Shallow, as on the reference (owner: "pare foarte adanca"): the lip top sits at 0.135, just over the ball's top (0.107);
# with it at 0.200 the bowl wall was 0.154 deep. The body keeps the reference height (0.37 R = 0.19) by going below 0:
# the game places the wheel by its node, not by its bounds (out/wheel_bounds.mjs: bottom stays at y -0.0019, scale 195.084).
PROF = [(RING, z_in, 0), (0.760, 0.0490, 0), (0.790, 0.0530, 0), (0.815, 0.0580, 0), (0.835, 0.0650, 0), (0.851, 0.0730, 0),
        (0.862, 0.0820, 0), (0.870, 0.0920, 0), (0.876, 0.1030, 0), (0.882, 0.1120, 0), (0.888, 0.1200, 1),
        (0.895, 0.1290, 1), (0.905, 0.1340, 1), (0.920, 0.1350, 1), (0.970, 0.1350, 1), (0.986, 0.1325, 1),
        (0.997, 0.1270, 1), (1.000, 0.1210, 1), (0.996, 0.1150, 1), (0.987, 0.1120, 1),                       # lip, rolled under
        (0.987, 0.1095, 1), (0.990, 0.1090, 1), (0.990, 0.1035, 1), (0.984, 0.1030, 0),                       # thin band
        (0.976, 0.1010, 0), (0.976, 0.0600, 0), (0.974, 0.0200, 0), (0.968, -0.0050, 0), (0.955, -0.0220, 0),   # convex side
        (0.935, -0.0310, 0), (0.912, -0.0350, 0), (0.885, -0.0360, 0), (0.885, -0.0600, 0), (0.780, -0.0600, 0)]  # plinth, floor
bc = (0.842 * R_out, 0.0943)
gap = min(math.dist(bc, (a * R_out, b)) for a, b, _ in PROF)
print("ball clearance %.4f (ball radius 0.0128)" % gap)
bpy.data.objects.remove(outside)
me = bpy.data.meshes.new("geo1_outside_0"); outside = bpy.data.objects.new("geo1_outside_0", me); scn.collection.objects.link(outside)
bm = bmesh.new(); seg = 256
lens = [0.0]
for (a, b, _), (c, d, _) in zip(PROF, PROF[1:]): lens.append(lens[-1] + math.hypot((c - a) * R_out, d - b))
uvl = bm.loops.layers.uv.new("UVMap"); metal = bm.faces.layers.float.new("metal")
rings = [[bm.verts.new((a * R_out * math.cos(2 * math.pi * i / seg), a * R_out * math.sin(2 * math.pi * i / seg), b)) for i in range(seg)] for a, b, _ in PROF]
for p in range(len(PROF) - 1):
    for i in range(seg):
        j = (i + 1) % seg
        f = bm.faces.new((rings[p][i], rings[p + 1][i], rings[p + 1][j], rings[p][j]))   # this order faces up on the bowl, out on the side
        f[metal] = float(PROF[p][2] and PROF[p + 1][2])
        for l, (pp, ii) in zip(f.loops, ((p, i), (p + 1, i), (p + 1, i + 1), (p, i + 1))):
            rn = 0.42 + 0.56 * lens[pp] / lens[-1]                    # polar UV: unique for the bake, and the wood grain of outside_albedo (track 0.42-0.785, side above)
            ang = 2 * math.pi * ii / seg
            l[uvl].uv = (0.5 + 0.5 * rn * math.cos(ang), 0.5 + 0.5 * rn * math.sin(ang))
bm.normal_update(); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
bpy.ops.object.select_all(action="DESELECT"); outside.select_set(True); bpy.context.view_layer.objects.active = outside
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
print("outside lathe: %d verts, r max %.4f (live 0.5126)" % (len(me.vertices), rmax(outside)))

# ---------------- turret: lathe after 5_turela.png (pixels: radius from the axis, y down; 0.000368 m per px x100) ----------------
old = objs["geo1_turret_0"]
zb = min((old.matrix_world @ v.co).z for v in old.data.vertices)            # base height 0.121 (x100 units)
ztop = max((old.matrix_world @ v.co).z for v in old.data.vertices)
P = [(0, 635), (170, 635), (178, 627), (178, 596), (172, 589), (150, 587), (148, 577), (148, 546), (142, 539),
     (136, 528), (126, 503), (112, 470), (94, 432), (78, 398), (68, 373), (64, 364), (70, 359), (71, 335), (62, 330),
     (58, 326), (58, 262), (68, 257), (104, 251), (106, 246), (106, 207), (100, 200), (54, 193), (50, 186), (50, 162),
     (56, 157), (56, 139), (50, 135), (50, 127), (74, 125), (78, 119), (78, 74), (73, 66), (0, 61)]
k = 0.16 * R_out / 178                                                        # base radius 0.16 R, as in the reference top view (1_sus: metal to 0.16); was: fit the old height 0.3369
prof = [(r * k, zb + (635 - y) * k) for r, y in P]
bpy.data.objects.remove(old)
me = bpy.data.meshes.new("geo1_turret_0"); tur = bpy.data.objects.new("geo1_turret_0", me)
scn.collection.objects.link(tur)
bm = bmesh.new(); seg = 128
rings = [[bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)] for r, z in prof]
for a, b in zip(rings, rings[1:]):
    for i in range(seg):
        j = (i + 1) % seg
        try: bm.faces.new((a[i], a[j], b[j], b[i]))
        except ValueError: pass
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
bm.normal_update(); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
me.uv_layers.new(name="UVMap")
bpy.ops.object.select_all(action="DESELECT")   # the imported parts stay selected: edit mode would unwrap them too
bpy.context.view_layer.objects.active = tur; tur.select_set(True)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))   # flat steps stay crisp, curves stay smooth

# ---------------- materials ----------------
def img(name, colour=True):
    im = bpy.data.images.load(os.path.join(tex, name)); im.colorspace_settings.name = "sRGB" if colour else "Non-Color"; return im

# satin gold (linear), owner 2026-12-10: "gold mai satinat, nu cupru si nu rosiatica". Target after the warm light
# (1, 0.82, 0.62): linear (0.95, 0.58, 0.095), about sRGB (250, 200, 85). With (0.95, 0.83, 0.48) the rim read
# beige-khaki in the game, (198, 179, 131): too much blue.
GOLD = (0.95, 0.71, 0.15, 1)
def material(name, albedo, cu, cu_rough=0.30, metal=True, cu_colour=GOLD, coat_w=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; L = nt.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    if albedo == "proc":   # seamless mahogany: the live outside texture has seams that showed as 4 radial lines in the new bowl
        tco = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.0, 2.0, 30.0)
        wv = n.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.inputs["Scale"].default_value = 9.0    # fine figure: scale 3 / distortion 9 read as wavy zebra in the game
        wv.inputs["Distortion"].default_value = 4.0; wv.inputs["Detail"].default_value = 8.0; wv.inputs["Detail Scale"].default_value = 4.0
        ta = n.new("ShaderNodeValToRGB"); cr = ta.color_ramp
        srgb = lambda c: tuple(((x / 255 + 0.055) / 1.055) ** 2.4 for x in c) + (1,)
        cr.elements[0].color = srgb((44, 9, 3)); cr.elements[1].color = srgb((104, 32, 10))     # mid contrast: (56,13,4)-(92,26,8) looked painted, (22,6,2)-(96,36,14) zebra
        e = cr.elements.new(0.55); e.color = srgb((74, 18, 6))
        L.new(tco.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], wv.inputs["Vector"]); L.new(wv.outputs["Fac"], ta.inputs["Fac"])
    else:
        ta = n.new("ShaderNodeTexImage"); ta.image = img(albedo)
    if cu.startswith("attr:"): tc = n.new("ShaderNodeAttribute"); tc.attribute_name = cu[5:]   # metal mask from a face attribute (new outside lathe)
    else: tc = n.new("ShaderNodeTexImage"); tc.image = img(cu, False)
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(tc.outputs["Color"], mix.inputs["Factor"]); L.new(ta.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = cu_colour                                  # copper (linear)
    L.new(mix.outputs[2], b.inputs["Base Color"])
    if metal: L.new(tc.outputs["Color"], b.inputs["Metallic"])   # the spinning inside gets no metal: its copper must show without reflections
    rough = n.new("ShaderNodeMapRange"); rough.inputs[3].default_value = 0.32; rough.inputs[4].default_value = cu_rough   # copper a little satin: it glows warm instead of mirroring a dark room
    L.new(tc.outputs["Color"], rough.inputs[0]); L.new(rough.outputs[0], b.inputs["Roughness"])
    coat = n.new("ShaderNodeMapRange"); coat.inputs[3].default_value = coat_w; coat.inputs[4].default_value = 0.0
    L.new(tc.outputs["Color"], coat.inputs[0]); L.new(coat.outputs[0], b.inputs["Coat Weight"])   # lacquer on wood, none on metal
    b.inputs["Coat Roughness"].default_value = 0.04
    b.inputs["Specular IOR Level"].default_value = 0.15   # the sharp shine comes from the coat; a rough base layer only greys the wood
    return m

def set_mat(o, m):
    o.data.materials.clear(); o.data.materials.append(m)

set_mat(inside, material("Mahogany_inside", "inside_albedo.png", "inside_cu.png", 0.45, metal=False, cu_colour=(0.48, 0.36, 0.08, 1)))   # satin copper frets, darker: as diffuse they read pale beige   # frets satin: polished they mirror the red pockets
set_mat(outside, material("Mahogany_outside", "proc", "attr:metal", 0.10, coat_w=0.0))   # lip sharp enough for the dotted ceiling spots of the reference; light coat: at 0.6 the concave bowl mirrored the lip all round as a grey veil (out/blender/probe_haze.py)
cm = bpy.data.materials.new("Gold"); cm.use_nodes = True
cb = next(x for x in cm.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
cb.inputs["Base Color"].default_value = GOLD; cb.inputs["Metallic"].default_value = 1; cb.inputs["Roughness"].default_value = 0.14   # sharper: dark and bright bands as on 5_turela
set_mat(tur, cm)

# ---------------- light: dark warm room, a ring of ceiling spots, a soft overhead key ----------------
w = bpy.data.worlds.new("Room"); scn.world = w; w.use_nodes = True
wn = w.node_tree.nodes; wl = w.node_tree.links
bg = wn["Background"]; tc = wn.new("ShaderNodeTexCoord"); sep = wn.new("ShaderNodeSeparateXYZ"); ramp = wn.new("ShaderNodeValToRGB")
wl.new(tc.outputs["Generated"], sep.inputs[0])
nrm = wn.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; wl.new(tc.outputs["Generated"], nrm.inputs[0])
sep2 = wn.new("ShaderNodeSeparateXYZ"); wl.new(nrm.outputs[0], sep2.inputs[0])
mr = wn.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1
wl.new(sep2.outputs["Z"], mr.inputs[0]); wl.new(mr.outputs[0], ramp.inputs[0])
ramp.color_ramp.elements[0].color = (0.004, 0.002, 0.0015, 1)                # floor
ramp.color_ramp.elements[1].position = 0.5; ramp.color_ramp.elements[1].color = (0.012, 0.005, 0.003, 1)   # warm walls at the horizon
e = ramp.color_ramp.elements.new(0.8); e.color = (0.02, 0.011, 0.006, 1)       # ceiling glow
e = ramp.color_ramp.elements.new(1.0); e.color = (0.03, 0.018, 0.01, 1)   # dark ceiling: a bright one greys the lacquer (out/ring_means.py)
wl.new(ramp.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.0

def light(name, kind, loc, energy, size, colour=(1, 0.82, 0.62)):   # warm: the mahogany needs it (neutral (1,.9,.76) turned the cone (122,79,61), reference (68,12,1)); GOLD is compensated
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = colour
    if kind == "AREA": d.size = size
    else: d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d); o.location = loc; scn.collection.objects.link(o)
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o

light("Key", "AREA", (0, 0, 2.2), 90, 0.25)   # small: crisp spots on the lacquer, not a milky sheen
for i in range(24):                                           # ceiling spots: the dotted highlights all round the rim
    a = 2 * math.pi * i / 24 + 0.13
    light(f"Spot{i}", "POINT", (1.05 * math.cos(a), 1.05 * math.sin(a), 1.25), 7, 0.02)
for i in range(36):                                           # far room lamps: the far rim mirrors the dark walls without them (read (64,28,16))
    a = 2 * math.pi * i / 36 + 0.05
    light(f"Lamp{i}", "POINT", (3.0 * math.cos(a), 3.0 * math.sin(a), 0.25), 30, 0.02)   # low: from the game camera the far lip reflects almost level (r = (0, .99, -.13))
for i in range(24):                                           # a wider, lower ring: highlights on the outer copper band
    a = 2 * math.pi * i / 24
    light(f"Low{i}", "POINT", (1.7 * math.cos(a), 1.7 * math.sin(a), 0.75), 5, 0.02)   # was 14: burned the lip white near the camera (out/hot_map.py)

# room glow for the metal: a warm band of light around the wheel and four tall soft strips,
# seen only in reflections (camera rays skip them), as the lit casino walls in the reference
def glow(name, mesh_op, strength, colour=(1, 0.72, 0.45)):
    mesh_op(); o = bpy.context.active_object; o.name = name
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*colour, 1); em.inputs[1].default_value = strength
    nt.links.new(em.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    o.data.materials.append(m); o.visible_camera = False; o.visible_shadow = False
    return o
# no band around the wheel: the track walls and the flat rim mirrored it as a grey haze (out/ring_means.py)
turret_only = bpy.data.collections.new("TurretOnly"); turret_only.objects.link(tur)
for i in range(8):
    a = math.pi / 8 + i * math.pi / 4
    st = glow(f"Strip{i}", lambda: bpy.ops.mesh.primitive_plane_add(size=1, location=(2.2 * math.cos(a), 2.2 * math.sin(a), 0.7)), 9.0, (1, 0.85, 0.65))
    st.scale = (0.12, 1.2, 1); st.rotation_euler = (0, math.pi / 2, a)
    st.light_linking.receiver_collection = turret_only   # the strips light the turret only: on the wood they spread into a haze

# ---------------- render setup ----------------
scn.render.engine = "CYCLES"; scn.cycles.samples = samples; scn.cycles.use_denoising = True
try: scn.cycles.device = "GPU"
except Exception: pass
scn.view_settings.view_transform = "Standard"; scn.view_settings.look = "None"

def camera(name, loc, target=(0, 0, 0.05), lens=50):
    c = bpy.data.cameras.new(name); c.lens = lens
    o = bpy.data.objects.new(name, c); o.location = loc; scn.collection.objects.link(o)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o

for o in (inside, outside, tur):
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    print("bounds", o.name, [round(min(v[i] for v in vs), 4) for i in range(3)], [round(max(v[i] for v in vs), 4) for i in range(3)], len(vs), o.hide_render, [m.name for m in o.data.materials])

if mode == "diamonds":   # top view, solid, to check the diamonds
    scn.render.engine = "BLENDER_WORKBENCH"; scn.render.resolution_x = scn.render.resolution_y = 900
    c = camera("top", (0, 0, 3), target=(0, 0, 0)); c.data.type = "ORTHO"; c.data.ortho_scale = 1.1; scn.camera = c
    scn.render.filepath = os.path.join(out, "diamonds_top.png"); bpy.ops.render.render(write_still=True)

if mode == "debug":   # flat albedo from straight above: checks the UV mapping
    for m in (inside.data.materials[0], outside.data.materials[0]):
        nt = m.node_tree; mix = next(x for x in nt.nodes if x.type == "MIX"); out_n = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
        em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(mix.outputs[2], em.inputs[0]); nt.links.new(em.outputs[0], out_n.inputs[0])
    scn.render.resolution_x = scn.render.resolution_y = 900
    c = camera("top", (0, 0, 3), target=(0, 0, 0)); c.data.type = "ORTHO"; c.data.ortho_scale = 1.1; scn.camera = c
    scn.render.filepath = os.path.join(out, "debug_top.png"); bpy.ops.render.render(write_still=True)

if mode == "preview":
    scn.render.resolution_x = scn.render.resolution_y = 1100
    for name, loc, lens in [("game", (0, -1.45, 2.7), 85), ("three_quarter", (0, -1.9, 1.35), 70)]:
        scn.camera = camera(name, loc, lens=lens)
        scn.render.filepath = os.path.join(out, f"prev_{name}.png"); bpy.ops.render.render(write_still=True)
        print("rendered", name)

if mode == "bake":
    scn.cycles.bake_type = "COMBINED"
    scn.camera = camera("game", (0, -1.45, 2.7), lens=85)
    scn.render.bake.view_from = "ACTIVE_CAMERA"     # highlights where the game's camera sees them
    import numpy as np
    SMAX = 4.0                                      # emissive strength in the GLB: the PNG holds radiance / SMAX
    for o, size in [(inside, 2048), (outside, 2048), (tur, 1024)]:
        im = bpy.data.images.new(f"bake_{o.name}", size, size, float_buffer=True)
        for m in o.data.materials:
            t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        # the inside spins: baked reflections would turn with it (spots and arcs circling the cone).
        # Bake it without glossy light; the game draws its shine live (clearcoat in out/mahon3.mjs).
        scn.render.bake.use_pass_glossy = o is not inside
        bpy.ops.object.bake(type="COMBINED", margin=8, use_clear=True)
        part = o.name.split('_')[1]
        im.filepath_raw = os.path.join(out, f"bake_{part}.exr"); im.file_format = "OPEN_EXR"; im.save()
        px = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)
        # soft shoulder on the brightest channel, same scale for all three: highlights roll off and keep their
        # copper hue (per channel they went cream-white, the lip near the camera read (203,197,185))
        L = px[:, :3]; KNEE = 0.7 if o is outside else 0.35; m = L.max(1, keepdims=True)   # rim: higher knee, it read dull (86,39,22) vs reference (175,119,93)
        mc = np.where(m > KNEE, KNEE + (m - KNEE) / (1 + (m - KNEE) / KNEE), m)
        L = L * (mc / np.maximum(m, 1e-6))
        v = np.clip(L / SMAX, 0, 1); v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)   # linear -> sRGB
        pn = bpy.data.images.new(f"png_{part}", size, size); pn.colorspace_settings.name = "sRGB"
        pn.pixels.foreach_set(np.concatenate([v, np.ones((len(v), 1), np.float32)], 1).ravel())
        pn.filepath_raw = os.path.join(out, f"bake_{part}.png"); pn.file_format = "PNG"; pn.save()
        print("radiance", part, "p50", np.percentile(px[:, :3], 50, 0).round(4), "p99", np.percentile(px[:, :3], 99, 0).round(3))
        print("baked", o.name)
    for o in (inside, outside, tur):                                        # back to file scale for export
        o.data.transform(Matrix.Scale(1 / S, 4))
    bpy.ops.object.select_all(action="DESELECT"); tur.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "turret.glb"), use_selection=True, export_apply=True)
    bpy.ops.object.select_all(action="DESELECT"); outside.select_set(True)          # the outside with the new diamonds
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "outside.glb"), use_selection=True, export_apply=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "mahon3.blend"))
    print("saved")
