# classlib.py - cloth / leather builders for the Dark Fantasy 3 class sets (Wizard, Rogue) on Rook's R15 body.
# Same frame as armor_lib / body.py: 1 unit = 1 stud, Z up, avatar faces -Y, avatar LEFT = +X.
# Cloth is built as parametric surfaces (rows u down the garment, columns v around it): the radius per sample comes
# from a ray to the body, then a 2D convex hull per row so the cloth drapes across gaps (armpits, between the legs)
# instead of shrink-wrapping, then folds / hem tears, then a thin solidify. UVs come from arc length, in studs.
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector as V
from mathutils.kdtree import KDTree
import armor_lib as AL

PH = os.environ.get("DF3_PH", "C:/Users/Chandler/df3_dl/ph")


# ------------------------------------------------------------------------------------------------ geometry
def hull_radius(R, th):
    """per-row convex hull: R (nv,) radii at angles th (nv,), returns hull radius at the same angles"""
    pts = np.stack([R * np.cos(th), R * np.sin(th)], 1)
    order = np.lexsort((pts[:, 1], pts[:, 0]))
    P = pts[order]

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in P[::-1]:
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    H = np.array(lo[:-1] + up[:-1])
    out = np.zeros_like(R)
    for k, t in enumerate(th):
        d = np.array([math.cos(t), math.sin(t)])
        best = 0.0
        for i in range(len(H)):
            a, b = H[i], H[(i + 1) % len(H)]
            e = b - a
            den = d[0] * e[1] - d[1] * e[0]
            if abs(den) < 1e-9:
                continue
            s = (a[0] * e[1] - a[1] * e[0]) / den
            w = (a[0] * d[1] - a[1] * d[0]) / den
            if s > 0 and -1e-6 <= w <= 1 + 1e-6:
                best = max(best, s)
        out[k] = best if best > 0 else R[k]
    return out


def ray_radius(bvh, o, d, far=3.0, default=np.nan):
    hit = bvh.ray_cast(V(o), V(d), far)
    return hit[3] if hit[0] is not None else default


def grid_mesh(name, P, closed_v, coll, uv_scale=1.0, thick=0.03, mat_idx=None):
    """P: (nu, nv, 3). Quad grid -> mesh with arc-length UVs (studs * uv_scale) + solidify (applied)."""
    nu, nv = P.shape[:2]
    verts = [tuple(p) for row in P for p in row]
    faces = []
    jr = range(nv) if closed_v else range(nv - 1)
    for i in range(nu - 1):
        for j in jr:
            j2 = (j + 1) % nv
            faces.append((i * nv + j, i * nv + j2, (i + 1) * nv + j2, (i + 1) * nv + j))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    # arc-length UVs: u along rows (down), v around
    su = np.zeros((nu, nv))
    su[1:] = np.cumsum(np.linalg.norm(P[1:] - P[:-1], axis=2), 0)
    Pv = np.concatenate([P, P[:, :1]], 1) if closed_v else P
    sv = np.zeros((nu, Pv.shape[1]))
    sv[:, 1:] = np.cumsum(np.linalg.norm(Pv[:, 1:] - Pv[:, :-1], axis=2), 1)
    svm = sv.mean(0)
    uvl = me.uv_layers.new(name="UVMap")
    for f, poly in zip(faces, me.polygons):
        for li, vi in zip(poly.loop_indices, poly.vertices):
            i, j = divmod(vi, nv)
            jj = j
            # the closing seam column uses the wrapped arc length
            if closed_v and j == 0 and any(divmod(x, nv)[1] == nv - 1 for x in poly.vertices):
                jj = nv
            uvl.data[li].uv = (svm[jj] * uv_scale, -su[i, min(j, nv - 1)] * uv_scale)
    ob = AL.new_object(name, me, coll)
    if thick:
        s = ob.modifiers.new("Thick", "SOLIDIFY")
        s.thickness = thick
        s.offset = 1.0
        s.use_even_offset = True
        AL.apply_mods(ob)
    ob.data.shade_smooth()
    return ob


def cube_uv(ob, size=1.0):
    """world-scale box UVs for pieces built without a param grid"""
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    bm = bmesh.new()
    bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for lp in f.loops:
            c = lp.vert.co
            a, b = [(1, 2), (0, 2), (0, 1)][ax]
            lp[uvl].uv = (c[a] / size, c[b] / size)
    bm.to_mesh(me)
    bm.free()


def fold_field(seed, n=7, base_freq=7):
    rnd = random.Random(seed)
    waves = [(rnd.randint(base_freq - 3, base_freq + 5), rnd.uniform(0, 6.28), rnd.uniform(0.4, 1.0), rnd.uniform(-1.5, 1.5))
             for _ in range(n)]
    tot = sum(w[2] for w in waves)

    def f(theta, u):
        return sum(a * math.sin(k * theta + ph + drift * u) for k, ph, a, drift in waves) / tot
    return f


