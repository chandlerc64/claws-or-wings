# garments.py - reusable garment builders for the class sets (robe, sleeves, mantle, hood, cape, wraps, boots,
# fitted layers, straps). Every builder returns an object already skinned to the R15 rig.
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import armor_lib as AL
import classlib as CL
import body as B

ARM = {"LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand"}
TORSO = {"UpperTorso", "LowerTorso"}
LEGS = {"LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot"}


class Ctx:
    """shared state for one set: body, rig, skinner, BVHs of body parts, the set's collection"""

    def __init__(self, body, rig, coll):
        self.body, self.rig, self.coll = body, rig, coll
        self.sk = CL.Skinner(body)
        self.dom = [max(w, key=w.get) if w else None for w in self.sk.W]
        self.co = [body.matrix_world @ v.co for v in body.data.vertices]
        self._bvh = {}

    def bvh(self, bones=None, zmin=None):
        key = (tuple(sorted(bones)) if bones else None, zmin)
        if key not in self._bvh:
            polys = []
            for p in self.body.data.polygons:
                vs = p.vertices
                if bones and not all(self.dom[i] in bones for i in vs):
                    continue
                if zmin is not None and not all(self.co[i].z > zmin for i in vs):
                    continue
                polys.append(tuple(vs))
            self._bvh[key] = BVHTree.FromPolygons(self.co, polys)
        return self._bvh[key]


def obj_bvh(ob):
    return AL.bvh_of(ob)


def dir_h(th):
    """horizontal direction: theta 0 = front (-Y), +pi/2 = avatar left (+X)"""
    return V((math.sin(th), -math.cos(th), 0.0))


def outside_in(bvh, origin, d, far=3.0):
    """radius of the OUTERMOST surface along d from origin (cast back from far outside)"""
    o = V(origin) + V(d) * far
    hit = bvh.ray_cast(o, -V(d), far)
    if hit[0] is None:
        return np.nan
    return far - hit[3]


