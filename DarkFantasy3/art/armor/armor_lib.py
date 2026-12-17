# armor_lib.py - helpers for build_armor.py (Dark Fantasy 3 armour sets on a realistic R15 body).
# 1 Blender unit = 1 stud. Z up, the avatar FACES -Y, its LEFT side is +X (same frame as the kit's Seraph build:
# Roblox avatar frame (X right, Y up, faces -Z) -> blender (x, y, z) = (-X, Z, Y)).
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))


# ------------------------------------------------------------------------------------------------ scene / object utils
def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.metaballs, bpy.data.armatures,
                 bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for x in list(coll):
            coll.remove(x)


def collection(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def new_object(name, data, coll=None):
    ob = bpy.data.objects.new(name, data)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def bm_object(name, bm, coll=None, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    return new_object(name, me, coll)


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    me.name = ob.name
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return ob


def join(obs, name):
    obs = [o for o in obs if o is not None]
    if len(obs) == 1:
        obs[0].name = name
        return obs[0]
    with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs,
                                   selected_editable_objects=obs):
        assert bpy.ops.object.join() == {"FINISHED"}
    obs[0].name = name
    return obs[0]


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def lerp(a, b, t):
    return V(a).lerp(V(b), t)


def mirror_x(p):
    return V((-p[0], p[1], p[2]))


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ metaball masses
MB_K = 1.0 / 0.575  # stiffness 2, threshold 0.6: a lone element's surface sits at 0.575 x radius


def aim_quat(a, b):
    """rotation that turns +Y toward the a->b direction"""
    return V((0, 1, 0)).rotation_difference((V(b) - V(a)).normalized())


def metaball_mesh(name, masses, res):
    """masses: (centre, semi-axes (x, y along aim, z), aim (a, b) or None)"""
    mb = bpy.data.metaballs.new(name)
    mb.resolution = mb.render_resolution = res
    mb.threshold = 0.6
    for c, semi, aim in masses:
        el = mb.elements.new(type="ELLIPSOID")
        el.co = V(c)
        el.radius = MB_K
        el.stiffness = 2.0
        el.size_x, el.size_y, el.size_z = semi
        if aim:
            el.rotation = aim_quat(*aim)
    ob = new_object(name + "_mb", mb)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(ob)
    bpy.data.metaballs.remove(mb)
    return new_object(name, me)


def remesh(ob, voxel, tri_budget, smooth_iters=3):
    rm = ob.modifiers.new("Voxel", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel
    rm.adaptivity = 0.0
    sm = ob.modifiers.new("Soften", "LAPLACIANSMOOTH")
    sm.lambda_factor = 0.5
    sm.iterations = smooth_iters
    sm.use_volume_preserve = True
    apply_mods(ob)
    dec = ob.modifiers.new("Budget", "DECIMATE")
    dec.ratio = min(1.0, tri_budget / max(tris(ob), 1))
    apply_mods(ob)
    ob.data.shade_smooth()
    return ob


def bvh_of(ob):
    me = ob.data
    return BVHTree.FromPolygons([ob.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])


# ------------------------------------------------------------------------------------------------ shells
def blur(a, closed_v, passes):
    for _ in range(passes):
        b = a.copy()
        b[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4
        if closed_v:
            b = (np.roll(b, 1, 1) + 2 * b + np.roll(b, -1, 1)) / 4
        else:
            b[:, 1:-1] = (b[:, :-2] + 2 * b[:, 1:-1] + b[:, 2:]) / 4
        a = b
    return a


def dense(n, edge=(0.03, 0.065)):
    """parameter samples in 0..1 with two extra rows tight to each edge (they carry the rolled rim)"""
    mid = list(np.linspace(0.11, 0.89, max(n, 2)))
    return [0.0, edge[0], edge[1]] + mid + [1 - edge[1], 1 - edge[0], 1.0]


class Shell:
    """A plate wrapped onto the body: rays from origin(u, v) along dir(u, v) find the body surface, the radius field
    is smoothed convex, pushed out by a gap, and the plate is built as a closed solid (inner face, outer face, walls).
    u runs along the plate, v across (v may be closed). shape(u, v) adds outward relief to the outer face only."""

    def __init__(self, bvh, origin, direction, us, vs, gap, thick, closed_v=False, shape=None, rim=0.016,
                 smooth=4, grow=None, rfun=None, rmin=None, far=4.0, outlier=1.8):
        self.us, self.vs, self.closed_v = list(us), list(vs), closed_v
        nu, nv = len(us), len(vs)
        O = np.zeros((nu, nv, 3))
        D = np.zeros((nu, nv, 3))
        R = np.full((nu, nv), np.nan)
        for i, u in enumerate(us):
            for j, v in enumerate(vs):
                o, d = V(origin(u, v)), V(direction(u, v)).normalized()
                O[i, j], D[i, j] = o, d
                hit = bvh.ray_cast(o, d, far)
                if hit[0] is not None:
                    R[i, j] = hit[3]
        # a ray that slips past the limb hits a far body part (thigh, other shoulder): treat it as a miss
        if not np.isnan(R).all():
            med = np.nanmedian(R)
            R[R > med * outlier + 0.10] = np.nan
        if rfun:
            for i, u in enumerate(us):
                for j, v in enumerate(vs):
                    R[i, j] = rfun(u, v, R[i, j], V(D[i, j]))
        if np.isnan(R).all():
            raise ValueError("shell found no body surface")
        # fill misses from the nearest valid sample along u, then along v
        for j in range(nv):
            col = R[:, j]
            ok = np.where(~np.isnan(col))[0]
            if len(ok):
                for i in range(nu):
                    if np.isnan(col[i]):
                        col[i] = col[ok[np.argmin(abs(ok - i))]]
        for i in range(nu):
            row = R[i]
            ok = np.where(~np.isnan(row))[0]
            for j in range(nv):
                if np.isnan(row[j]):
                    row[j] = row[ok[np.argmin(abs(ok - j))]] if len(ok) else np.nanmean(R)
        raw = R.copy()
        if smooth:
            R = np.maximum(raw, blur(R, closed_v, smooth))
            R = np.maximum(blur(R, closed_v, 2), raw)
        if rmin is not None:
            R = np.maximum(R, rmin)
        R = R + gap
        if grow:
            R = R + np.array([[grow(u, v) for v in vs] for u in us])
        # outward relief: rolled rim on the border rows + shape
        H = np.full((nu, nv), thick)
        for i in range(nu):
            for j in range(nv):
                db = min(i, nu - 1 - i)
                if not closed_v:
                    db = min(db, j, nv - 1 - j)
                if db <= 1:
                    H[i, j] += rim
                elif db == 2:
                    H[i, j] += rim * 0.15
                if shape:
                    H[i, j] += shape(us[i], vs[j])
        self.O, self.D, self.R, self.H = O, D, R, H
        self.Pin = O + D * R[..., None]
        self.Pout = O + D * (R + H)[..., None]

    def mesh(self, bm, mat=0, matfn=None):
        nu, nv = len(self.us), len(self.vs)
        vin = [[bm.verts.new(self.Pin[i, j]) for j in range(nv)] for i in range(nu)]
        vout = [[bm.verts.new(self.Pout[i, j]) for j in range(nv)] for i in range(nu)]
        faces = []
        jr = range(nv) if self.closed_v else range(nv - 1)
        for i in range(nu - 1):
            for j in jr:
                j2 = (j + 1) % nv
                fo = bm.faces.new((vout[i][j], vout[i + 1][j], vout[i + 1][j2], vout[i][j2]))
                fo.material_index = mat
                if matfn:
                    vc = (self.vs[j] + (self.vs[j2] if j2 > j else self.vs[j2] + 1.0)) / 2
                    k = matfn((self.us[i] + self.us[i + 1]) / 2, vc % 1.0 if self.closed_v else vc)
                    if k is not None:
                        fo.material_index = k
                fi = bm.faces.new((vin[i][j], vin[i][j2], vin[i + 1][j2], vin[i + 1][j]))
                fi.material_index = mat
        for j in jr:  # walls at u = 0 and u = 1
            j2 = (j + 1) % nv
            faces.append(bm.faces.new((vout[0][j], vout[0][j2], vin[0][j2], vin[0][j])))
            faces.append(bm.faces.new((vout[-1][j], vin[-1][j], vin[-1][j2], vout[-1][j2])))
        if not self.closed_v:
            for i in range(nu - 1):
                faces.append(bm.faces.new((vout[i][0], vin[i][0], vin[i + 1][0], vout[i + 1][0])))
                faces.append(bm.faces.new((vout[i][-1], vout[i + 1][-1], vin[i + 1][-1], vin[i][-1])))
        for f in faces:
            f.material_index = mat
        return faces

    def _interp(self, A, u, v):
        us, vs = self.us, self.vs
        i = int(np.clip(np.searchsorted(us, u) - 1, 0, len(us) - 2))
        a = (u - us[i]) / (us[i + 1] - us[i])
        if self.closed_v:
            vv = v % 1.0
            vext = list(vs) + [vs[0] + 1.0]
            j = int(np.clip(np.searchsorted(vext, vv) - 1, 0, len(vs) - 1))
            b = (vv - vext[j]) / (vext[j + 1] - vext[j])
            j2 = (j + 1) % len(vs)
        else:
            j = int(np.clip(np.searchsorted(vs, v) - 1, 0, len(vs) - 2))
            b = (v - vs[j]) / (vs[j + 1] - vs[j])
            j2 = j + 1
        p = A[i, j] * (1 - a) * (1 - b) + A[i + 1, j] * a * (1 - b) + A[i, j2] * (1 - a) * b + A[i + 1, j2] * a * b
        return V(p)

    def at(self, u, v, lift=0.0):
        """point on the outer face, its outward normal, the u and v tangents"""
        e = 1e-3
        p = self._interp(self.Pout, u, v)
        tu = (self._interp(self.Pout, min(u + e, 1), v) - self._interp(self.Pout, max(u - e, 0), v)).normalized()
        tv = (self._interp(self.Pout, u, v + e) - self._interp(self.Pout, u, v - e)).normalized()
        n = tu.cross(tv).normalized()
        if n.dot(self._interp(self.D, u, v)) < 0:
            n = -n
        return p + n * lift, n, tu, tv

    def strip(self, bm, u0, u1, v0, v1, lift, th, nu=10, nv=40, mat=0, uv_layer=None, glyph_h=None):
        """a thin inlay band lying on the outer face (for rune strips); UV u runs along v in glyph units"""
        U = np.linspace(u0, u1, nu)
        Vv = np.linspace(v0, v1, nv)
        P = [[self.at(u, v, lift) for v in Vv] for u in U]
        top = [[bm.verts.new(p + n * th) for (p, n, _, _) in row] for row in P]
        bot = [[bm.verts.new(p) for (p, n, _, _) in row] for row in P]
        # arc length along v (middle row) for glyph-scaled UVs
        mid = P[nu // 2]
        s = [0.0]
        for k in range(1, nv):
            s.append(s[-1] + (mid[k][0] - mid[k - 1][0]).length)
        width = (P[-1][nv // 2][0] - P[0][nv // 2][0]).length
        gh = glyph_h or width
        faces = []
        for i in range(nu - 1):
            for j in range(nv - 1):
                f = bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
                f.material_index = mat
                faces.append((f, [(s[j] / gh, i / (nu - 1)), (s[j] / gh, (i + 1) / (nu - 1)),
                                  (s[j + 1] / gh, (i + 1) / (nu - 1)), (s[j + 1] / gh, i / (nu - 1))]))
                g = bm.faces.new((bot[i][j], bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j]))
                g.material_index = mat
        for j in range(nv - 1):
            for (a, b) in ((0, 0), (nu - 1, nu - 1)):
                f = bm.faces.new((top[a][j], top[a][j + 1], bot[a][j + 1], bot[a][j]) if a == 0 else
                                 (top[a][j], bot[a][j], bot[a][j + 1], top[a][j + 1]))
                f.material_index = mat
        for i in range(nu - 1):
            for j in (0, nv - 1):
                f = bm.faces.new((top[i][j], bot[i][j], bot[i + 1][j], top[i + 1][j]) if j == 0 else
                                 (top[i][j], top[i + 1][j], bot[i + 1][j], bot[i][j]))
                f.material_index = mat
        if uv_layer is not None:
            for f, uvs in faces:
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv
        return faces


def axial(a, b, t, front=V((0, -1, 0)), theta=None, bend=None):
    """origin/direction functions for a shell around the a->b axis: t(u, v) = fraction along a->b, theta(u, v) in degrees,
    0 = front, +90 = toward +X (the avatar's left)"""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    f = (front - d * front.dot(d)).normalized()
    s = d.cross(f).normalized()
    if s.x < 0:
        s = -s

    def origin(u, v):
        return a + (b - a) * t(u, v)

    def direction(u, v):
        th = math.radians(theta(u, v))
        dd = f * math.cos(th) + s * math.sin(th)
        if bend:
            dd = dd + d * bend(u, v)
        return dd.normalized()
    return origin, direction


def spherical(c, up=V((0, 0, 1)), front=V((0, -1, 0)), phi_of_u=None, theta_of_v=None):
    """origin/direction for a dome around c: phi from up (deg), theta 0 = front, +90 = toward +X"""
    c, up = V(c), V(up).normalized()
    f = (front - up * front.dot(up)).normalized()
    s = up.cross(f).normalized()
    if s.x < 0:
        s = -s

    def origin(u, v):
        return c

    def direction(u, v):
        ph, th = math.radians(phi_of_u(u)), math.radians(theta_of_v(v))
        return (up * math.cos(ph) + (f * math.cos(th) + s * math.sin(th)) * math.sin(ph)).normalized()
    return origin, direction


# ------------------------------------------------------------------------------------------------ ornaments
def frame_from(n, t=None):
    n = V(n).normalized()
    t = V(t) if t is not None else (V((0, 0, 1)) if abs(n.z) < 0.9 else V((1, 0, 0)))
    t = (t - n * t.dot(n)).normalized()
    b = n.cross(t)
    return t, b, n


def rivet(bm, p, n, r=0.026, h=0.016, mat=0, seg=8):
    t, b, n = frame_from(n)
    rings = []
    for k, (rr, hh) in enumerate(((r, -0.01), (r, 0.0), (r * 0.8, h * 0.7), (r * 0.4, h))):
        rings.append([bm.verts.new(p + n * hh + (t * math.cos(a) + b * math.sin(a)) * rr)
                      for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    top = bm.verts.new(p + n * h * 1.05)
    out = []
    for k in range(len(rings) - 1):
        for j in range(seg):
            out.append(bm.faces.new((rings[k][j], rings[k][(j + 1) % seg], rings[k + 1][(j + 1) % seg], rings[k + 1][j])))
    for j in range(seg):
        out.append(bm.faces.new((rings[-1][j], rings[-1][(j + 1) % seg], top)))
    out.append(bm.faces.new(list(reversed(rings[0]))))
    for f in out:
        f.material_index = mat
        f.smooth = True
    return out


def lathe(bm, p, axis, profile, seg=16, mat=0, ref=None, smooth=True, cap=True):
    """profile: [(radius, height)] bottom to top around axis at p"""
    t, b, n = frame_from(axis, ref)
    rings = []
    for (rr, hh) in profile:
        if rr < 1e-5:
            rings.append([bm.verts.new(p + n * hh)])
        else:
            rings.append([bm.verts.new(p + n * hh + (t * math.cos(a) + b * math.sin(a)) * rr)
                          for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    out = []
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        if len(A) == 1:
            for j in range(seg):
                out.append(bm.faces.new((A[0], B[(j + 1) % seg], B[j])) if False else bm.faces.new((A[0], B[j], B[(j + 1) % seg])) if False else bm.faces.new((B[j], A[0], B[(j + 1) % seg])))
        elif len(B) == 1:
            for j in range(seg):
                out.append(bm.faces.new((A[j], A[(j + 1) % seg], B[0])))
        else:
            for j in range(seg):
                out.append(bm.faces.new((A[j], A[(j + 1) % seg], B[(j + 1) % seg], B[j])))
    if cap and len(rings[0]) > 1:
        out.append(bm.faces.new(list(reversed(rings[0]))))
    if cap and len(rings[-1]) > 1:
        out.append(bm.faces.new(rings[-1]))
    for f in out:
        f.material_index = mat
        f.smooth = smooth
    return out


def crystal(bm, base, d, L, r, sides=6, seed=0, mat=0, sink=0.06, flat=True, squash=1.0, ref=None):
    """faceted crystal shard: a jittered prism with a pointed apex, base sunk below the surface"""
    rnd = random.Random(seed)
    t, b, n = frame_from(d, ref)
    prof = [(-sink, 0.62), (0.10, 1.0), (0.62, 0.86 + rnd.uniform(-0.06, 0.06)), (0.80, 0.55)]
    rings = []
    rot0 = rnd.uniform(0, math.pi)
    jit = [rnd.uniform(0.82, 1.12) for _ in range(sides)]
    for (h, s) in prof:
        ring = []
        for k in range(sides):
            a = rot0 + 2 * math.pi * k / sides
            rr = r * s * jit[k] * (1 + rnd.uniform(-0.04, 0.04))
            ring.append(bm.verts.new(base + n * (h * L) + t * math.cos(a) * rr + b * math.sin(a) * rr * squash))
        rings.append(ring)
    apex = bm.verts.new(base + n * L + (t * rnd.uniform(-1, 1) + b * rnd.uniform(-1, 1)) * r * 0.12)
    out = []
    for k in range(len(rings) - 1):
        for j in range(sides):
            out.append(bm.faces.new((rings[k][j], rings[k][(j + 1) % sides], rings[k + 1][(j + 1) % sides], rings[k + 1][j])))
    for j in range(sides):
        out.append(bm.faces.new((rings[-1][j], rings[-1][(j + 1) % sides], apex)))
    out.append(bm.faces.new(list(reversed(rings[0]))))
    for f in out:
        f.material_index = mat
        f.smooth = not flat
    return out


def gem(bm, p, n, w, h, depth, mat=0, ref=None, sides=8):
    """a cut gem (elongated bipyramid with a table) standing on the surface"""
    t, b, n = frame_from(n, ref)
    girdle = [bm.verts.new(p + n * depth * 0.45 + t * math.cos(a) * w + b * math.sin(a) * h)
              for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    table = [bm.verts.new(p + n * depth + t * math.cos(a) * w * 0.5 + b * math.sin(a) * h * 0.5)
             for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    culet = bm.verts.new(p - n * depth * 0.2)
    out = []
    for j in range(sides):
        j2 = (j + 1) % sides
        out.append(bm.faces.new((girdle[j], girdle[j2], table[j2], table[j])))
        out.append(bm.faces.new((girdle[j2], girdle[j], culet)))
    out.append(bm.faces.new(table))
    for f in out:
        f.material_index = mat
        f.smooth = False
    return out


def horn(bm, base, ctrl, tip, r0, seg=10, rings=18, mat=0, ridges=0.0, ref=None):
    """curved tapering horn along a quadratic bezier"""
    base, ctrl, tip = V(base), V(ctrl), V(tip)
    pts, tans = [], []
    for k in range(rings + 1):
        t = k / rings
        p = base * (1 - t) ** 2 + ctrl * 2 * t * (1 - t) + tip * t * t
        d = ((ctrl - base) * 2 * (1 - t) + (tip - ctrl) * 2 * t).normalized()
        pts.append(p)
        tans.append(d)
    up = V(ref) if ref is not None else V((0, -1, 0))
    R = []
    for k, (p, d) in enumerate(zip(pts, tans)):
        t = k / rings
        rr = r0 * (1 - t) ** 0.85
        x = (up - d * up.dot(d)).normalized()
        y = d.cross(x)
        if rr < 1e-4:
            R.append([bm.verts.new(p)])
            continue
        rk = 1 + ridges * (0.5 + 0.5 * math.cos(t * rings * math.pi))
        R.append([bm.verts.new(p + (x * math.cos(a) + y * math.sin(a)) * rr * rk)
                  for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    out = []
    for k in range(len(R) - 1):
        A, B = R[k], R[k + 1]
        if len(B) == 1:
            for j in range(seg):
                out.append(bm.faces.new((A[j], A[(j + 1) % seg], B[0])))
        else:
            for j in range(seg):
                out.append(bm.faces.new((A[j], A[(j + 1) % seg], B[(j + 1) % seg], B[j])))
    out.append(bm.faces.new(list(reversed(R[0]))))
    for f in out:
        f.material_index = mat
        f.smooth = True
    return out


def band_ring(bm, c, normal, R, w, th, seg=96, mat=0, uv_layer=None, glyph_h=None, ref=None, tilt_wave=0.0):
    """a flat runic ring (halo): a rectangular-section band around c; UV u in glyph units along the outer face"""
    t, b, n = frame_from(normal, ref)
    corners = [(R - th / 2, -w / 2), (R + th / 2, -w / 2), (R + th / 2, w / 2), (R - th / 2, w / 2)]
    rings = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        radial = t * math.cos(a) + b * math.sin(a)
        rings.append([bm.verts.new(c + radial * rr + n * hh) for (rr, hh) in corners])
    gh = glyph_h or w
    circ = 2 * math.pi * R
    faces = []
    for k in range(seg):
        A, B = rings[k], rings[(k + 1) % seg]
        for q in range(4):
            q2 = (q + 1) % 4
            f = bm.faces.new((A[q], B[q], B[q2], A[q2]))
            f.material_index = mat
            f.smooth = False
            if uv_layer is not None:
                u0 = k / seg * circ / gh
                u1 = (k + 1) / seg * circ / gh
                vv = [(0, 0), (0, 1), (1, 1), (1, 0)]
                for loop, (uu, vq) in zip(f.loops, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]):
                    loop[uv_layer].uv = (uu, vq)
            faces.append((f, q))
    return faces


# ------------------------------------------------------------------------------------------------ attributes
def store_rest(ob):
    me = ob.data
    a = me.attributes.get("rest") or me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = (np.array(ob.matrix_world)[:3, :3] @ co.reshape(-1, 3).T).T + np.array(ob.matrix_world)[:3, 3]
    a.data.foreach_set("vector", co.ravel())


def store_wear(ob, k=9.0):
    """convexity per vertex -> 'wear' (pale worn edges) and 'cavity' (dirt in creases)"""
    me = ob.data
    n = len(me.vertices)
    co = np.zeros(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    nr = np.zeros(n * 3)
    me.vertices.foreach_get("normal", nr)
    nr = nr.reshape(-1, 3)
    ed = np.zeros(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", ed)
    ed = ed.reshape(-1, 2)
    acc = np.zeros((n, 3))
    cnt = np.zeros(n)
    ln = np.zeros(n)
    for a, b in ((0, 1), (1, 0)):
        np.add.at(acc, ed[:, a], co[ed[:, b]])
        np.add.at(cnt, ed[:, a], 1)
        np.add.at(ln, ed[:, a], np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1))
    cnt = np.maximum(cnt, 1)
    mean = acc / cnt[:, None]
    L = ln / cnt + 1e-6
    c = np.einsum("ij,ij->i", co - mean, nr) / L
    for name, val in (("wear", np.clip(c * k, 0, 1)), ("cavity", np.clip(-c * k, 0, 1))):
        a = me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT")
        a.data.foreach_set("value", val)


def finish(ob, subd=1, wear=True):
    if subd:
        m = ob.modifiers.new("Subd", "SUBSURF")
        m.levels = m.render_levels = subd
        apply_mods(ob)
    if wear:
        store_wear(ob)
    store_rest(ob)
    return ob


# ------------------------------------------------------------------------------------------------ rig
def rigid_to(ob, bone):
    ob.vertex_groups.clear()
    g = ob.vertex_groups.new(name=bone)
    g.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")


def bind(ob, rig):
    ob.parent = rig
    m = ob.modifiers.get("Armature") or ob.modifiers.new("Armature", "ARMATURE")
    m.object = rig


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


# ------------------------------------------------------------------------------------------------ materials
def nodes(mat):
    return mat.node_tree.nodes, mat.node_tree.links


def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def N(mat, kind, x=0, y=0, **props):
    n = mat.node_tree.nodes.new(kind)
    n.location = (x, y)
    for k, v in props.items():
        setattr(n, k, v)
    return n


def L(mat, a, b):
    mat.node_tree.links.new(a, b)


def attr(mat, name, x, y, kind="GEOMETRY"):
    n = N(mat, "ShaderNodeAttribute", x, y)
    n.attribute_name = name
    n.attribute_type = kind
    return n


def mixc(mat, fac, a, b, x, y):
    m = N(mat, "ShaderNodeMix", x, y)
    m.data_type = "RGBA"
    if isinstance(fac, float):
        m.inputs[0].default_value = fac
    else:
        L(mat, fac, m.inputs[0])
    for idx, val in ((6, a), (7, b)):
        if isinstance(val, tuple):
            m.inputs[idx].default_value = val + (1.0,) if len(val) == 3 else val
        else:
            L(mat, val, m.inputs[idx])
    return m.outputs[2]


def mathn(mat, op, a, b=None, x=0, y=0, clamp=False):
    m = N(mat, "ShaderNodeMath", x, y)
    m.operation = op
    m.use_clamp = clamp
    for idx, val in ((0, a), (1, b)):
        if val is None:
            continue
        if isinstance(val, (int, float)):
            m.inputs[idx].default_value = val
        else:
            L(mat, val, m.inputs[idx])
    return m.outputs[0]


def maprange(mat, val, a, b, c, d, x=0, y=0):
    m = N(mat, "ShaderNodeMapRange", x, y)
    L(mat, val, m.inputs[0])
    m.inputs[1].default_value, m.inputs[2].default_value = a, b
    m.inputs[3].default_value, m.inputs[4].default_value = c, d
    return m.outputs[0]


def noise(mat, vec, scale, x=0, y=0, detail=3.0, rough=0.55):
    n = N(mat, "ShaderNodeTexNoise", x, y)
    L(mat, vec, n.inputs["Vector"])
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    return n.outputs["Fac"]


def stretched_noise(mat, vec, scale, stretch, x=0, y=0):
    mp = N(mat, "ShaderNodeMapping", x - 150, y)
    L(mat, vec, mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = stretch
    return noise(mat, mp.outputs[0], scale, x, y, detail=2.0)


def new_mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if not m.node_tree.nodes:
        m.use_nodes = True
    return m


# ------------------------------------------------------------------------------------------------ scanned textures
SCAN = os.path.join(HERE, "textures", "scan")  # Poly Haven CC0 scans, 1k (see README)


def scan_img(file, noncolor):
    im = bpy.data.images.load(os.path.join(SCAN, file), check_existing=True)
    im.colorspace_settings.name = "Non-Color" if noncolor else "sRGB"
    return im


def scan(mat, file, vec, studs, x, y, noncolor=True):
    """box-projected scan on the swim-free 'rest' coordinates; `studs` = studs per tile"""
    mp = N(mat, "ShaderNodeMapping", x - 200, y)
    L(mat, vec, mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (1.0 / studs,) * 3
    t = N(mat, "ShaderNodeTexImage", x, y)
    t.image = scan_img(file, noncolor)
    t.projection = "BOX"
    t.projection_blend = 0.3
    L(mat, mp.outputs[0], t.inputs["Vector"])
    return t


def mat_metal(name, base, edge, rough, rough_edge, rust=None, scratch=0.25, tint_cavity=(0.0, 0.0, 0.0), aniso=0.0, pit=1.0):
    """Worn plate metal (Cycles). Base/edge are F0 reflectance (metals are never dark: the night makes them dark).
    - pitting + roughness breakup from the rusty_metal_02 scan, re-levelled around `rough` (+-0.12, never flat)
    - pale polished worn edges ('wear' convexity x noise), fine directional scratches
    - grime in the crevices ('cavity'): darker, rougher, part dielectric
    - rust (optional): the scan's real rust colour, only in crevices and where the scan is rusty
    - aniso: brushed finish (radial tangent around the part)"""
    m = new_mat(name)
    p = principled(m)
    rest = attr(m, "rest", -1600, 200).outputs["Vector"]
    wear = attr(m, "wear", -1600, -100).outputs["Fac"]
    cav = attr(m, "cavity", -1600, -300).outputs["Fac"]
    n1 = noise(m, rest, 9.0, -1150, 300, detail=4)
    n2 = noise(m, rest, 46.0, -1150, 100, detail=2)
    sc = stretched_noise(m, rest, 60.0, (1.0, 1.0, 18.0), -1150, -500)
    sdisp = scan(m, "rusty_metal_02_disp.jpg", rest, 2.2, -1150, -800)
    srough = scan(m, "rusty_metal_02_rough.jpg", rest, 2.2, -1150, -1100)
    wmask = maprange(m, mathn(m, "MULTIPLY", wear, maprange(m, n2, 0.35, 0.65, 0.4, 1.6, -950, 0), -800, -50), 0.18, 0.55, 0, 1, -650, -50)
    scr = maprange(m, sc, 0.47, 0.5, 0, scratch, -950, -500)
    edgem = mathn(m, "MAXIMUM", wmask, scr, -500, -100, clamp=True)
    base_v = mixc(m, maprange(m, n1, 0.3, 0.7, 0.0, 1.0, -950, 300), tuple(c * 0.85 for c in base), tuple(min(1, c * 1.12) for c in base), -650, 300)
    col = mixc(m, edgem, base_v, edge, -350, 250)
    grime = maprange(m, cav, 0.08, 0.55, 0, 0.85, -650, -300)
    col = mixc(m, grime, col, tint_cavity, -150, 200)
    rough_v = maprange(m, srough.outputs["Color"], 0.15, 0.85, rough - 0.12, rough + 0.12, -650, -1000)
    rough_v = mathn(m, "ADD", rough_v, maprange(m, n1, 0.3, 0.7, -0.05, 0.05, -650, 100), -450, -900)
    rgh = mathn(m, "ADD", mathn(m, "MULTIPLY", edgem, rough_edge - rough, -350, 0), rough_v, -150, 0)
    rgh = mathn(m, "ADD", rgh, mathn(m, "MULTIPLY", grime, 0.25, -150, -150), 0, -50, clamp=True)
    met = mathn(m, "SUBTRACT", 1.0, mathn(m, "MULTIPLY", grime, 0.6, -150, -250), 50, -250)
    if rust:
        sdiff = scan(m, "rusty_metal_02_diff.jpg", rest, 2.2, -1150, -1400, noncolor=False)
        sep = N(m, "ShaderNodeSeparateColor", -900, -1400)
        L(m, sdiff.outputs["Color"], sep.inputs[0])
        rusty = maprange(m, mathn(m, "SUBTRACT", sep.outputs[0], sep.outputs[2], -750, -1400), 0.12, 0.36, 0, 1, -600, -1400)
        where = maprange(m, mathn(m, "ADD", mathn(m, "MULTIPLY", cav, 1.4, -950, -700),
                                  mathn(m, "MULTIPLY", noise(m, rest, 5.0, -1150, -750, detail=5), 0.9, -950, -800), -800, -750),
                         1.3, 1.6, 0, 1, -650, -750)
        rmask = mathn(m, "MULTIPLY", mathn(m, "MULTIPLY", where, rusty, -500, -900), 0.75, -450, -900, clamp=True)
        rcol = mixc(m, 0.35, sdiff.outputs["Color"], rust, -450, -1200)
        col = mixc(m, rmask, col, rcol, 50, 200)
        rgh = mathn(m, "MAXIMUM", rgh, mathn(m, "MULTIPLY", rmask, 0.92, 50, -700), 200, 0)
        met = mathn(m, "MULTIPLY", met, mathn(m, "SUBTRACT", 1.0, rmask, 200, -400), 300, -250)
    L(m, col, p.inputs["Base Color"])
    L(m, rgh, p.inputs["Roughness"])
    L(m, met, p.inputs["Metallic"])
    if aniso:
        p.inputs["Anisotropic"].default_value = aniso
        tg = N(m, "ShaderNodeTangent", 0, -700)
        tg.direction_type = "RADIAL"
        tg.axis = "Z"
        L(m, tg.outputs[0], p.inputs["Tangent"])
    bump = N(m, "ShaderNodeBump", 200, -400)
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.004
    h = mathn(m, "ADD", mathn(m, "MULTIPLY", sdisp.outputs["Color"], 0.8 * pit, -150, -800),
              mathn(m, "ADD", mathn(m, "MULTIPLY", n2, 0.25, -150, -500), mathn(m, "MULTIPLY", sc, 0.3, -150, -600), 0, -550), 50, -700)
    L(m, h, bump.inputs["Height"])
    L(m, bump.outputs[0], p.inputs["Normal"])
    return m


def mat_leather(name, base, edge):
    """Leather on the brown_leather scan: its grain (height + roughness) and its tone variation, re-coloured to `base`"""
    m = new_mat(name)
    p = principled(m)
    rest = attr(m, "rest", -1400, 200).outputs["Vector"]
    wear = attr(m, "wear", -1400, -100).outputs["Fac"]
    cav = attr(m, "cavity", -1400, -300).outputs["Fac"]
    sd = scan(m, "brown_leather_diff.jpg", rest, 0.9, -1100, 400, noncolor=False)
    sr = scan(m, "brown_leather_rough.jpg", rest, 0.9, -1100, 100)
    sh = scan(m, "brown_leather_disp.jpg", rest, 0.9, -1100, -200)
    n1 = noise(m, rest, 6.0, -950, -500, detail=5, rough=0.6)
    bw = N(m, "ShaderNodeRGBToBW", -850, 400)
    L(m, sd.outputs["Color"], bw.inputs[0])
    tone = mathn(m, "MULTIPLY", mathn(m, "DIVIDE", bw.outputs[0], 0.085, -700, 400),
                 maprange(m, n1, 0.3, 0.7, 0.8, 1.2, -700, 250), -550, 350)
    cr = N(m, "ShaderNodeCombineColor", -400, 200)
    for k in range(3):
        L(m, tone, cr.inputs[k])
    mul = N(m, "ShaderNodeMix", -250, 300)
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    mul.inputs[6].default_value = base + (1.0,)
    L(m, cr.outputs[0], mul.inputs[7])
    c = mixc(m, maprange(m, wear, 0.35, 0.9, 0, 0.45, -400, 0), mul.outputs[2], edge, -100, 300)
    c = mixc(m, maprange(m, cav, 0.1, 0.6, 0, 0.7, -400, -300), c, (0.015, 0.010, 0.007), 50, 300)
    L(m, c, p.inputs["Base Color"])
    L(m, maprange(m, sr.outputs["Color"], 0.2, 0.9, 0.52, 0.86, -700, 100), p.inputs["Roughness"])
    p.inputs["Sheen Weight"].default_value = 0.15
    bump = N(m, "ShaderNodeBump", -100, -350)
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.0025
    L(m, mathn(m, "ADD", sh.outputs["Color"], mathn(m, "MULTIPLY", n1, 0.4, -700, -500), -450, -400), bump.inputs["Height"])
    L(m, bump.outputs[0], p.inputs["Normal"])
    return m


def mat_cloth(name, base, quilt=0.0, quilt_scale=10.0):
    m = new_mat(name)
    p = principled(m)
    rest = attr(m, "rest", -1200, 200).outputs["Vector"]
    cav = attr(m, "cavity", -1200, -300).outputs["Fac"]
    n1 = noise(m, rest, 8.0, -950, 300, detail=4)
    weave = N(m, "ShaderNodeTexWave", -950, 0)
    L(m, rest, weave.inputs["Vector"])
    weave.wave_type = "BANDS"
    weave.bands_direction = "DIAGONAL"
    weave.inputs["Scale"].default_value = 260
    col = mixc(m, maprange(m, n1, 0.3, 0.7, 0, 1, -700, 300), tuple(c * 0.8 for c in base), tuple(min(1, c * 1.25) for c in base), -450, 300)
    col = mixc(m, maprange(m, cav, 0.05, 0.5, 0, 0.75, -700, -300), col, tuple(c * 0.3 for c in base), -250, 200)
    L(m, col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.9
    p.inputs["Sheen Weight"].default_value = 0.4
    p.inputs["Sheen Tint"].default_value = tuple(min(1, c * 2.5) for c in base) + (1.0,)
    h = mathn(m, "MULTIPLY", weave.outputs["Fac"], 0.25, -700, -100)
    if quilt:
        q = N(m, "ShaderNodeTexWave", -950, -250)
        L(m, rest, q.inputs["Vector"])
        q.wave_type = "BANDS"
        q.bands_direction = "Z"
        q.wave_profile = "SIN"
        q.inputs["Scale"].default_value = quilt_scale
        h = mathn(m, "ADD", h, mathn(m, "MULTIPLY", q.outputs["Fac"], quilt, -700, -250), -450, -150)
    bump = N(m, "ShaderNodeBump", -250, -350)
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.004
    L(m, h, bump.inputs["Height"])
    L(m, bump.outputs[0], p.inputs["Normal"])
    return m


def mat_crystal(name, core, glow, strength):
    """Amethyst (Cycles): clear refractive skin, a violet absorbing body with cloudy inclusions, an inner glow that is
    strongest in the inclusions, and a faint frosting on the facets. Not a flat emissive."""
    m = new_mat(name)
    p = principled(m)
    rest = attr(m, "rest", -1100, -500).outputs["Vector"]
    p.inputs["Base Color"].default_value = (0.78, 0.58, 1.0, 1.0)
    p.inputs["Transmission Weight"].default_value = 1.0
    p.inputs["IOR"].default_value = 1.54
    L(m, maprange(m, noise(m, rest, 24.0, -800, 100, detail=4), 0.4, 0.75, 0.01, 0.09, -550, 100), p.inputs["Roughness"])
    lw = N(m, "ShaderNodeLayerWeight", -700, -250)
    lw.inputs["Blend"].default_value = 0.25
    p.inputs["Emission Color"].default_value = glow + (1.0,)
    L(m, mathn(m, "MULTIPLY", lw.outputs["Facing"], strength * 0.25, -450, -250), p.inputs["Emission Strength"])
    out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
    vol = N(m, "ShaderNodeVolumePrincipled", 0, -600)
    inc = noise(m, rest, 9.0, -800, -650, detail=8, rough=0.7)
    streak = stretched_noise(m, rest, 14.0, (1.0, 1.0, 6.0), -800, -850)
    cloud = maprange(m, mathn(m, "MAXIMUM", inc, streak, -600, -700), 0.52, 0.72, 0, 1, -450, -700)
    vol.inputs["Color"].default_value = core + (1.0,)
    vol.inputs["Absorption Color"].default_value = core + (1.0,)
    L(m, maprange(m, cloud, 0, 1, 5.0, 55.0, -250, -650), vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value = 0.3
    vol.inputs["Emission Color"].default_value = glow + (1.0,)
    L(m, maprange(m, cloud, 0, 1, strength * 6.0, strength * 30.0, -250, -800), vol.inputs["Emission Strength"])
    L(m, vol.outputs[0], out.inputs["Volume"])
    return m


def mat_glow(name, colour, strength):
    m = new_mat(name)
    p = principled(m)
    p.inputs["Base Color"].default_value = colour + (1.0,)
    p.inputs["Roughness"].default_value = 0.2
    p.inputs["Emission Color"].default_value = colour + (1.0,)
    p.inputs["Emission Strength"].default_value = strength
    return m


def mat_rune(name, img, metal_base, glow, strength, glyphs=16):
    """dark engraved band with glowing glyphs (glyph mask from the generated rune image, UV in glyph units)"""
    m = new_mat(name)
    p = principled(m)
    tex = N(m, "ShaderNodeTexImage", -700, 0)
    tex.image = img
    tex.extension = "REPEAT"
    tex.interpolation = "Linear"
    uvn = N(m, "ShaderNodeUVMap", -900, 0)
    uvn.uv_map = "UVMap"
    mp = N(m, "ShaderNodeMapping", -800, 0)
    mp.inputs["Scale"].default_value = (1.0 / glyphs, 1.0, 1.0)  # strip UVs are in glyph units; the image holds `glyphs` cells
    L(m, uvn.outputs[0], mp.inputs["Vector"])
    L(m, mp.outputs[0], tex.inputs["Vector"])
    mask = tex.outputs["Color"]
    col = mixc(m, mask, metal_base, glow, -300, 200)
    L(m, col, p.inputs["Base Color"])
    p.inputs["Metallic"].default_value = 0.6
    p.inputs["Roughness"].default_value = 0.35
    p.inputs["Emission Color"].default_value = glow + (1.0,)
    bw = N(m, "ShaderNodeRGBToBW", -450, -200)
    L(m, mask, bw.inputs[0])
    L(m, mathn(m, "MULTIPLY", bw.outputs[0], strength, -250, -200), p.inputs["Emission Strength"])
    eng = N(m, "ShaderNodeBump", -100, -400)
    eng.inputs["Strength"].default_value = 0.8
    eng.inputs["Distance"].default_value = 0.004
    eng.invert = True
    L(m, bw.outputs[0], eng.inputs["Height"])
    L(m, eng.outputs[0], p.inputs["Normal"])
    return m


def mat_skin(name):
    m = new_mat(name)
    p = principled(m)
    col = attr(m, "paint", -700, 200).outputs["Color"]
    rest = attr(m, "rest", -900, -200).outputs["Vector"]
    n1 = noise(m, rest, 30.0, -700, -100, detail=5)
    L(m, mixc(m, maprange(m, n1, 0.3, 0.7, 0.0, 0.18, -500, 0), col, (0.30, 0.17, 0.13), -300, 200), p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.55
    p.inputs["Subsurface Weight"].default_value = 0.6
    p.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    p.inputs["Subsurface Scale"].default_value = 0.012
    bump = N(m, "ShaderNodeBump", -300, -300)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.002
    L(m, n1, bump.inputs["Height"])
    L(m, bump.outputs[0], p.inputs["Normal"])
    return m


# ------------------------------------------------------------------------------------------------ runes
def rune_image(name, glyphs=16, cell=128, seed=7, stroke=9):
    """angular runes on a 3 x 5 point grid, white on black, one glyph per cell (u = glyph index)"""
    rnd = random.Random(seed)
    W, H = glyphs * cell, cell
    img = np.zeros((H, W), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    pts = lambda gx, gy: (gx, gy)
    for g in range(glyphs):
        x0 = g * cell + cell * 0.26
        xs = [x0, x0 + cell * 0.24, x0 + cell * 0.48]
        ys = [cell * 0.14 + k * cell * 0.18 for k in range(5)]
        segs = [((1, 0), (1, 4))] if rnd.random() < 0.8 else [((0, 0), (0, 4))]
        cand = [((1, 0), (2, 1)), ((1, 0), (0, 1)), ((1, 2), (2, 1)), ((1, 2), (0, 3)), ((1, 2), (2, 3)),
                ((1, 4), (2, 3)), ((1, 1), (2, 2)), ((1, 1), (0, 2)), ((0, 0), (2, 2)), ((2, 0), (2, 4)),
                ((0, 1), (2, 3)), ((1, 3), (2, 4)), ((1, 3), (0, 4))]
        rnd.shuffle(cand)
        segs += cand[:rnd.randint(2, 3)]
        for (a, b) in segs:
            ax, ay = xs[a[0]], ys[a[1]]
            bx, by = xs[b[0]], ys[b[1]]
            dx, dy = bx - ax, by - ay
            t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / (dx * dx + dy * dy + 1e-6), 0, 1)
            d = np.hypot(xx - (ax + dx * t), yy - (ay + dy * t))
            img = np.maximum(img, np.clip((stroke - d) / 2.0, 0, 1))
    im = bpy.data.images.new(name, W, H, alpha=False)
    px = np.zeros((H, W, 4), np.float32)
    px[..., 0] = px[..., 1] = px[..., 2] = img[::-1]
    px[..., 3] = 1
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = os.path.join(HERE, "textures", name + ".png")
    im.file_format = "PNG"
    os.makedirs(os.path.dirname(im.filepath_raw), exist_ok=True)
    im.save()
    return im