def tear_field(seed, count, width=(0.04, 0.10), depth=(0.10, 0.32)):
    """hem tears: narrow V notches around the hem (angle in radians -> extra hem lift in studs)"""
    rnd = random.Random(seed)
    tears = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(*width), rnd.uniform(*depth)) for _ in range(count)]
    rough = [(rnd.randint(9, 40), rnd.uniform(0, 6.28), rnd.uniform(0.006, 0.02)) for _ in range(6)]

    def f(theta):
        lift = sum(a * (0.5 + 0.5 * math.sin(k * theta + ph)) for k, ph, a in rough)
        for c, w, d in tears:
            dd = abs((theta - c + math.pi) % (2 * math.pi) - math.pi)
            if dd < w:
                lift += d * (1 - dd / w) ** 1.5
        return lift
    return f


# ------------------------------------------------------------------------------------------------ skinning
def bone_of(body):
    """dominant bone per body vertex + full weight dicts"""
    names = {g.index: g.name for g in body.vertex_groups}
    W = []
    for v in body.data.vertices:
        W.append({names[g.group]: g.weight for g in v.groups if g.weight > 0.01})
    return W


class Skinner:
    """copy weights from the nearest body vertex, optionally restricted to a bone set (so a bell sleeve never takes
    the thigh's weights)"""

    def __init__(self, body):
        self.W = bone_of(body)
        self.co = [body.matrix_world @ v.co for v in body.data.vertices]
        self.trees = {}

    def tree(self, bones):
        key = tuple(sorted(bones)) if bones else None
        if key not in self.trees:
            idx = [i for i, w in enumerate(self.W) if w and (key is None or max(w, key=w.get) in key)]
            kd = KDTree(len(idx))
            for k, i in enumerate(idx):
                kd.insert(self.co[i], k)
            kd.balance()
            self.trees[key] = (kd, idx)
        return self.trees[key]

    def weights(self, p, bones=None, k=6):
        kd, idx = self.tree(bones)
        acc = {}
        res = kd.find_n(V(p), k)
        for co, kk, d in res:
            w = self.W[idx[kk]]
            f = 1.0 / (d + 0.03) ** 2
            for b, x in w.items():
                if bones is None or b in bones:
                    acc[b] = acc.get(b, 0) + x * f
        s = sum(acc.values()) or 1
        return {b: x / s for b, x in acc.items() if x / s > 0.02}

    def apply(self, ob, rig, bones=None, fn=None):
        """fn(p) -> dict overrides the lookup (custom skirt / sleeve weights); may return None to fall back"""
        ob.vertex_groups.clear()
        groups = {}
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            w = fn(p) if fn else None
            if w is None:
                w = self.weights(p, bones)
            s = sum(w.values()) or 1
            for b, x in w.items():
                g = groups.get(b) or ob.vertex_groups.new(name=b)
                groups[b] = g
                g.add([v.index], x / s, "REPLACE")
        AL.bind(ob, rig)


def rigid(ob, rig, bone):
    AL.rigid_to(ob, bone)
    AL.bind(ob, rig)


# ------------------------------------------------------------------------------------------------ scanned materials
def _img(path, colour=True):
    im = bpy.data.images.load(path, check_existing=True)
    if not colour:
        im.colorspace_settings.name = "Non-Color"
    return im