def vblur(R, passes):
    for _ in range(passes):
        S = R.copy()
        S[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
        R = S
    return R


def hblur(R, passes, closed=True):
    for _ in range(passes):
        if closed:
            R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4
        else:
            S = R.copy()
            S[:, 1:-1] = (R[:, :-2] + 2 * R[:, 1:-1] + R[:, 2:]) / 4
            R = S
    return R


# ------------------------------------------------------------------------------------------------ vertical drapes
def drape(ctx, name, bvh, ztop, zbot_fn, thetas, gap, cxy=(0.0, 0.04), min_ell=None, folds=None, fold_amp=None,
          flare=None, closed=True, nu=40, hull=True, thick=0.03, uv_scale=1.0, extra=None):
    """A garment hanging around the vertical body axis.
    ztop: top z (float or fn(theta)); zbot_fn(theta): hem z; min_ell(z) -> (rx, ry) floor ellipse;
    folds(theta, u) in -1..1 scaled by fold_amp(u); flare(u) adds radius; extra(u, theta) adds radius."""
    nv = len(thetas)
    us = np.linspace(0, 1, nu)
    Z = np.zeros((nu, nv))
    R = np.zeros((nu, nv))
    for j, th in enumerate(thetas):
        zt = ztop(th) if callable(ztop) else ztop
        zb = zbot_fn(th)
        for i, u in enumerate(us):
            Z[i, j] = zt + (zb - zt) * u
    for i in range(nu):
        raw = np.array([outside_in(bvh, (cxy[0], cxy[1], Z[i, j]), dir_h(th)) for j, th in enumerate(thetas)])
        if min_ell:
            rx, ry = min_ell(Z[i].mean())
            ell = np.array([1.0 / math.sqrt((math.sin(t) / rx) ** 2 + (math.cos(t) / ry) ** 2) for t in thetas])
            raw = np.where(np.isnan(raw), ell, np.maximum(raw, ell))
        else:
            raw = np.where(np.isnan(raw), np.nanmean(raw) if not np.isnan(raw).all() else 0.4, raw)
        if hull and closed:
            raw = CL.hull_radius(raw, np.array(thetas))
        R[i] = raw
    Rraw = R.copy()
    R = np.maximum(vblur(R, 3), Rraw)
    R = R + gap
    for i, u in enumerate(us):
        for j, th in enumerate(thetas):
            if folds:
                R[i, j] += folds(th, u) * (fold_amp(u) if fold_amp else 0.03)
            if flare:
                R[i, j] += flare(u)
            if extra:
                R[i, j] += extra(u, th)
    P = np.zeros((nu, nv, 3))
    for i in range(nu):
        for j, th in enumerate(thetas):
            d = dir_h(th)
            P[i, j] = (cxy[0] + d.x * R[i, j], cxy[1] + d.y * R[i, j], Z[i, j])
    return CL.grid_mesh(name, P, closed, ctx.coll, uv_scale, thick)


def hem_fn(base, tears):
    return lambda th: base + tears(th)


# ------------------------------------------------------------------------------------------------ limb tubes
def limb_tube(ctx, name, path, t0, t1, bvh, gap, nu=24, nv=20, flare=None, ext=None, folds=None, fold_amp=0.0,
              bands=None, thick=0.025, uv_scale=1.0, front=V((0, -1, 0)), rmin=0.05, zfloor=None, cap0=False):
    """tube around a polyline (joint centres). t in 0..1 along the whole polyline (may run past the ends).
    flare(t) adds radius; ext(theta) pushes the last row further along the axis (sleeve train);
    bands(t, theta) adds raised relief (wraps / straps)."""
    path = [V(p) for p in path]
    seglen = [(path[k + 1] - path[k]).length for k in range(len(path) - 1)]
    L = sum(seglen)

    def at(t):
        s = t * L
        if s <= 0:
            d = (path[1] - path[0]).normalized()
            return path[0] + d * s, d
        acc = 0.0
        for k, sl in enumerate(seglen):
            if acc + sl >= s or k == len(seglen) - 1:
                a = (s - acc) / sl
                d = (path[k + 1] - path[k]).normalized()
                # smooth the direction across the joint
                if 0 < k and a < 0.15:
                    d0 = (path[k] - path[k - 1]).normalized()
                    d = d0.lerp(d, 0.5 + a / 0.3).normalized()
                elif k < len(seglen) - 1 and a > 0.85:
                    d1 = (path[k + 2] - path[k + 1]).normalized()
                    d = d.lerp(d1, (a - 0.85) / 0.3).normalized()
                return path[k] + (path[k + 1] - path[k]) * a, d
            acc += sl
    ts = np.linspace(t0, t1, nu)
    ths = np.linspace(0, 2 * math.pi, nv, endpoint=False)
    O = []
    F = []
    R = np.zeros((nu, nv))
    for i, t in enumerate(ts):
        o, d = at(t)
        f = (front - d * front.dot(d)).normalized()
        s = d.cross(f).normalized()
        if s.x < 0:
            s = -s
        O.append((o, d, f, s))
        for j, th in enumerate(ths):
            dd = f * math.cos(th) + s * math.sin(th)
            R[i, j] = outside_in(bvh, o, dd, 1.5)
        row = R[i]
        if np.isnan(row).all():
            row[:] = rmin
        else:
            row[np.isnan(row)] = np.nanmax(row)
        R[i] = CL.hull_radius(np.maximum(row, rmin), ths)
    R = np.maximum(vblur(R, 2), R) + gap
    P = np.zeros((nu, nv, 3))
    for i, t in enumerate(ts):
        o, d, f, s = O[i]
        u = i / (nu - 1)
        for j, th in enumerate(ths):
            r = R[i, j]
            if flare:
                r += flare(t)
            if folds:
                r += folds(th, u) * fold_amp * u
            if bands:
                r += bands(t, th)
            dd = f * math.cos(th) + s * math.sin(th)
            p = o + dd * r
            if ext and i == nu - 1:
                p = p + d * ext(th)
            elif ext and i >= nu - 4:
                p = p + d * ext(th) * ((i - (nu - 4)) / 3) ** 2
            if zfloor is not None and p.z < zfloor:
                p.z = zfloor
            P[i, j] = p
    if cap0:
        c0 = P[1].mean(0)
        P[0] = P[1] * 0.35 + c0 * 0.65
        P = np.concatenate([np.repeat(c0[None, None], P.shape[1], 1), P], 0)
    return CL.grid_mesh(name, P, True, ctx.coll, uv_scale, thick)


# ------------------------------------------------------------------------------------------------ hood / domes
def hood(ctx, name, c=(0, 0.04, 5.40), gap=0.09, peak=0.18, open_w=0.95, phi1=145, flare=0.22, brim=0.10,
         nu=30, nv=44, thick=0.03, uv_scale=1.0, seed=3, open_phi=28):
    c = V(c)
    bvh = ctx.bvh(None, zmin=4.75)
    ph = np.radians(np.linspace(2, phi1, nu))
    fold = CL.fold_field(seed, 5, 6)

    def w_of(p):
        pd = math.degrees(p)
        if pd < open_phi:
            return 0.04
        if pd < open_phi + 26:
            return 0.04 + (open_w - 0.04) * (pd - open_phi) / 26
        if pd < 108:
            return open_w
        return open_w - (open_w - 0.55) * min(1, (pd - 108) / 30)
    P = np.zeros((nu, nv, 3))
    R = np.zeros((nu, nv))
    TH = np.zeros((nu, nv))
    for i, p in enumerate(ph):
        w = w_of(p)
        for j in range(nv):
            th = w + (2 * math.pi - 2 * w) * j / (nv - 1)
            TH[i, j] = th
            d = V((math.sin(p) * math.sin(th), -math.sin(p) * math.cos(th), math.cos(p)))
            r = outside_in(bvh, c, d, 2.0)
            R[i, j] = r if not np.isnan(r) else 0.33
    R = np.maximum(hblur(vblur(R, 3), 3, False), R)
    for i, p in enumerate(ph):
        pd = math.degrees(p)
        for j in range(nv):
            th = TH[i, j]
            back = 0.5 - 0.5 * math.cos(th)  # 0 front, 1 back
            r = R[i, j] + gap + 0.06 * back
            # pointed peak pulled up and back
            pk = math.exp(-((pd - 32) / 22) ** 2) * math.exp(-((th - math.pi) / 0.7) ** 2)
            r += peak * pk
            if pd > 100:
                r += flare * ((pd - 100) / (phi1 - 100)) ** 1.5
            r += fold(th, pd / phi1) * 0.018 * (pd / phi1)
            d = V((math.sin(p) * math.sin(th), -math.sin(p) * math.cos(th), math.cos(p)))
            q = c + d * r
            q += V((0, 0.10, 0.05)) * pk
            edge = min(j, nv - 1 - j)
            if edge <= 3 and open_phi < pd < 118:
                q += V((0, -brim * (1 - edge / 4), -brim * 0.25 * (1 - edge / 4)))
            P[i, j] = q
    ob = CL.grid_mesh(name, P, False, ctx.coll, uv_scale, thick)

    def wfn(q):
        if q.z > 5.08:
            return {"Head": 1.0}
        f = min(1, (5.08 - q.z) / 0.15)
        return {"Head": 1 - f, "UpperTorso": f}
    ctx.sk.apply(ob, ctx.rig, fn=wfn)
    return ob


def dome(ctx, name, c, up, phi1, gap, bvh, nu=14, nv=28, thick=0.04, theta=(0, 2 * math.pi), closed=True,
         lift=None, uv_scale=1.0):
    """a dome shell over a joint (pauldron) - rays inward toward c"""
    c, up = V(c), V(up).normalized()
    f = (V((0, -1, 0)) - up * up.y * -1 * 0).normalized()
    f = (V((0, -1, 0)) - up * V((0, -1, 0)).dot(up)).normalized()
    s = up.cross(f).normalized()
    ph = np.radians(np.linspace(1, phi1, nu))
    ths = np.linspace(theta[0], theta[1], nv, endpoint=not closed)
    P = np.zeros((nu, nv, 3))
    R = np.zeros((nu, nv))
    D = {}
    for i, p in enumerate(ph):
        for j, th in enumerate(ths):
            d = (up * math.cos(p) + (f * math.cos(th) + s * math.sin(th)) * math.sin(p)).normalized()
            D[i, j] = d
            r = outside_in(bvh, c, d, 1.5)
            R[i, j] = r if not np.isnan(r) else 0.2
    R = np.maximum(hblur(vblur(R, 2), 2, closed), R) + gap
    for i in range(nu):
        for j in range(nv):
            r = R[i, j] + (lift(i / (nu - 1)) if lift else 0)
            P[i, j] = c + D[i, j] * r
    return CL.grid_mesh(name, P, closed, ctx.coll, uv_scale, thick)


# ------------------------------------------------------------------------------------------------ straps / ribbons
def surface_points(target_bvh, pts, toward, lift):
    """project a polyline onto a target surface by casting from outside toward the given axis point/function"""
    out = []
    for p in pts:
        p = V(p)
        a = toward(p) if callable(toward) else V(toward)
        d = (p - a)
        d.z = 0 if not callable(toward) else d.z
        d.normalize()
        o = a + d * 3.0
        hit = target_bvh.ray_cast(o, -d, 3.5)
        if hit[0] is None:
            out.append((p, d))
        else:
            out.append((hit[0] + hit[1] * lift, hit[1]))
    return out


def ribbon(bm, pn, width, th, mat=0, uvl=None):
    """a flat strap along points with normals [(p, n)], width across, thickness th"""
    rows = []
    for k, (p, n) in enumerate(pn):
        a = pn[max(k - 1, 0)][0]
        b = pn[min(k + 1, len(pn) - 1)][0]
        t = (b - a).normalized()
        side = n.cross(t).normalized()
        rows.append([bm.verts.new(p + side * width / 2 * sx + n * th * sz) for sx, sz in ((-1, 0), (1, 0), (1, 1), (-1, 1))])
    for k in range(len(rows) - 1):
        A, Bq = rows[k], rows[k + 1]
        for q in range(4):
            f = bm.faces.new((A[q], A[(q + 1) % 4], Bq[(q + 1) % 4], Bq[q]))
            f.material_index = mat
    bm.faces.new(list(reversed(rows[0]))).material_index = mat
    bm.faces.new(rows[-1]).material_index = mat


def ring_band(target_bvh, z0, z1, cxy, lift, nv=64, nu=3):
    """band around the body axis on a garment surface between z0 and z1 (belts)"""
    rows = []
    for z in np.linspace(z0, z1, nu):
        row = []
        for j in range(nv):
            th = 2 * math.pi * j / nv
            d = dir_h(th)
            o = V((cxy[0], cxy[1], z)) + d * 3
            hit = target_bvh.ray_cast(o, -d, 3.5)
            r = (3 - hit[3]) if hit[0] is not None else 0.5
            row.append(V((cxy[0], cxy[1], z)) + d * (r + lift))
        rows.append(row)
    return np.array([[tuple(p) for p in r] for r in rows])


def place_on(target_bvh, th, z, cxy=(0, 0.04), lift=0.0):
    """a point on a garment at angle th, height z, with outward normal"""
    d = dir_h(th)
    o = V((cxy[0], cxy[1], z)) + d * 3
    hit = target_bvh.ray_cast(o, -d, 3.5)
    if hit[0] is None:
        return V((cxy[0], cxy[1], z)) + d * 0.5, d
    n = hit[1]
    if n.dot(d) < 0:
        n = -n
    return hit[0] + n * lift, n


# ------------------------------------------------------------------------------------------------ gloves
def finger_axes(side):
    """finger (base, tip) pairs and the thumb, from body.py's hand construction, for one side"""
    j = B.J
    W, T = j["wrist"], j["tip"]
    out = []
    for dy, ln in ((-0.085, 0.30), (-0.03, 0.33), (0.025, 0.31), (0.075, 0.26)):
        base = W.lerp(T, 0.52) + V((0, dy, 0))
        tip = base + (T - W).normalized() * ln + V((-0.05, 0, 0.04))
        out.append((base, tip))
    tb, tt = W + V((-0.03, -0.09, -0.07)), W + V((-0.07, -0.15, -0.27))
    thumb = (tb, tt)
    if side == "Right":
        out = [(B.mirror_x(a), B.mirror_x(b)) for a, b in out]
        thumb = (B.mirror_x(thumb[0]), B.mirror_x(thumb[1]))
    return out, thumb


def glove(ctx, name, side, mat, cuff_mat=None, knuckles=None, wrap=False, cuff=0.30):
    """leather glove with separate fingers: a fitted palm shell + one tube per finger (knuckle bulges, rounded tip)
    + thumb, all rigid to the hand bone. knuckles: a material for small plates over the knuckles (rogue)."""
    j = B.J
    mx = (lambda p: p) if side == "Left" else B.mirror_x
    hb = ctx.bvh({side + "Hand"})
    W, T = mx(j["wrist"]), mx(j["tip"])
    E = mx(j["elbow"])
    # palm + back of hand up to the finger roots; cuff flares over the wrist
    palm = limb_tube(ctx, name + "Palm", [E, W, T], 0.50, 0.835, ctx.bvh({side + "Hand", side + "LowerArm"}),
                     gap=0.016, nu=16, nv=20, flare=lambda t: 0.035 * max(0, (0.57 - t) / 0.07),
                     bands=(lambda t, th: 0.006 * (((t * 60 + th / 6.283) % 1.0) ** 0.5)) if wrap else None,
                     thick=0.014)
    palm.data.materials.append(mat)
    bm = bmesh.new()
    fingers, thumb = finger_axes(side)
    rnd = random.Random(len(name))
    for (a, b), r0 in zip(fingers + [thumb], (0.035, 0.037, 0.036, 0.033, 0.040)):
        a = a - (b - a).normalized() * 0.04
        pts, rad = [], []
        n = 14
        for k in range(n + 1):
            t = k / n
            p = a.lerp(b, t)
            # slight curl toward the palm (-x on the left hand = toward the body midline under the palm)
            p = p + V((-0.02 * t * t * (1 if side == "Left" else -1), 0, 0))
            kn = 0.12 * math.exp(-((t - 0.38) / 0.07) ** 2) + 0.08 * math.exp(-((t - 0.70) / 0.06) ** 2)
            r = r0 * (1.0 - 0.18 * t + kn)
            if t > 0.9:
                r *= math.sqrt(max(0.0, 1 - ((t - 0.9) / 0.1) ** 2)) * 0.9 + 0.1
            pts.append(p)
            rad.append(r + (0.002 * math.sin(t * 40) if wrap else 0))
        CL.tube(bm, pts, rad, 10, 0, cap=True)
    fg = CL.bm_finish(name + "Fingers", bm, ctx.coll, [mat])
    CL.cube_uv(fg, 1.0)
    parts = [palm, fg]
    if knuckles is not None:
        bm = bmesh.new()
        for a, b in fingers:
            p = a.lerp(b, 0.05) + V((0.034 if side == "Left" else -0.034, 0, 0.0))
            n = V((1 if side == "Left" else -1, 0, 0.25)).normalized()
            CL.box(bm, p, (0.052, 0.014, 0.06), AL.frame_from(n, (b - a)))
        CL.box(bm, W.lerp(T, 0.33) + V((0.07 if side == "Left" else -0.07, 0, 0)), (0.20, 0.016, 0.20),
               AL.frame_from(V((1 if side == "Left" else -1, 0, 0.1)), T - W))
        kp = CL.bm_finish(name + "Plates", bm, ctx.coll, [knuckles], bevel=0.006)
        parts.append(kp)
    for ob in parts:
        AL.finish(ob, subd=0)
        CL.rigid(ob, ctx.rig, side + "Hand")
    return parts
