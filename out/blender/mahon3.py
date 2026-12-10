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
# SHAPE=live: keep every live mesh untouched (M4: IT needs the simulated wheel: dimensions, the 8 pins, every
# collision surface); only the look is baked, onto the live UVs (measured: no texel maps two places of a part).
LIVE_SHAPE = os.environ.get("SHAPE", "ref") == "live"
if not LIVE_SHAPE: diamonds()

# ---------------- proportions of the reference top view (out/ref_radii.py on 1_sus.png, outer radius = 1) ----------------
# reference: number ring and its copper edge end at 0.73, wood bowl 0.74-0.90, rim 0.91-0.99. Live wheel: inside ends at 0.653.
# The ball replay is fixed in world units (out/ball_phases.py: track 0.842, pocket 0.487 of the rim radius), so only
# the inside grows (x and y, heights kept: the pocket at 0.487 stays inside the pocket band 0.46-0.58) and the bowl
# between it and the ball track (r < KEEP) is squeezed; the track, the wall and the rim do not move.
RING = 0.73; KEEP = 0.80
def rmax(o): return max(math.hypot(v.co.x, v.co.y) for v in o.data.vertices)
R_out, R_in = rmax(outside), rmax(inside)
# DIMS=orig (IT, 2026-12-10: the game needs the live wheel's dimensions): every part keeps the bounding box of the
# live part (inside not grown, cone not flattened, outside from y 0 to the live top, turret in the live turret's box),
# so the game needs no code change (camera, ball orbit). DIMS=ref (default) rebuilds M1/M2 as accepted.
DIMS = "orig" if LIVE_SHAPE else os.environ.get("DIMS", "ref")
F_REF = RING * R_out / R_in
F = 1.0 if DIMS == "orig" else F_REF
RS = F / F_REF                     # radii below were tuned on the grown inside: x1 for ref, x1/F_REF for orig
if DIMS == "orig": RING = R_in / R_out
LIVE = {o.name: ([min((o.matrix_world @ v.co)[i] for v in o.data.vertices) for i in range(3)],
                 [max((o.matrix_world @ v.co)[i] for v in o.data.vertices) for i in range(3)]) for o in objs if o.type == "MESH"}
inside.data.transform(Matrix.Diagonal((F, F, 1, 1)))
print("inside scaled x%.4f: ring ends at %.4f of the rim" % (F, rmax(inside) / R_out))

# ---------------- inside shape after the reference (owner 2026-12-10: "forma in sine ... ca in referinta") ----------------
# The live cone rises about 28 degrees from 0.44 R to the turret; the reference cone is almost flat. The live pocket
# frets stand tall and catch the light as big teeth; the reference has thin low dividers. Same rule in out/mahon3.mjs
# (the GLB keeps the live inside mesh and applies it there): keep both in step.
CONE_R, CONE_FLAT = 0.445 * RS, 0.35     # cone: r < 0.445 R_out (frets excluded), heights above its edge x0.35
if DIMS == "orig": CONE_FLAT = 1.0       # the live cone height: the turret stands on it and the game's ball orbit uses its top
FRET_W, FRET_H = 0.5, 0.6                # frets: angular width x0.5 around each divider's centre, height above the floor x0.6
if LIVE_SHAPE: FRET_W = FRET_H = 1.0     # live frets as they are
def inside_shape(o):
    me = o.data; uvd = me.uv_layers[0].data
    fret = set()
    for poly in me.polygons:
        for li in poly.loop_indices:
            u, v = uvd[li].uv
            vi = me.loops[li].vertex_index                                      # frets: UV islands out of the disc, in the pocket band only
            if math.hypot(u - 0.5, v - 0.5) > 0.437 and math.hypot(*me.vertices[vi].co.xy) / R_out < 0.70 * RS: fret.add(vi)   # the number ring (0.74) has some too
    vs = me.vertices
    rn = lambda v: math.hypot(v.co.x, v.co.y) / R_out
    cone = [v for v in vs if v.index not in fret and rn(v) < CONE_R]
    zr = min(v.co.z for v in cone if rn(v) > 0.40 * RS)                   # the cone's outer edge
    for v in cone: v.co.z = zr + (v.co.z - zr) * CONE_FLAT
    step = 2 * math.pi / 37; sx = sy = 0.0
    for i in fret:
        t = math.atan2(vs[i].co.y, vs[i].co.x); sx += math.cos(t / step * 2 * math.pi); sy += math.sin(t / step * 2 * math.pi)
    t0 = math.atan2(sy, sx) / (2 * math.pi) * step
    zf = min(vs[i].co.z for i in fret)                                    # pocket floor
    for i in fret:
        v = vs[i]; r = math.hypot(v.co.x, v.co.y); t = math.atan2(v.co.y, v.co.x)
        k = round((t - t0) / step); tc = t0 + k * step; t = tc + (t - tc) * FRET_W
        v.co.x, v.co.y = r * math.cos(t), r * math.sin(t); v.co.z = zf + (v.co.z - zf) * FRET_H
    me.update()
    top = max(v.co.z for v in cone)
    print("inside shape: cone edge %.4f, top now %.4f; %d fret verts, theta0 %.4f" % (zr, top, len(fret), t0))
    return top, t0
CONE_TOP, T0 = inside_shape(inside)