def mat_scan(name, tex, scale=1.0, tint=(1, 1, 1), hsv=(0.5, 1.0, 1.0), rough_add=0.0, normal=0.8,
             mud=0.0, mud_h=0.9, scorch=0.0, wear=0.0, wear_col=None, grime=0.35, sheen=0.0, metal=0.0,
             emit=None):
    """Poly Haven scan set (Diffuse / Rough / nor_gl / AO) on the UVs, graded, with:
    cavity grime, edge wear (pale), mud rising from the ground (rest z < mud_h), scorch on hems (rest z), sheen for cloth.
    """
    d = os.path.join(PH, tex)
    m = AL.new_mat(name)
    p = AL.principled(m)
    uv = AL.N(m, "ShaderNodeUVMap", -1700, 0)
    uv.uv_map = "UVMap"
    mp = AL.N(m, "ShaderNodeMapping", -1550, 0)
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    AL.L(m, uv.outputs[0], mp.inputs["Vector"])

    def tx(fn, y, colour=True):
        t = AL.N(m, "ShaderNodeTexImage", -1350, y)
        t.image = _img(os.path.join(d, fn), colour)
        AL.L(m, mp.outputs[0], t.inputs["Vector"])
        return t
    dif = tx("Diffuse.jpg", 300)
    rgh = tx("Rough.jpg", 0, False)
    nor = tx("nor_gl.jpg", -300, False)
    ao = tx("AO.jpg", -600, False) if os.path.exists(os.path.join(d, "AO.jpg")) else None
    hs = AL.N(m, "ShaderNodeHueSaturation", -1050, 300)
    hs.inputs["Hue"].default_value, hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = hsv
    AL.L(m, dif.outputs["Color"], hs.inputs["Color"])
    col = AL.mixc(m, 1.0, hs.outputs[0], tint, -900, 300)
    mm = col.node
    mm.blend_type = "MULTIPLY"
    rest = AL.attr(m, "rest", -1350, -900).outputs["Vector"]
    cav = AL.attr(m, "cavity", -1350, -1050).outputs["Fac"]
    wr = AL.attr(m, "wear", -1350, -1200).outputs["Fac"]
    n1 = AL.noise(m, rest, 3.0, -1100, -900, detail=5)
    n2 = AL.noise(m, rest, 14.0, -1100, -1100, detail=3)
    # macro value variation (breaks repeats), AO multiply
    col = AL.mixc(m, AL.maprange(m, n1, 0.3, 0.7, 0, 0.45, -900, 100), col, (0.0, 0.0, 0.0), -750, 300)
    # vertical water / grime streaks (stretched noise in rest space)
    stk = AL.stretched_noise(m, rest, 9.0, (6.0, 6.0, 0.6), -1100, -1300)
    col = AL.mixc(m, AL.maprange(m, stk, 0.55, 0.75, 0, grime * 0.6, -900, -1300), col, (0.02, 0.018, 0.016), -700, 250)
    if ao:
        a = AL.mixc(m, 1.0, col, ao.outputs["Color"], -600, 300)
        a.node.blend_type = "MULTIPLY"
        col = a
    if grime:
        col = AL.mixc(m, AL.maprange(m, cav, 0.05, 0.5, 0, grime, -750, -1050), col, (0.012, 0.010, 0.010), -450, 300)
    if wear:
        wc = wear_col or (0.30, 0.27, 0.24)
        wm = AL.maprange(m, AL.mathn(m, "MULTIPLY", wr, AL.maprange(m, n2, 0.35, 0.65, 0.3, 1.7, -900, -1250), -750, -1250),
                         0.25, 0.7, 0, wear, -600, -1250)
        col = AL.mixc(m, wm, col, wc, -300, 300)
    sep = AL.N(m, "ShaderNodeSeparateXYZ", -1100, -1400)
    AL.L(m, rest, sep.inputs[0])
    rgh_out = AL.mathn(m, "ADD", rgh.outputs["Color"], rough_add, -900, 0, clamp=True)
    if mud:
        mmask = AL.mathn(m, "MULTIPLY", AL.maprange(m, sep.outputs["Z"], mud_h, 0.05, 0, 1, -900, -1400),
                         AL.maprange(m, AL.noise(m, rest, 5.0, -1100, -1550, detail=6), 0.35, 0.6, 0.2, 1.4, -900, -1550),
                         -750, -1450)
        mmask = AL.mathn(m, "MULTIPLY", mmask, mud, -600, -1450, clamp=True)
        col = AL.mixc(m, mmask, col, (0.035, 0.026, 0.018), -150, 300)
        rgh_out = AL.mathn(m, "ADD", rgh_out, AL.mathn(m, "MULTIPLY", mmask, 0.15, -450, -1450), -300, 0, clamp=True)
    if scorch:
        # scorch: burnt, near-black hem band with a ragged top edge (rest z under ~0.75)
        sm = AL.mathn(m, "MULTIPLY", AL.maprange(m, AL.mathn(m, "ADD", sep.outputs["Z"],
                      AL.mathn(m, "MULTIPLY", AL.noise(m, rest, 7.0, -1100, -1700, detail=6), 0.5, -950, -1700), -800, -1700),
                      0.85, 0.45, 0, 1, -650, -1700), scorch, -500, -1700, clamp=True)
        col = AL.mixc(m, sm, col, (0.010, 0.007, 0.006), 0, 300)
    AL.L(m, col, p.inputs["Base Color"])
    AL.L(m, rgh_out, p.inputs["Roughness"])
    nm = AL.N(m, "ShaderNodeNormalMap", -900, -300)
    nm.inputs["Strength"].default_value = normal
    AL.L(m, nor.outputs["Color"], nm.inputs["Color"])
    AL.L(m, nm.outputs[0], p.inputs["Normal"])
    if sheen:
        p.inputs["Sheen Weight"].default_value = sheen
        p.inputs["Sheen Roughness"].default_value = 0.6
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = emit[0] + (1.0,)
        p.inputs["Emission Strength"].default_value = emit[1]
    return m


