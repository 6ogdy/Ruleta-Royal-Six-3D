"""List the small loose parts of each mesh: centre radius, angle, height, size, long-axis direction."""
import bpy, sys, math
import numpy as np
import bmesh

glb = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)

for o in bpy.data.objects:
    if o.type != "MESH" or o.name.startswith("geo1_turret"):
        continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    M = o.matrix_world
    seen = set(); isl = []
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
        isl.append(cur)
    groups = {}
    for i in isl:
        if len(i) > 60:
            continue
        co = np.array([M @ v.co for v in i])
        c = co.mean(0); r = math.hypot(c[0], c[1]); a = math.degrees(math.atan2(c[1], c[0])) % 360
        xy = co[:, :2] - c[:2]
        if len(xy) >= 2:
            w, vec = np.linalg.eigh(np.cov(xy.T)); major = vec[:, -1]
            axis = math.degrees(math.atan2(major[1], major[0])) % 180
            rel = (axis - a) % 180  # 0 = points to centre (radial), 90 = along the track
            length = float(np.ptp(xy @ major))
        else:
            rel = length = -1
        key = round(r, 2)
        groups.setdefault(key, []).append((round(a, 1), len(i), round(c[2], 4), round(np.ptp(co[:, 2]), 4), round(length, 4), round(rel, 0)))
    for k in sorted(groups):
        g = sorted(groups[k])
        print(o.name, "r=", k, "count", len(g))
        for row in g[:40]:
            print("   ang,verts,z,height,len,axis_vs_radial", row)