# ---------------- pockets after the reference (owner 2026-12-10, 6_sectiune: "trebuie sa fie un perete acolo") ----------------
# The live pockets are a flat floor and a straight wall in flat colour: from the three-quarter camera the black ones read
# as a black band. They are cut out of the inside (every face with all corners in 0.45-0.5735 R, frets included; same
# rule in out/mahon3.mjs) and rebuilt as their own part, baked to its own texture: a rounded metal rim on each side,
# 37 deep pockets (concave floor, curved back wall) in the colour of the number above, and thin metal blades with a
# rounded top. Heights keep the live floor (0.004) where the ball rests (r 0.487 R, out/ball_phases.py).
BAND = (0.45 * RS, 0.5735 * RS)          # orig: the live band 0.402-0.513
def cut_band(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    rn = lambda v: math.hypot(v.co.x, v.co.y) / R_out
    dead = [f for f in bm.faces if all(BAND[0] <= rn(v) <= BAND[1] for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context="FACES"); bm.to_mesh(o.data); bm.free(); o.data.update()
    print("pocket band cut: %d faces" % len(dead))

def pocket_colours(o, t0, step):
    # colour of each pocket = colour of the number tile at the same angle (read from inside_albedo.png through the UV)
    im = bpy.data.images.load(os.path.join(tex, "inside_albedo.png")); W_, H_ = im.size
    import numpy as np
    px = np.array(im.pixels[:], np.float32).reshape(H_, W_, 4)
    me = o.data; uvd = me.uv_layers[0].data; tiles = []
    for p in me.polygons:
        c = p.center; r = math.hypot(c.x, c.y) / R_out
        if 0.62 * RS < r < 0.70 * RS:
            u = sum(uvd[li].uv.x for li in p.loop_indices) / p.loop_total; v = sum(uvd[li].uv.y for li in p.loop_indices) / p.loop_total
            tiles.append((math.atan2(c.y, c.x), u, v))
    out = []
    for k in range(37):
        a = t0 + (k + 0.5) * step
        t = min(tiles, key=lambda q: abs((q[0] - a + math.pi) % (2 * math.pi) - math.pi))
        rgb = px[min(H_ - 1, int(t[2] * H_)), min(W_ - 1, int(t[1] * W_)), :3]
        out.append("green" if rgb[1] > 0.25 and rgb[0] < 0.25 else "red" if rgb[0] > 0.35 and rgb[1] < 0.2 else "black")
    print("pocket colours:", "".join(c[0] for c in out), out.count("red"), "red", out.count("black"), "black", out.count("green"), "green")
    return out

# (r in R_out, z in m x100, metal) from the inner rim outwards; the number ring starts at r 0.573, z 0.031
P_POCKET = [(0.452, 0.018, 1), (0.455, 0.022, 1), (0.460, 0.0235, 1), (0.465, 0.022, 1), (0.467, 0.019, 1),     # inner rim
            (0.468, 0.016, 0), (0.471, 0.010, 0), (0.477, 0.006, 0), (0.488, 0.0042, 0), (0.505, 0.004, 0),     # floor
            (0.530, 0.004, 0), (0.545, 0.0055, 0), (0.554, 0.009, 0), (0.560, 0.015, 0), (0.564, 0.022, 0),     # back wall
            (0.565, 0.029, 0), (0.566, 0.032, 1), (0.570, 0.0365, 1), (0.577, 0.0385, 1), (0.585, 0.037, 1),     # outer rim
            (0.590, 0.0335, 1), (0.590, 0.029, 1)]
BLADE = dict(r0=0.466, r1=0.566, z0=0.0035, z1=0.0215, t=0.0034)            # thin dividers, top below both rims
if DIMS == "orig":
    # the same pocket in the live band 0.402-0.513 (live floor 0.0035 all the way to 0.51, number ring from 0.513).
    # The ball rests at r 0.487 R, radius 0.025 R (out/ball_phases.py): the floor runs to 0.50 and the back wall
    # stands at 0.505-0.5125, as the live wall (0.513); the outer rim laps onto the number ring as on v2.
    P_POCKET = [(0.404, 0.018, 1), (0.4065, 0.022, 1), (0.410, 0.0235, 1), (0.4145, 0.022, 1), (0.416, 0.019, 1),   # inner rim
                (0.417, 0.016, 0), (0.420, 0.010, 0), (0.425, 0.006, 0), (0.433, 0.0042, 0), (0.445, 0.004, 0),     # floor
                (0.500, 0.004, 0), (0.505, 0.005, 0), (0.509, 0.009, 0), (0.511, 0.015, 0), (0.512, 0.022, 0),     # back wall
                (0.5125, 0.029, 0), (0.513, 0.032, 1), (0.516, 0.0365, 1), (0.521, 0.0385, 1), (0.526, 0.037, 1),   # outer rim
                (0.529, 0.0335, 1), (0.529, 0.029, 1)]
    BLADE = dict(r0=0.417, r1=0.5115, z0=LIVE["geo1_inside_0"][0][2], z1=0.0215, t=0.0034)   # z0: the live floor, the inside's lowest point
def build_pockets(t0, colours):
    step = 2 * math.pi / 37
    me = bpy.data.meshes.new("pockets"); ob = bpy.data.objects.new("pockets", me); scn.collection.objects.link(ob)
    bm = bmesh.new(); metal = bm.faces.layers.float.new("metal"); col = bm.faces.layers.int.new("pocket")
    seg = 37 * 12
    rings = [[bm.verts.new((r * R_out * math.cos(t0 + 2 * math.pi * i / seg), r * R_out * math.sin(t0 + 2 * math.pi * i / seg), z))
              for i in range(seg)] for r, z, _ in P_POCKET]
    cid = {"red": 0, "black": 1, "green": 2}
    for p in range(len(P_POCKET) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((rings[p][i], rings[p + 1][i], rings[p + 1][j], rings[p][j]))
            f[metal] = float(P_POCKET[p][2] and P_POCKET[p + 1][2]); f[col] = cid[colours[(i * 37) // seg]]
    T = BLADE["t"] / 2; z0, z1 = BLADE["z0"], BLADE["z1"]
    sec = [(-T, z0), (-T, z1 - 0.003), (-T * 0.75, z1 - 0.001), (0, z1), (T * 0.75, z1 - 0.001), (T, z1 - 0.003), (T, z0)]
    for k in range(37):
        a = t0 + k * step; ca, sa = math.cos(a), math.sin(a)
        ends = []
        for r in (BLADE["r0"] * R_out, BLADE["r1"] * R_out):
            ends.append([bm.verts.new((r * ca - w * sa, r * sa + w * ca, z)) for w, z in sec])
        for s in range(len(sec) - 1):
            f = bm.faces.new((ends[0][s], ends[0][s + 1], ends[1][s + 1], ends[1][s])); f[metal] = 1.0
        for e in ends:
            f = bm.faces.new(e); f[metal] = 1.0
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    print("pockets: %d faces" % len(me.polygons))
    return ob
if not LIVE_SHAPE:
    POCKET_COLOURS = pocket_colours(inside, T0, 2 * math.pi / 37)
    cut_band(inside)
    pockets = build_pockets(T0, POCKET_COLOURS)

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
    if DIMS == "orig":
        # live box: bottom at 0 (not -0.06), top at the live outside's top. Below z 0.06 (side, plinth) the body is
        # squeezed into 0..0.06; above 0.10 (upper bowl, lip) it is stretched to the live top. The track band
        # (0.06-0.10, ball centre 0.0943) does not move.
        TOP = LIVE["geo1_outside_0"][1][2]
        zmap = lambda z: (z + 0.06) / 2 if z < 0.06 else 0.10 + (z - 0.10) * (TOP - 0.10) / (0.135 - 0.10) if z > 0.10 else z
        PROF = [(RING, z_in, 0), (0.70, 0.0475, 0)] + [(a, zmap(b), m) for a, b, m in PROF[1:]]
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
    zb = CONE_TOP                                                                # sits on the flattened cone (was the old knob's base, 0.121)
    ztop = max((old.matrix_world @ v.co).z for v in old.data.vertices)
    P = [(0, 635), (170, 635), (178, 627), (178, 596), (172, 589), (150, 587), (148, 577), (148, 546), (142, 539),
         (136, 528), (126, 503), (112, 470), (94, 432), (78, 398), (68, 373), (64, 364), (70, 359), (71, 335), (62, 330),
         (58, 326), (58, 262), (68, 257), (104, 251), (106, 246), (106, 207), (100, 200), (54, 193), (50, 186), (50, 162),
         (56, 157), (56, 139), (50, 135), (50, 127), (74, 125), (78, 119), (78, 74), (73, 66), (0, 61)]
    k = 0.16 * R_out / 178                                                        # base radius 0.16 R, as in the reference top view (1_sus: metal to 0.16); was: fit the old height 0.3369
    prof = [(r * k, zb + (635 - y) * k) for r, y in P]
    if DIMS == "orig":   # the live turret's box: base on the live knob seat, top at the live top, live radius (slimmer, taller)
        (lx, ly, lz0), (hx, hy, lz1) = LIVE["geo1_turret_0"]
        kr, kz = hx / 178, (lz1 - lz0) / (635 - 61)
        prof = [(r * kr, lz0 + (635 - y) * kz) for r, y in P]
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

else:
    # SHAPE=live (IT, 2026-12-10: the ball replays a simulation made on the live wheel): every live mesh as it is,
    # pins included. The outside's metal comes from its UV-radius bands (measured on the mesh: 0.56-0.76 the rim's
    # inner face, flat top and rolled edge; below 0.335 and beyond 1.0 the 8 pins); the rest is wood.
    pockets = None
    tur = objs["geo1_turret_0"]
    me = outside.data; uvd = me.uv_layers[0].data
    att = me.attributes.new("metal", "FLOAT", "FACE")
    for poly in me.polygons:
        u = sum(uvd[li].uv.x for li in poly.loop_indices) / poly.loop_total; v = sum(uvd[li].uv.y for li in poly.loop_indices) / poly.loop_total
        ru = math.hypot(u - 0.5, v - 0.5) * 2
        att.data[poly.index].value = 1.0 if (0.56 <= ru < 0.76 or ru < 0.335 or ru > 1.0) else 0.0
    print("live outside: metal faces %d of %d" % (sum(1 for d in att.data if d.value > 0.5), len(me.polygons)))

# ---------------- materials ----------------
def img(name, colour=True):
    im = bpy.data.images.load(os.path.join(tex, name)); im.colorspace_settings.name = "sRGB" if colour else "Non-Color"; return im

# satin gold (linear), owner 2026-12-10: "gold mai satinat, nu cupru si nu rosiatica". Target after the warm light
# (1, 0.82, 0.62): linear (0.95, 0.58, 0.095), about sRGB (250, 200, 85). With (0.95, 0.83, 0.48) the rim read
# beige-khaki in the game, (198, 179, 131): too much blue.
GOLD = (0.95, 0.71, 0.15, 1)
# METAL=gold (v1, confirmed by the client 2026-12-10, tag v1-confirmed) or copper (v2: the colours of the reference sheet,
# rim and turret measured hue 19-22, mid (150,70,35), highlights (240,175,135)). Only colours change, never the shape.
# Per palette: polished metal (lip, turret), diffuse metal of the spinning inside rings, diffuse metal of the pockets.
METALS = {"gold": (GOLD, (0.48, 0.36, 0.08, 1), (0.62, 0.45, 0.10, 1)),
          "copper": ((0.95, 0.42, 0.22, 1), (0.42, 0.15, 0.06, 1), (0.55, 0.20, 0.09, 1))}
METAL_POLISH, METAL_IN, METAL_POCKET = METALS[os.environ.get("METAL", "gold")]
GOLD = METAL_POLISH
def material(name, albedo, cu, cu_rough=0.30, metal=True, cu_colour=GOLD, coat_w=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; L = nt.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    if albedo == "proc" and os.environ.get("WOOD_TEX") == "cone":
        # WOOD_TEX=cone (M4, owner 2026-12-10: the bowl in the same wood as the cone): the live outside's UVs are polar
        # around (0.5, 0.5) (ru = 2 x distance; bowl 0.335-0.56); each point reads inside_albedo.png on the cone's veneer
        # disc (out/cone_disc.py: centre (0.4447, 0.5543), radius 0.2036) at the same angle, the bowl band spread over
        # 0.25-0.97 of the disc radius (the centre, where every streak meets, is left out).
        CX, CY, RC = 0.4447, 0.5543, 0.2036
        tco = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ"); L.new(tco.outputs["UV"], sep.inputs[0])
        def mth(op, a, b=None):
            x = n.new("ShaderNodeMath"); x.operation = op
            for k, v in enumerate((a, b)):
                if v is None: continue
                if isinstance(v, (int, float)): x.inputs[k].default_value = v
                else: L.new(v, x.inputs[k])
            return x.outputs[0]
        dx = mth("SUBTRACT", sep.outputs["X"], 0.5); dy = mth("SUBTRACT", sep.outputs["Y"], 0.5)
        ln = mth("MAXIMUM", mth("SQRT", mth("ADD", mth("MULTIPLY", dx, dx), mth("MULTIPLY", dy, dy))), 1e-5)
        mr = n.new("ShaderNodeMapRange"); mr.clamp = True; L.new(mth("MULTIPLY", ln, 2.0), mr.inputs[0])
        mr.inputs[1].default_value, mr.inputs[2].default_value = 0.335, 0.56
        mr.inputs[3].default_value, mr.inputs[4].default_value = 0.25, 0.97
        k = mth("DIVIDE", mth("MULTIPLY", mr.outputs[0], RC), ln)
        cmb = n.new("ShaderNodeCombineXYZ")
        REP = float(os.environ.get("WOOD_REP", "3"))
        an = mth("MULTIPLY", mth("ARCTAN2", dy, dx), REP); fr = mth("MULTIPLY", k, ln)   # fr = radius on the cone disc
        L.new(mth("ADD", mth("MULTIPLY", mth("COSINE", an), fr), CX), cmb.inputs["X"]); L.new(mth("ADD", mth("MULTIPLY", mth("SINE", an), fr), CY), cmb.inputs["Y"])
        ta = n.new("ShaderNodeTexImage"); ta.image = img("inside_albedo.png"); ta.interpolation = "Cubic"
        L.new(cmb.outputs[0], ta.inputs["Vector"])
        # WOOD_TINT="r,g,b" (linear multiply): the outside is lit brighter than the cone; in the game the untinted bowl
        # read (109,54,34) against the cone's (73,25,13), so the default darkens and reddens it by about (ratio)^2.2
        tint = n.new("ShaderNodeMixRGB"); tint.blend_type = "MULTIPLY"; tint.inputs["Fac"].default_value = 1.0
        tint.inputs["Color2"].default_value = tuple(float(x) for x in os.environ.get("WOOD_TINT", "0.67,0.40,0.16").split(",")) + (1,)
        gam = n.new("ShaderNodeGamma"); gam.inputs["Gamma"].default_value = float(os.environ.get("WOOD_GAMMA", "1.0"))
        L.new(ta.outputs["Color"], gam.inputs["Color"]); L.new(gam.outputs["Color"], tint.inputs["Color1"]); ta = tint
    elif albedo == "proc":   # seamless mahogany: the live outside texture has seams that showed as 4 radial lines in the new bowl
        tco = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.0, 2.0, 30.0)
        wv = n.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.inputs["Scale"].default_value = float(os.environ.get("WOOD_SCALE", "9"))    # WOOD_SCALE: ring density (M4's wide live bowl read as dense stripes at 9); fine figure: scale 3 / distortion 9 read as wavy zebra in the game
        # WOOD_DIST: the waviness. 4 = M1/M2; with DIMS=orig the bowl shows wider from the game's top camera and the
        # waves read as zebra stripes, so it defaults to a calmer figure there
        wd = float(os.environ.get("WOOD_DIST", "1.5" if DIMS == "orig" else "4.0"))
        wv.inputs["Distortion"].default_value = wd; wv.inputs["Detail"].default_value = 8.0; wv.inputs["Detail Scale"].default_value = 4.0 * wd / 4.0
        ta = n.new("ShaderNodeValToRGB"); cr = ta.color_ramp
        srgb = lambda c: tuple(((x / 255 + 0.055) / 1.055) ** 2.4 for x in c) + (1,)
        # tuned in the game against the reference bowl (1_sus: p10 (56,9,0), p50 (76,16,3)); the warm light and ACES eat
        # green, so the albedo is browner than the target. WOOD="r,g,b;r,g,b;r,g,b" (dark, mid, light) overrides for tuning.
        W = [tuple(int(x) for x in c.split(",")) for c in os.environ.get("WOOD", "22,6,2;60,24,7;112,50,18").split(";")]
        cr.elements[0].color = srgb(W[0]); cr.elements[1].color = srgb(W[2])
        e = cr.elements.new(0.55); e.color = srgb(W[1])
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

set_mat(inside, material("Mahogany_inside", "inside_albedo.png", "inside_cu.png", 0.45, metal=False, cu_colour=METAL_IN))   # satin copper frets, darker: as diffuse they read pale beige   # frets satin: polished they mirror the red pockets
if LIVE_SHAPE and os.environ.get("POCKET_3D") == "1":
    # POCKET_3D=1 (M4, owner 2026-12-10 after POCKET_FILL: the wall colour ran past the frets): the live pocket UVs are
    # not laid out by angle, so the pockets are coloured from the mesh itself. Each non-fret face of the pocket band
    # (0.40-0.515 R_out) takes the colour of the number-ring faces (0.52-0.64) above the same pocket, the pocket being
    # the 1/37 sector between two frets (T0 from inside_shape); the frets themselves get a brighter copper (diffuse:
    # METAL_IN read as brown wood in the game). Written as face attributes pcol/pfill, mixed over the base colour.
    me = inside.data; uvd = me.uv_layers[0].data; im = bpy.data.images.load(os.path.join(tex, "inside_albedo.png"))
    W_, H_ = im.size; px = im.pixels[:]
    step = 2 * math.pi / 37
    def sector(t): return int(math.floor(((t - T0) % (2 * math.pi)) / step)) % 37
    votes = [[0, 0, 0] for _ in range(37)]                                       # red, black, green per sector
    fretv = set()
    for poly in me.polygons:
        for li in poly.loop_indices:
            u, v = uvd[li].uv
            if math.hypot(u - 0.5, v - 0.5) > 0.437 and math.hypot(*me.vertices[me.loops[li].vertex_index].co.xy) / R_out < 0.70: fretv.add(me.loops[li].vertex_index)
    for poly in me.polygons:
        c = poly.center; rn_ = math.hypot(c.x, c.y) / R_out
        if not 0.52 <= rn_ <= 0.64: continue
        u = sum(uvd[li].uv.x for li in poly.loop_indices) / poly.loop_total; v = sum(uvd[li].uv.y for li in poly.loop_indices) / poly.loop_total
        i = (min(H_ - 1, int(v * H_)) * W_ + min(W_ - 1, int(u * W_))) * 4; r_, g_ = px[i], px[i + 1]
        votes[sector(math.atan2(c.y, c.x))][0 if r_ > 0.45 and g_ < 0.25 else 2 if g_ > r_ + 0.15 else 1] += 1
    COL = [(0.38, 0.004, 0.008, 1), (0.006, 0.004, 0.004, 1), (0.003, 0.14, 0.02, 1)]   # linear: (168,10,16) (12,10,10) (8,104,40)
    pc = [COL[max(range(3), key=lambda k: vt[k])] for vt in votes]
    print("pocket colours by sector:", "".join("RBG"[COL.index(c)] for c in pc), "votes min", min(sum(vt) for vt in votes))
    # the pocket floors are large faces that run under the frets, so a colour per face crossed the frets (seen from a
    # top camera, 2026-12-10): the colour is computed per point in the shader from the object-space angle instead.
    # Rule read from the number ring above: sector k (from the fret at T0) is red when k is even, black when odd,
    # green at 35, black at 36 (37 sectors: after the green comes black, not the even sector's red); checked
    # against the votes below.
    rule = "".join("G" if k == 35 else "B" if k == 36 else "RB"[k % 2] for k in range(37))
    got = "".join("RBG"[COL.index(c)] for c in pc)
    assert got == rule, (got, rule)
    me.attributes.new("pfill", "FLOAT", "FACE"); me.attributes.new("pfret", "FLOAT", "FACE")
    pfill, pfret = me.attributes["pfill"], me.attributes["pfret"]   # fetched after both exist: a new layer moves the old one's memory (heap corruption 0xc0000374)
    FRET_CU = (0.75, 0.30, 0.12, 1)
    nf = nw = 0
    for poly in me.polygons:
        c = poly.center; rn_ = math.hypot(c.x, c.y) / R_out
        if not 0.40 <= rn_ <= 0.515: continue
        if all(me.loops[li].vertex_index in fretv for li in poly.loop_indices): pfret.data[poly.index].value = 1.0; nf += 1
        else: pfill.data[poly.index].value = 1.0; nw += 1
    print("pocket faces %d, fret faces %d" % (nw, nf))
    mt = inside.data.materials[0]; nt = mt.node_tree; NN = nt.nodes; LL = nt.links
    bsdf = next(x for x in NN if x.type == "BSDF_PRINCIPLED")
    src = bsdf.inputs["Base Color"].links[0].from_socket
    def mth(op, a_, b_=None, c_=None):
        x = NN.new("ShaderNodeMath"); x.operation = op
        for k_, v_ in enumerate((a_, b_, c_)):
            if v_ is None: continue
            if isinstance(v_, (int, float)): x.inputs[k_].default_value = v_
            else: LL.new(v_, x.inputs[k_])
        return x.outputs[0]
    def mix(fac, a_, b_):
        x = NN.new("ShaderNodeMix"); x.data_type = "RGBA"; LL.new(fac, x.inputs["Factor"])
        for sock, v_ in ((x.inputs[6], a_), (x.inputs[7], b_)):
            if isinstance(v_, tuple): sock.default_value = v_
            else: LL.new(v_, sock)
        return x.outputs[2]
    def attr(name):
        x = NN.new("ShaderNodeAttribute"); x.attribute_name = name; x.attribute_type = "GEOMETRY"; return x.outputs["Fac"]
    tco = NN.new("ShaderNodeTexCoord"); sep = NN.new("ShaderNodeSeparateXYZ"); LL.new(tco.outputs["Object"], sep.inputs[0])
    ang = mth("FLOORED_MODULO", mth("SUBTRACT", mth("ARCTAN2", sep.outputs["Y"], sep.outputs["X"]), T0), 2 * math.pi)
    k = mth("FLOOR", mth("DIVIDE", ang, step))
    # shader colours, tuned so the pockets read as the number tiles above them in the game (owner: "2 culori de
    # verde"; measured: tile 0 (48,143,69), pocket floor (0,120,25), wall (0,45,6) with the earlier values)
    SHC = [tuple(float(x) for x in os.environ.get(k_, d_).split(",")) + (1,) for k_, d_ in
           (("POCKET_RED", "0.38,0.004,0.008"), ("POCKET_BLACK", "0.006,0.004,0.004"), ("POCKET_GREEN", "0.003,0.14,0.02"))]
    col = mix(mth("FLOORED_MODULO", k, 2.0), SHC[0], SHC[1])
    col = mix(mth("COMPARE", k, 35.0, 0.5), col, SHC[2])
    col = mix(mth("COMPARE", k, 36.0, 0.5), col, SHC[1])
    # per point, by radius (owner 2026-12-10, "de ce e asa mult loc liber pana la buzunare?"): the pocket colour runs
    # from 0.40 R to where the number tiles start (0.544 R, out/blender/probe_sectors.py radial sweep: floor to 0.511,
    # then the back wall and the flat ring in black lacquer to 0.544), frets excluded; on 0.511-0.544, where there
    # are no frets, thin copper lines continue the dividers.
    rad = mth("DIVIDE", mth("SQRT", mth("ADD", mth("MULTIPLY", sep.outputs["X"], sep.outputs["X"]), mth("MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]))), R_out)
    inband = mth("MULTIPLY", mth("MULTIPLY", mth("GREATER_THAN", rad, 0.40), mth("LESS_THAN", rad, 0.5155)), mth("SUBTRACT", 1.0, attr("pfret")))
    frac = mth("FRACT", mth("DIVIDE", ang, step))
    edge = mth("MULTIPLY", mth("MULTIPLY", mth("MINIMUM", frac, mth("SUBTRACT", 1.0, frac)), step), rad)   # distance to the divider, in R
    # (copper lines on 0.511-0.544 removed: they read as an extra divider under the number boundary, owner 2026-12-10)
    out_ = mix(attr("pfret"), src, FRET_CU)
    out_ = mix(inband, out_, col)
    GOLD_W = float(os.environ.get("GOLD_LINE", "0.010"))       # the gold line's width, from the ring's inner edge (0.5155)
    ring = mth("MULTIPLY", mth("GREATER_THAN", rad, 0.5155), mth("SUBTRACT", 1.0, attr("pfret")))
    out_ = mix(ring, out_, col)
    gold = mth("MULTIPLY", ring, mth("LESS_THAN", rad, 0.5155 + GOLD_W))
    GOLD_OUT = float(os.environ.get("GOLD_OUT", "0.641"))      # outer gold line: from here to the inside's edge (0.653)
    gold = mth("MAXIMUM", gold, mth("MULTIPLY", ring, mth("GREATER_THAN", rad, GOLD_OUT)))
    LINE_COL = tuple(float(x) for x in os.environ.get("LINE_COL", "1.0,0.70,0.36").split(",")) + (1,)   # copper as the rim
    out_ = mix(gold, out_, LINE_COL)
    # the back walls face the cone and the frets shade the floors: baked, they read as black bars inside the red
    # pockets (owner: "de ce e negru inauntru la buzunare?"). POCKET_GLOW (default 0.6): the pocket colour also as
    # emission, so the bake keeps it where the lamps do not reach; the frets get a little too.
    gl = float(os.environ.get("POCKET_GLOW", "0.6"))
    LL.new(mix(gold, mix(attr("pfret"), col, FRET_CU), LINE_COL), bsdf.inputs["Emission Color"])
    # POCKET_WALL_GLOW (default 2.0): more on the steep faces (1 - |normal z|), the walls the lamps miss
    geo = NN.new("ShaderNodeNewGeometry"); sn = NN.new("ShaderNodeSeparateXYZ"); LL.new(geo.outputs["Normal"], sn.inputs[0])
    steep = mth("SUBTRACT", 1.0, mth("ABSOLUTE", sn.outputs["Z"]))
    wg = float(os.environ.get("POCKET_WALL_GLOW", "2.0"))
    LL.new(mth("ADD", mth("MULTIPLY", inband, mth("ADD", gl, mth("MULTIPLY", steep, wg))), mth("ADD", mth("MULTIPLY", attr("pfret"), gl * 0.4), mth("MULTIPLY", gold, float(os.environ.get("LINE_GLOW", "0.5"))))), bsdf.inputs["Emission Strength"])
    LL.new(out_, bsdf.inputs["Base Color"])
set_mat(outside, material("Mahogany_outside", "proc", "attr:metal", 0.10, coat_w=0.0))   # lip sharp enough for the dotted ceiling spots of the reference; light coat: at 0.6 the concave bowl mirrored the lip all round as a grey veil (out/blender/probe_haze.py)
cm = bpy.data.materials.new("Gold"); cm.use_nodes = True
cb = next(x for x in cm.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
cb.inputs["Base Color"].default_value = GOLD; cb.inputs["Metallic"].default_value = 1; cb.inputs["Roughness"].default_value = 0.14   # sharper: dark and bright bands as on 5_turela
set_mat(tur, cm)

# pockets: lacquer in the colour of the number above (attribute "pocket": 0 red, 1 black, 2 green), satin gold rims and blades
pm = bpy.data.materials.new("Pockets"); pm.use_nodes = True; nt = pm.node_tree; n = nt.nodes; L = nt.links
pb = next(x for x in n if x.type == "BSDF_PRINCIPLED")
ap = n.new("ShaderNodeAttribute"); ap.attribute_name = "pocket"; ap.attribute_type = "GEOMETRY"
am = n.new("ShaderNodeAttribute"); am.attribute_name = "metal"; am.attribute_type = "GEOMETRY"
mr_ = n.new("ShaderNodeMapRange"); mr_.inputs[2].default_value = 2.0; L.new(ap.outputs["Fac"], mr_.inputs[0])
cr_ = n.new("ShaderNodeValToRGB"); cr_.color_ramp.interpolation = "CONSTANT"
srgb_ = lambda c: tuple(((x / 255 + 0.055) / 1.055) ** 2.4 for x in c) + (1,)
cr_.color_ramp.elements[0].color = srgb_((168, 10, 16)); cr_.color_ramp.elements[1].position = 0.9; cr_.color_ramp.elements[1].color = srgb_((8, 104, 40))
e_ = cr_.color_ramp.elements.new(0.4); e_.color = srgb_((14, 11, 11))
L.new(mr_.outputs[0], cr_.inputs[0])
mx_ = n.new("ShaderNodeMix"); mx_.data_type = "RGBA"; L.new(am.outputs["Fac"], mx_.inputs["Factor"])
L.new(cr_.outputs["Color"], mx_.inputs[6]); mx_.inputs[7].default_value = METAL_POCKET; L.new(mx_.outputs[2], pb.inputs["Base Color"])
# no metal: the pockets spin, so they are baked without reflections and a metallic gold would bake black (first try:
# p99 green 0.008). Diffuse satin gold, as the inside's own rings (Mahogany_inside cu_colour); the game's clear coat shines.
rr_ = n.new("ShaderNodeMapRange"); rr_.inputs[3].default_value = 0.35; rr_.inputs[4].default_value = 0.24
L.new(am.outputs["Fac"], rr_.inputs[0]); L.new(rr_.outputs[0], pb.inputs["Roughness"])
pb.inputs["Specular IOR Level"].default_value = 0.3
if pockets: set_mat(pockets, pm)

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
    for name, loc, lens, tgt in [("game", (0, -1.45, 2.7), 85, (0, 0, 0.05)), ("three_quarter", (0, -1.9, 1.35), 70, (0, 0, 0.05)),
                                 ("pockets", (0.05, -0.62, 0.34), 55, (0.0, -0.26, 0.02))]:      # close-up like 6_sectiune
        scn.camera = camera(name, loc, target=tgt, lens=lens)
        scn.render.filepath = os.path.join(out, f"prev_{name}.png"); bpy.ops.render.render(write_still=True)
        print("rendered", name)

if mode == "bake":
    scn.cycles.bake_type = "COMBINED"
    scn.camera = camera("game", (0, -1.45, 2.7), lens=85)
    scn.render.bake.view_from = "ACTIVE_CAMERA"     # highlights where the game's camera sees them
    import numpy as np
    SMAX = 4.0                                      # emissive strength in the GLB: the PNG holds radiance / SMAX
    # lamp reflections as on the reference (1_sus, 2/3_trei_sferturi): a ring of short spots on the gold lip, softer
    # streaks on the lacquered bowl just inside it and bars on the side wall. The outside never spins and the game's
    # camera is fixed, so they are painted into the baked radiance (UV is polar: angle = world angle, see PROF).
    GLINTS = int(os.environ.get("GLINTS", "0"))   # off: owner 2026-12-10 "hai sa stergem punctele luminoase" (20 = the try that was shown)
    def rn_at(i):                                                               # UV radius of PROF point i
        return 0.42 + 0.56 * lens[i] / lens[-1]
    def add_glints(px, size):
        g = (np.arange(size) + 0.5) / size
        u, v = np.meshgrid(g, g)                                                # Blender pixels run bottom-up: row = v
        rn = np.hypot(u - 0.5, v - 0.5) * 2; ang = np.arctan2(v - 0.5, u - 0.5)
        step = 2 * np.pi / GLINTS; d = (ang - 0.11) % step; d = np.minimum(d, step - d)
        add = np.zeros((size, size, 3), np.float32)
        def zone(i0, i1, aw, gain, col, rw=1.0):
            r0, r1 = rn_at(i0), rn_at(i1); c = (r0 + r1) / 2; w = abs(r1 - r0) / 2 * rw
            m = (np.exp(-((rn - c) / max(w, 1e-4)) ** 2) * np.exp(-(d / aw) ** 2)) ** 1.5 * gain   # point-like core, soft falloff
            add[...] += m[..., None] * np.array(col, np.float32)
        zone(13, 14, 0.028, 4.5, (1.0, 0.82, 0.5), 0.5)   # lip top (0.920-0.970 R): small warm spots (first try at full width read as white bars)
        zone(7, 9, 0.05, 1.1, (1.0, 0.72, 0.55))        # bowl lacquer just inside the lip (0.870-0.882 R)
        zone(24, 26, 0.025, 1.6, (1.0, 0.8, 0.6))       # side wall (z 0.101-0.020): vertical bars
        px[:, :3] += add.reshape(-1, 3)
        print("glints added:", GLINTS)
    parts = os.environ.get("PARTS", "inside,outside,turret,pockets").split(",")   # PARTS=outside: bake only that part (tuning)
    for o, size in [(inside, 2048), (outside, 2048), (tur, 1024), (pockets, 2048)]:
        if o is None: continue
        part = "pockets" if o is pockets else o.name.split("_")[1]
        if part not in parts: continue
        im = bpy.data.images.new(f"bake_{o.name}", size, size, float_buffer=True)
        for m in o.data.materials:
            t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        # the inside spins: baked reflections would turn with it (spots and arcs circling the cone).
        # Bake it without glossy light; the game draws its shine live (clearcoat in out/mahon3.mjs).
        scn.render.bake.use_pass_glossy = o is not inside and o is not pockets   # both spin
        bpy.ops.object.bake(type="COMBINED", margin=8, use_clear=True)
        im.filepath_raw = os.path.join(out, f"bake_{part}.exr"); im.file_format = "OPEN_EXR"; im.save()
        px = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)
        # soft shoulder on the brightest channel, same scale for all three: highlights roll off and keep their
        # copper hue (per channel they went cream-white, the lip near the camera read (203,197,185))
        if o is outside and GLINTS > 0: add_glints(px, size)
        L = px[:, :3]; KNEE = 0.7 if o is outside else 0.35; m = L.max(1, keepdims=True)   # rim: higher knee, it read dull (86,39,22) vs reference (175,119,93)
        mc = np.where(m > KNEE, KNEE + (m - KNEE) / (1 + (m - KNEE) / KNEE), m)
        L = L * (mc / np.maximum(m, 1e-6))
        v = np.clip(L / SMAX, 0, 1); v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)   # linear -> sRGB
        pn = bpy.data.images.new(f"png_{part}", size, size); pn.colorspace_settings.name = "sRGB"
        pn.pixels.foreach_set(np.concatenate([v, np.ones((len(v), 1), np.float32)], 1).ravel())
        pn.filepath_raw = os.path.join(out, f"bake_{part}.png"); pn.file_format = "PNG"; pn.save()
        print("radiance", part, "p50", np.percentile(px[:, :3], 50, 0).round(4), "p99", np.percentile(px[:, :3], 99, 0).round(3))
        print("baked", o.name)
    if LIVE_SHAPE:                                                          # the GLB keeps the live meshes: nothing to export
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "mahon3.blend")); print("saved"); sys.exit(0)
    for o in (inside, outside, tur, pockets):                               # back to file scale for export
        o.data.transform(Matrix.Scale(1 / S, 4))
    bpy.ops.object.select_all(action="DESELECT"); tur.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "turret.glb"), use_selection=True, export_apply=True)
    bpy.ops.object.select_all(action="DESELECT"); outside.select_set(True)          # the outside with the new diamonds
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "outside.glb"), use_selection=True, export_apply=True)
    bpy.ops.object.select_all(action="DESELECT"); pockets.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "pockets.glb"), use_selection=True, export_apply=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "mahon3.blend"))
    print("saved")