def mat_glass(name, tint, liquid=None, strength=0.0):
    m = AL.new_mat(name)
    p = AL.principled(m)
    p.inputs["Base Color"].default_value = tint + (1,)
    p.inputs["Roughness"].default_value = 0.12
    p.inputs["Transmission Weight"].default_value = 0.9
    p.inputs["IOR"].default_value = 1.47
    if liquid:
        p.inputs["Emission Color"].default_value = liquid + (1,)
        p.inputs["Emission Strength"].default_value = strength
    return m


# ------------------------------------------------------------------------------------------------ small builders
def box(bm, c, size, frame=None, bevel=0.0, mat=0):
    """oriented box (centre c, size (x,y,z), frame = (t, b, n) axes) appended to bm"""
    t, b, n = frame or (V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)))
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    vs = [bm.verts.new(c + t * sx * hx + b * sy * hy + n * sz * hz)
          for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    idx = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    fs = []
    for q in idx:
        f = bm.faces.new([vs[i] for i in q])
        f.material_index = mat
        fs.append(f)
    return vs, fs


def bm_finish(name, bm, coll, mats, bevel=0.0, smooth=True, subd=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = AL.bm_object(name, bm, coll, smooth=smooth)
    for m in mats:
        ob.data.materials.append(m)
    if bevel:
        bv = ob.modifiers.new("Bevel", "BEVEL")
        bv.width = bevel
        bv.segments = 2
        bv.limit_method = "ANGLE"
        AL.apply_mods(ob)
    if subd:
        s = ob.modifiers.new("Subd", "SUBSURF")
        s.levels = s.render_levels = subd
        AL.apply_mods(ob)
    return ob


def chain(bm, pts, link=0.05, wire=0.012, mat=0):
    """torus chain links along a polyline, alternating 90 degrees"""
    path = [V(p) for p in pts]
    L = sum((path[i + 1] - path[i]).length for i in range(len(path) - 1))
    n = max(2, int(L / (link * 1.5)))
    for k in range(n):
        s = (k + 0.5) / n * L
        acc = 0.0
        for i in range(len(path) - 1):
            seg = (path[i + 1] - path[i]).length
            if acc + seg >= s:
                p = path[i].lerp(path[i + 1], (s - acc) / seg)
                d = (path[i + 1] - path[i]).normalized()
                break
            acc += seg
        t, b, nn = AL.frame_from(d)
        ax1 = t if k % 2 == 0 else b
        ring = []
        seg_n, tube_n = 10, 5
        for a in range(seg_n):
            th = 2 * math.pi * a / seg_n
            cen = p + d * math.sin(th) * link * 0.75 + ax1 * math.cos(th) * link * 0.45
            radial = (d * math.sin(th) * 0.75 + ax1 * math.cos(th) * 0.45).normalized()
            other = radial.cross(d.cross(ax1).normalized()).normalized()
            ring.append([bm.verts.new(cen + (radial * math.cos(2 * math.pi * q / tube_n) +
                                             d.cross(ax1).normalized() * math.sin(2 * math.pi * q / tube_n)) * wire)
                         for q in range(tube_n)])
        for a in range(seg_n):
            A, B = ring[a], ring[(a + 1) % seg_n]
            for q in range(tube_n):
                f = bm.faces.new((A[q], B[q], B[(q + 1) % tube_n], A[(q + 1) % tube_n]))
                f.material_index = mat
                f.smooth = True


def tube(bm, pts, radii, seg=10, mat=0, cap=True, noise_amp=0.0, seed=0):
    """generalised cylinder along pts (bent staff, scroll case, roots)"""
    rnd = random.Random(seed)
    pts = [V(p) for p in pts]
    rings = []
    prev_x = None
    for k, p in enumerate(pts):
        d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        x = V((1, 0, 0)) if prev_x is None else prev_x
        x = (x - d * x.dot(d))
        if x.length < 1e-4:
            x = V((0, 1, 0)) - d * d.y
        x.normalize()
        prev_x = x
        y = d.cross(x)
        r = radii[k] if hasattr(radii, "__len__") else radii
        ring = []
        for a in range(seg):
            th = 2 * math.pi * a / seg
            rr = r * (1 + noise_amp * (rnd.random() - 0.5) * 2)
            ring.append(bm.verts.new(p + (x * math.cos(th) + y * math.sin(th)) * rr))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for a in range(seg):
            f = bm.faces.new((rings[k][a], rings[k][(a + 1) % seg], rings[k + 1][(a + 1) % seg], rings[k + 1][a]))
            f.material_index = mat
            f.smooth = True
    if cap:
        bm.faces.new(list(reversed(rings[0]))).material_index = mat
        bm.faces.new(rings[-1]).material_index = mat
    return rings
