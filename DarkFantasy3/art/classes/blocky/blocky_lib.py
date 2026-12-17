# blocky_lib.py - garment builders for the plain blocky R15 body (Dark Fantasy 3 class outfits, 2026-12-17).
#
# Every piece is RIGID to one body part (custom property `part`) and designed for that box, not projected onto a body:
#   shell()   a garment wall around a part box: rounded-rect sections lofted bottom -> top, inner wall sunk 0.01 stud into
#             the box (so it sits ON the body, never floats), outward-only folds/flare, torn hems, optional shoulder cap
#   hood()    a cowl around the head box with an open face, rolled rim and a peak that keeps its shape
#   finish()  thickness (solidify, lining material on the inside), hard bevelled rims, sharp-by-angle shading,
#             the souls 'rest' / 'wear' / 'cavity' / 'hem' attributes, `part` property, tri count
# Frame: 1 Blender unit = 1 stud, Z up, the avatar faces -Y, its LEFT is +X:  Roblox (x, y, z) -> Blender (-x, z, y).
import json, math, os, random, sys
import numpy as np
import bpy, bmesh
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.abspath(os.path.join(HERE, "..", ".."))
SOULS = os.path.join(ART, "armor", "souls")
for p in (os.path.join(ART, "armor"), SOULS):
    if p not in sys.path:
        sys.path.insert(0, p)
import armor_lib as AL  # noqa: E402
import souls_lib as SL  # noqa: E402

REF = os.path.join(ART, "avatar_fit", "reference", "r15_blocky_official.json")
TRI_CAP = 10000
HEM = 0.9  # the souls cloth shader soaks grime up from the hem: an absolute band, not a share of the piece
SINK = 0.01  # the inner wall sits this far inside the box: seated on the body, the box face hidden under the cloth


# ------------------------------------------------------------------------------------------------ the body
class Part:
    def __init__(self, name, c, h):
        self.name, self.c, self.h = name, V(c), V(h)

    @property
    def lo(self):
        return self.c - self.h

    @property
    def hi(self):
        return self.c + self.h


def load_body():
    d = json.load(open(REF))
    out = {}
    for p in d["parts"]:
        if p["name"] == "HumanoidRootPart":
            continue
        x, y, z = p["pos"]
        sx, sy, sz = p["size"]
        out[p["name"]] = Part(p["name"], (-x, z, y), (sx / 2, sz / 2, sy / 2))
    return out


def build_body(body, coll):
    mat = SL.mat_simple("Body_Plastic", (0.32, 0.30, 0.28), 0.6)
    obs = []
    for name, p in body.items():
        bm = bmesh.new()
        SL.box(bm, p.c, V((p.h.x, 0, 0)), V((0, p.h.y, 0)), V((0, 0, p.h.z)))
        ob = SL.new_mesh_object("Body_" + name, bm, coll, [mat])
        ob["part"] = name
        obs.append(ob)
    return obs


# ------------------------------------------------------------------------------------------------ sections
def rrect(A, B, r, n, cx=0.0, cy=0.0, s0=0.0, s1=1.0, closed=True):
    """n points (and outward normals) on a rounded rectangle (half sizes A, B, corner radius r), by arc length.
    s = 0 is the front centre (-Y), increasing counter-clockwise seen from above (front -> +X side -> back -> -X)."""
    r = max(1e-4, min(r, A - 1e-4, B - 1e-4))
    pts, nrm = [], []
    # dense polyline starting at the front centre
    def arc(c, a0, a1, k=16):
        for i in range(k):
            a = a0 + (a1 - a0) * i / k
            pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
            nrm.append((math.cos(a), math.sin(a)))
    def line(p0, p1, nn, k=24):
        for i in range(k):
            t = i / k
            pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
            nrm.append(nn)
    line((0, -B), (A - r, -B), (0, -1), 12)
    arc((A - r, -B + r), -math.pi / 2, 0)
    line((A, -B + r), (A, B - r), (1, 0))
    arc((A - r, B - r), 0, math.pi / 2)
    line((A - r, B), (-A + r, B), (0, 1))
    arc((-A + r, B - r), math.pi / 2, math.pi)
    line((-A, B - r), (-A, -B + r), (-1, 0))
    arc((-A + r, -B + r), math.pi, 1.5 * math.pi)
    line((-A + r, -B), (0, -B), (0, -1), 12)
    pts.append((0, -B))
    nrm.append((0, -1))
    P, Nn = np.array(pts), np.array(nrm)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    acc = np.concatenate([[0], np.cumsum(seg)]) / seg.sum()
    if closed:
        s = s0 + (s1 - s0) * np.arange(n) / n
    else:
        s = s0 + (s1 - s0) * np.arange(n) / (n - 1)
    s = np.mod(s, 1.0)
    x = np.interp(s, acc, P[:, 0]) + cx
    y = np.interp(s, acc, P[:, 1]) + cy
    nx = np.interp(s, acc, Nn[:, 0])
    ny = np.interp(s, acc, Nn[:, 1])
    ln = np.maximum(np.hypot(nx, ny), 1e-9)
    return np.stack([x, y], 1), np.stack([nx / ln, ny / ln], 1), s


def corner_r(t, sink=SINK, margin=0.012):
    """largest corner radius whose OUTER wall (inner + t) still covers the box's vertical corner edge"""
    return max(0.0, (0.7071 * t - sink - margin) / 0.2929)


def tear_profile(nu, seed, tears=4, depth=0.25, rag=0.04, threads=0.018):
    """0..1 'how much of the length survives' per column: V rips, ragged columns and fraying threads (souls drape)"""
    rnd = random.Random(seed)
    S = np.linspace(0, 1, nu)
    t = np.ones(nu)
    for _ in range(tears):
        sc, ww, dd = rnd.uniform(0.04, 0.96), rnd.uniform(0.03, 0.10), rnd.uniform(0.35, 1.0) * depth
        t -= dd * np.clip(1 - np.abs(S - sc) / ww, 0, 1) ** 1.3
    t -= np.array([rnd.uniform(0, rag) for _ in S])
    t -= np.array([threads if i % 2 else 0.0 for i in range(nu)])
    return np.clip(t, 0.3, 1.0)


def dag_profile(nu, tabs, depth, seed=0, rag=0.02, sharp=0.45, jitter=0.25):
    """0..1 survive profile for a DAGGED hem: rounded tabs hanging down with V notches between (gothic scallops), each
    tab a little different, plus a ragged fray. tabs = tabs across the whole section."""
    rnd = random.Random(seed)
    per = [rnd.uniform(1 - jitter, 1.0) for _ in range(int(tabs) + 2)]
    S = np.linspace(0, 1, nu)
    out = []
    for s in S:
        k = int(s * tabs)
        tab = abs(math.sin(math.pi * s * tabs)) ** sharp  # 1 at the tab centre, 0 in the notch
        out.append(1.0 - depth * (1 - tab * per[min(k, len(per) - 1)]) - rnd.uniform(0, rag))
    return np.clip(np.array(out), 0.3, 1.0)


def catmull(pts, k=4, closed=False):
    """Catmull-Rom resample of a polyline (smooth rolled edges, cords)"""
    P = [V(p) for p in pts]
    n = len(P)
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = P[(i - 1) % n] if closed else P[max(i - 1, 0)]
        p1, p2 = P[i], P[(i + 1) % n]
        p3 = P[(i + 2) % n] if closed else P[min(i + 2, n - 1)]
        for q in range(k):
            t = q / k
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(P[-1])
    return out


def share_at_x(A, B, r, x_edge):
    """the rrect share s (0 = front centre, toward +X first) where the section first reaches x = x_edge"""
    xy, _, S = rrect(A, B, r, 2400)
    for k in range(len(S) // 2):
        if xy[k, 0] >= x_edge:
            return float(S[k])
    return 0.25


def fold_field(seed, folds=6.0, amp=0.03):
    """outward-only cloth folds: returns f(s, v) >= 0; grows toward the hem (v = 0)"""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    def f(s, v, k=1.0):
        g = (1 - v) ** 1.3
        w = (0.5 + 0.5 * math.sin(2 * math.pi * folds * s + ph[0] + 0.7 * math.sin(3 * v + ph[1])))
        w += 0.35 * (0.5 + 0.5 * math.sin(2 * math.pi * folds * 2.3 * s + ph[2] + 2.0 * v))
        w += 0.15 * (0.5 + 0.5 * math.sin(2 * math.pi * folds * 5.1 * s + ph[3] - 2.5 * v))
        return amp * k * g * w / 1.5
    return f


# ------------------------------------------------------------------------------------------------ loft + finish
def loft(name, rings, coll, mats, closed=True, fan_top=False, uvs=None):
    """rings: [ [V, ...], ... ] bottom -> top, counter-clockwise from above (outward-facing quads)"""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(vs[0])
    jmax = n if closed else n - 1
    for k in range(len(vs) - 1):
        for j in range(jmax):
            j2 = (j + 1) % n
            bm.faces.new((vs[k][j], vs[k][j2], vs[k + 1][j2], vs[k + 1][j]))
    if fan_top:
        c = sum((v.co for v in vs[-1]), V()) / n
        cv = bm.verts.new(c)
        for j in range(n):
            bm.faces.new((vs[-1][j], vs[-1][(j + 1) % n], cv))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return SL.new_mesh_object(name, bm, coll, mats)


def finish(ob, part, t=0.05, lining=False, bevel=0.012, bevel_angle=38, sharp=42, hem=None, solid=True, rim=True,
           seg=2, even=True):
    """thickness outward (inner wall = the built surface), hard bevelled rims, smooth-by-angle, souls attributes"""
    if solid and t > 0:
        m = ob.modifiers.new("Sol", "SOLIDIFY")
        m.thickness, m.offset, m.use_rim = t, 1.0, rim
        m.use_even_offset = even  # off for welded, folded-back shells (the hood peak): even offset throws verts out
        m.use_quality_normals = not even
        if lining and len(ob.data.materials) > 1:
            m.material_offset = 1  # inner wall = lining (checked: outer faces keep slot 0)
            m.material_offset_rim = 1  # the cut edges show the lining: a thin trim line on every hem and opening
        AL.apply_mods(ob)
    if bevel:
        b = ob.modifiers.new("Bev", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, seg, "ANGLE"
        b.angle_limit = math.radians(bevel_angle)
        b.miter_outer = "MITER_ARC"
        AL.apply_mods(ob)
    tag(ob, part, hem=hem, sharp=sharp)
    return ob


def tag(ob, part, hem=None, sharp=42):
    me = ob.data
    for p in me.polygons:
        p.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(sharp))
    except Exception as e:  # older API
        print("sharp", e)
    AL.store_wear(ob)
    AL.store_rest(ob)
    if hem is not None:
        P, _ = SL.world_np(ob)
        a = me.attributes.get("hem") or me.attributes.new("hem", "FLOAT", "POINT")
        a.data.foreach_set("value", np.clip(hem(P), 0, 1).astype(float))
    elif "hem" not in me.attributes:
        me.attributes.new("hem", "FLOAT", "POINT")
    ob["part"] = part
    return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def outward(bm):
    """flip any closed island whose signed volume is negative (recalc can guess wrong on thin domed plates)"""
    bm.faces.ensure_lookup_table()
    seen = set()
    for f in bm.faces:
        if f.index in seen:
            continue
        isl, st = [], [f]
        while st:
            g = st.pop()
            if g.index in seen:
                continue
            seen.add(g.index)
            isl.append(g)
            st.extend(h for e in g.edges for h in e.link_faces)
        vol = sum(g.verts[0].co.dot(g.verts[i].co.cross(g.verts[i + 1].co)) for g in isl for i in range(1, len(g.verts) - 1))
        if vol < 0:
            bmesh.ops.reverse_faces(bm, faces=isl)


def bm_piece(name, coll, mats, build, part, smooth_sharp=40, bevel=0.0):
    """small hard-surface bits (buckles, studs, pouches, blades) built straight into a bmesh"""
    bm = bmesh.new()
    build(bm)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bnd = [e for e in bm.edges if e.is_boundary]
    if bnd:  # every hardware bit is a closed solid (open tube ends read inside-out and leak light)
        res = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
        big = [f for f in res.get("faces", []) if len(f.verts) > 4]
        if big:  # concave fills (cusped plates) as triangles, so the normals solve cleanly
            bmesh.ops.triangulate(bm, faces=big)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    outward(bm)
    ob = SL.new_mesh_object(name, bm, coll, mats)
    if bevel:
        b = ob.modifiers.new("Bev", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 2, "ANGLE"
        b.angle_limit = math.radians(35)
        AL.apply_mods(ob)
    return tag(ob, part, sharp=smooth_sharp)


def join(obs, name):
    obs = [o for o in obs if o is not None]
    t = obs[0]
    if len(obs) > 1:
        SL.join_into(t, obs[1:])
    t.name = name
    t.data.name = name
    return t


# ------------------------------------------------------------------------------------------------ the shell
def shell(name, part, coll, mats, z0, z1, nu=64, nv=24, t=0.05, sink=SINK, A=None, B=None, cx=None, cy=None, r=None,
          grow=None, s0=0.0, s1=1.0, closed=True, tear=None, cap=None, bottom_cap=None, lining=False, bevel=0.012,
          hem_len=None, z_of=None, section=None, warp=None, trims=None, edge_trims=None, trim_apart=False, even=True):
    """a garment wall around `part` from z0 (hem) to z1.
    grow(s, v) -> extra outward offset (flare, folds; v = 0 at the hem, 1 at z1).
    tear: per-column survive profile (tear_profile) -> torn hem.
    cap: dict(rs=shoulder roll radius, hole=(hx, hy) or None, lift=extra height) closes the top (shoulders, arm tops).
    z_of(s, v, z) -> z: shape the hem line (sleeves hanging lower at the back, etc.)"""
    A = part.h.x - sink if A is None else A
    B = part.h.y - sink if B is None else B
    cx = part.c.x if cx is None else cx
    cy = part.c.y if cy is None else cy
    r = corner_r(t, sink) if r is None else r
    if section is not None:
        xy, nn, S = section
        nu = len(xy)
    else:
        xy, nn, S = rrect(A, B, r, nu, cx, cy, s0, s1, closed)
    rings = []
    for k in range(nv + 1):
        v = k / nv
        ring = []
        for j in range(nu):
            s = S[j] if section is not None else (j / nu if closed else j / (nu - 1))
            surv = tear[j] if tear is not None else 1.0
            zb = z1 - (z1 - z0) * surv
            z = zb + (z1 - zb) * v
            if z_of:
                z = z_of(s, v, z)
            g = grow(s, v) if grow else 0.0
            pt = V((xy[j, 0] + nn[j, 0] * g, xy[j, 1] + nn[j, 1] * g, z))
            ring.append(warp(s, v, pt) if warp else pt)
        rings.append(ring)
    if cap:
        rs = cap.get("rs", 0.12)
        hole = cap.get("hole")
        steps = cap.get("steps", 5)
        lift = cap.get("lift", 0.0)
        for k in range(1, steps + 1):  # shoulder roll
            th = (math.pi / 2) * k / steps
            d = rs * (1 - math.cos(th))
            xy2, nn2, _ = rrect(A - d, B - d, max(r - d, 0.01), nu, cx, cy, s0, s1, closed)
            z = z1 + rs * math.sin(th) + lift * (k / steps)
            rings.append([V((xy2[j, 0], xy2[j, 1], z)) for j in range(nu)])
        ztop = z1 + rs + lift
        A2, B2 = A - rs, B - rs
        if hole:
            hx, hy = hole
            for k in range(1, 5):
                q = k / 4
                a_, b_ = A2 + (hx - A2) * q, B2 + (hy - B2) * q
                rr = max(0.01, min(a_, b_) * (0.2 + 0.8 * q))
                xy2, _, _ = rrect(a_, b_, rr, nu, cx, cy, s0, s1, closed)
                rings.append([V((xy2[j, 0], xy2[j, 1], ztop + 0.01 * q)) for j in range(nu)])
        else:
            for k in range(1, 4):
                q = k / 3
                a_, b_ = max(A2 * (1 - q), 0.02), max(B2 * (1 - q), 0.02)
                xy2, _, _ = rrect(a_, b_, min(a_, b_) * 0.5, nu, cx, cy, s0, s1, closed)
                rings.append([V((xy2[j, 0], xy2[j, 1], ztop)) for j in range(nu)])
    ob = loft(name, rings, coll, mats, closed=closed, fan_top=bool(cap) and not cap.get("hole"))
    if bottom_cap:
        close_bottom(ob)
    zl = z0 - (0.3 if z_of else 0.0)
    hem = (lambda P: 1 - (P[:, 2] - zl) / (HEM if hem_len is None else hem_len))
    ob = finish(ob, part.name, t=t, lining=lining, bevel=bevel, hem=hem, even=even)
    if trims or edge_trims:
        def surf(j, zr):
            """the built (inner) surface point + its horizontal outward normal at column j, raw height zr"""
            s = S[j] if section is not None else (j / nu if closed else j / (nu - 1))
            surv = tear[j] if tear is not None else 1.0
            zb = z1 - (z1 - z0) * surv
            v = min(1.0, max(0.0, (zr - zb) / max(z1 - zb, 1e-6)))
            z = z_of(s, v, zr) if z_of else zr
            g = grow(s, v) if grow else 0.0
            n = V((nn[j, 0], nn[j, 1], 0.0))
            pt = V((xy[j, 0] + nn[j, 0] * g, xy[j, 1] + nn[j, 1] * g, z))
            return (warp(s, v, pt) if warp else pt), n
        def surf_n(j, zr):
            """point + the cloth's TRUE outward normal (flared hems tilt it: a horizontal offset is not a wall depth)"""
            p, n = surf(j, zr)
            pu, _ = surf(j, zr + 0.01)
            pd, _ = surf(j, zr - 0.01)
            tv = (pu - pd).normalized()
            th = V((0, 0, 1)).cross(n)
            nt = th.cross(tv).normalized()
            if nt.dot(n) < 0:
                nt = -nt
            return p, nt
        bm = bmesh.new()
        for tr in (trims or []):
            # a raised braid band round the garment at a fixed height above the hem: its back sits mid-wall in the
            # cloth, its face `raise` proud of the cloth (never on a cloth plane)
            lo, hi = z0 + tr["d"][0], z0 + tr["d"][1]
            inn, outr = t * 0.5, t + tr.get("lift", 0.03)
            zs = [lo, (lo + hi) / 2, hi]
            prof = []
            for zr, off in [(zs[0], inn), (zs[0], outr), (zs[1], outr + 0.006), (zs[2], outr), (zs[2], inn),
                            (zs[1], inn)]:
                ring = []
                for j in range(nu):
                    p, n = surf_n(j, zr)
                    ring.append(p + n * off)
                prof.append(ring)
            prof.append(prof[0])
            if not closed:  # end one column short of each cut edge: its end cap never lies on the cloth's rim face
                prof = [ring[2:-2] for ring in prof]
            m = len(prof[0])
            vs = [[bm.verts.new(p) for p in ring] for ring in prof]
            jmax = m if closed else m - 1
            for k in range(len(vs) - 1):
                for j in range(jmax):
                    j2 = (j + 1) % m
                    f = bm.faces.new((vs[k][j], vs[k][j2], vs[k + 1][j2], vs[k + 1][j]))
                    f.material_index = tr["mat"]
        for et in (edge_trims or []):
            # a flat braid down an opening edge (column j), from d above the hem to the top
            j = et["j"] % nu
            w, mat = et.get("w", 0.07), et["mat"]
            zr0, zr1 = z0 + et["d"], z1 - et.get("stop", 0.04)
            pts, nrm = [], []
            for q in np.linspace(0, 1, 14):
                p, n = surf(j, zr0 + (zr1 - zr0) * q)
                side = V((0, 0, 1)).cross(n).normalized() * (1 if j == 0 else -1)
                pts.append(p + n * (t * 0.5) + side * (w * 0.5 + 0.022))  # its side face clear of the cut edge
                nrm.append(n)
            for f in strap_path(bm, pts, nrm, w, t * 0.5 + et.get("lift", 0.03), mat):
                pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bnd = [e for e in bm.edges if e.is_boundary]
        if bnd:
            bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        tob = SL.new_mesh_object(name + "_Trim", bm, ob.users_collection[0], mats)
        b = tob.modifiers.new("Bev", "BEVEL")
        b.width, b.segments, b.limit_method = 0.006, 2, "ANGLE"
        b.angle_limit = math.radians(35)
        AL.apply_mods(tob)
        tag(tob, part.name)
        if trim_apart:  # its own mesh (tri budget): returns [cloth, braid]
            tob.name = tob.data.name = name + "Trim"
            return [ob, tob]
        ob = join([ob, tob], name)
    return ob


def close_bottom(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bnd = [e for e in bm.edges if e.is_boundary]
    zmin = min(v.co.z for v in bm.verts)
    low = [e for e in bnd if all(v.co.z < zmin + 1e-3 for v in e.verts)]
    if low:
        res = bmesh.ops.edgeloop_fill(bm, edges=low)
        for f in res.get("faces", []):
            f.normal_update()
            if f.normal.z > 0:
                f.normal_flip()
    bm.to_mesh(ob.data)
    bm.free()


# ------------------------------------------------------------------------------------------------ hood
def hood(name, head, coll, mats, z_rim=4.36, half_rim=0.76, half_mid=0.70, front_open=0.16, brow=0.72,
         peak=(0.0, 0.42, 0.70), peak_r=0.012, nu=72, t=0.055, seed=3, folds_amp=0.03, rim_roll=0.035, droop=0.0,
         fwd=0.06):
    """a cowl around the head box: open face (front_open = half the opening as a share of the perimeter at the rim,
    closing above `brow` of the way up), seated on the head's top edge, then a cone that keeps its peak.
    peak = (x, back, up) offset of the tip from the head's top centre."""
    top = head.hi.z
    hh = head.h.x
    rows = []  # (z, A, r, cy_shift, opening)
    # cowl walls: a full rim that hangs round the neck, narrowing up the sides, the whole cowl drawn forward so its
    # brow overhangs the face (deep shadow) while the back still clears the head
    zs = np.linspace(z_rim, top - 0.10, 10)
    for i, z in enumerate(zs):
        q = i / (len(zs) - 1)
        A = half_rim + (half_mid - half_rim) * q ** 0.7
        # the face opening narrows all the way up into a pointed arch under the brow (reads as cloth, not a visor)
        op = front_open * max(0.0, 1 - q / brow) ** 0.55
        rows.append((z, A, 0.32 - 0.10 * q, -fwd * q ** 0.8, op))
    # over the top edge: the hood rests here (inner wall sunk into the head's top rim)
    rows.append((top - 0.035, hh + 0.035, 0.16, -fwd * 0.6, 0.0))
    rows.append((top - SINK, hh - 0.01, 0.075, 0.0, 0.0))
    # the peak: a full, felted point swept back and down a little (keeps its shape, never a cone pointing up)
    tip = V((head.c.x + peak[0], head.c.y + peak[1], top + peak[2]))
    for i in range(1, 9):
        q = i / 8
        z = top + (tip.z - top) * math.sin(q * math.pi / 2) ** 0.9
        A = (hh - 0.01) * (1 - q) ** 0.85 + 0.03 * (1 - q) + peak_r
        rows.append((z, A, max(0.02, min(A * 0.7, 0.10 + 0.2 * q)), (tip.y - head.c.y) * q ** 1.4, 0.0))
    rnd_f = fold_field(seed, folds=5.0, amp=folds_amp)
    rings = []
    for k, (z, A, r, dy, op) in enumerate(rows):
        s0, s1 = op, 1.0 - op
        xy, nn, S = rrect(A, A, r, nu, head.c.x + peak[0] * (k / len(rows)) ** 2, head.c.y + dy, s0, s1, closed=False)
        v = k / (len(rows) - 1)
        ring = []
        for j in range(nu):
            s = S[j]
            g = rnd_f(s, min(1.0, v * 1.4)) * (1.0 + 0.8 * max(0.0, math.cos(2 * math.pi * (s - 0.5)))) if k < 10 else 0.0
            # rolled rim along the face opening and the bottom edge
            edge = max(0.0, 1 - min(j, nu - 1 - j) / 3.0) if op > 0.001 else 0.0
            g += rim_roll * edge
            if k == 0:
                g += rim_roll * 0.6
            p = V((xy[j, 0] + nn[j, 0] * g, xy[j, 1] + nn[j, 1] * g, z))
            if droop and k < 10:  # the back of the cowl hangs lower than the face edge
                p.z -= droop * (1 - v * 1.4) * max(0.0, math.cos(2 * math.pi * (s - 0.5))) if v < 0.7 else 0.0
            ring.append(p)
        rings.append(ring)
    ob = loft(name, rings, coll, mats, closed=False)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-3)  # weld the two edges where the face opening has closed
    # close the tip
    bnd = [e for e in bm.edges if e.is_boundary and all(v.co.z > top + 0.2 for v in e.verts)]
    if bnd:  # close the peak with a fan round its centre (an n-gon fill here is non-planar: the even-offset
        # solidify then throws its verts metres out - the 'spike' off the back of the hood)
        ring_v = list({v for e in bnd for v in e.verts})
        cen = bm.verts.new(sum((v.co for v in ring_v), V((0, 0, 0))) / len(ring_v))
        for e in bnd:
            a, b = e.verts
            f = e.link_faces[0]
            # keep the winding consistent with the neighbouring face (edge runs b->a in the new tri)
            loop = next(l for l in f.loops if l.edge == e)
            bm.faces.new((loop.link_loop_next.vert, loop.vert, cen))
    bm.to_mesh(ob.data)
    bm.free()
    hem = lambda P: 1 - (P[:, 2] - z_rim) / 0.45
    return finish(ob, head.name, t=t, lining=True, bevel=0.012, hem=hem)


def hood2(name, head, coll, mats, rows, tip, nu=64, t=0.055, roll_r=0.05, seed=3, folds_amp=0.035, droop=0.0,
          peak_rows=7, roll_seg=8, tail=None):
    """a soft cowl (souls pass 2): rounded sections that balloon round the box head, a soft crown running back into a
    swept peak, the face opening drawn forward under the brow (deep shadow cavity) and a THICK rolled edge (a lumpy
    tube) round the opening and the hem. The rolled edge rests on the face sides at the jaw: that is where the hood
    meets the head (no bucket rim on the head's top edge).
    rows: [(z, A, B, r, cy, x_edge or None)] bottom -> top (head-centred; x_edge = the opening's half width, None =
    closed above the brow); tip = (x, y, z) offset of the peak from the head centre column (y back, z absolute)."""
    R = list(rows)
    z_l, A_l, B_l, r_l, cy_l, _ = R[-1]
    for i in range(1, peak_rows + 1):
        q = i / peak_rows
        z = z_l + (tip[2] - z_l) * q ** 0.8
        A = A_l * (1 - q) ** 0.75 + 0.03 * (1 - q) + 0.02 + 0.06 * q  # a soft, full peak with a blunt felted end
        # (the end ring stays wider than the wall: a thinner tip makes the even-offset solidify shoot out)
        B = B_l * (1 - q) ** 0.75 + 0.03 * (1 - q) + 0.02 + 0.06 * q
        R.append((z, A, B, min(A, B) * 0.9, cy_l + (tip[1] - cy_l) * q ** 1.3, None, tip[0] * q ** 2))
    R = [r if len(r) == 7 else tuple(r) + (0.0,) for r in R]
    ff = fold_field(seed, folds=5.0, amp=folds_amp)
    top = head.hi.z
    rings, edge_l, edge_r, nrm_l, nrm_r = [], [], [], [], []
    first_closed = None
    for k, (z, A, B, r, cy, xe, dx) in enumerate(R):
        op = share_at_x(A, B, r, xe) if xe is not None else 0.0
        xy, nn, S = rrect(A, B, r, nu, head.c.x + dx, head.c.y + cy, op, 1.0 - op, closed=False)
        v = k / (len(R) - 1)
        ring = []
        for j in range(nu):
            s = S[j]
            fade = min(1.0, min(j, nu - 1 - j) / 5.0) if xe is not None else min(1.0, 0.25 + min(j, nu - 1 - j) / 6.0)
            g = ff(s, min(1.0, v * 1.5)) * fade if z < top + 0.2 else 0.0
            p = V((xy[j, 0] + nn[j, 0] * g, xy[j, 1] + nn[j, 1] * g, z))
            if droop and k < 3:  # the back of the cowl hangs lower than the face edge
                p.z -= droop * (1 - k / 3) * max(0.0, math.cos(2 * math.pi * (s - 0.5))) ** 2
            ring.append(p)
        rings.append(ring)
        if xe is not None:
            edge_l.append(ring[0])
            edge_r.append(ring[-1])
            nrm_l.append(V((nn[0, 0], nn[0, 1], 0)))
            nrm_r.append(V((nn[-1, 0], nn[-1, 1], 0)))
        elif first_closed is None:
            first_closed = k
    ob = loft(name, rings, coll, mats, closed=False)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-3)  # weld the seam where the opening has closed
    bnd = [e for e in bm.edges if e.is_boundary and all(v.co.z > top + 0.1 for v in e.verts)]
    if bnd:  # close the peak with a fan round its centre (an n-gon fill here is non-planar: the even-offset
        # solidify then throws its verts metres out - the 'spike' off the back of the hood)
        ring_v = list({v for e in bnd for v in e.verts})
        cen = bm.verts.new(sum((v.co for v in ring_v), V((0, 0, 0))) / len(ring_v))
        for e in bnd:
            a, b = e.verts
            f = e.link_faces[0]
            # keep the winding consistent with the neighbouring face (edge runs b->a in the new tri)
            loop = next(l for l in f.loops if l.edge == e)
            bm.faces.new((loop.link_loop_next.vert, loop.vert, cen))
    bm.to_mesh(ob.data)
    bm.free()
    hem = lambda P: 1 - (P[:, 2] - R[0][0] + droop) / 0.5
    ob = finish(ob, head.name, t=t, lining=True, bevel=0.012, hem=hem, even=False)
    # the rolled edge: hem (round the back) -> up the +X side of the opening -> over the brow arch -> down the -X side
    hem_pts = [rings[0][j] + V((rings[0][j].x - head.c.x, rings[0][j].y - head.c.y - R[0][4], 0)).normalized() * (t * 0.5)
               for j in range(nu - 1, -1, -1)]
    up_l = [p + n * (t * 0.5) for p, n in zip(edge_l, nrm_l)]
    dn_r = [p + n * (t * 0.5) for p, n in zip(edge_r, nrm_r)]
    arch = rings[first_closed][0] + V((0, -t * 0.5, 0.0))
    path = hem_pts[:-1] + up_l + [arch] + list(reversed(dn_r))[:-1] + [hem_pts[0]]
    path = catmull(path, k=2)
    rnd = random.Random(seed + 7)
    rad = [roll_r * (0.9 + 0.2 * (0.5 + 0.5 * math.sin(i * 0.9 + rnd.uniform(0, 0.4)))) for i in range(len(path))]
    rb = bmesh.new()
    SL.tube(rb, path, rad, seg=roll_seg, mat=0, cap=True)
    rob = SL.new_mesh_object(name + "_Roll", rb, coll, mats)
    tag(rob, head.name)
    parts = [ob, rob]
    if tail:  # a liripipe: a tapering tube that starts inside the head (seated there), breaks out through the back
        # of the crown and falls back and down; lumpy so it reads as soft cloth
        pts, rads = tail
        P = catmull([V(p) for p in pts], k=4)
        R = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(rads)), rads)
        rnd2 = random.Random(seed + 11)
        R = [float(r_) * (0.94 + 0.12 * rnd2.random()) for r_ in R]
        tb = bmesh.new()
        SL.tube(tb, P, R, seg=14, mat=0, cap=True)
        tob = SL.new_mesh_object(name + "_Tail", tb, coll, mats)
        tag(tob, head.name)
        parts.append(tob)
    return join(parts, name)


def add_creases(m, strength=0.7, scale=2.6, seed=0.0, darken=0.35):
    """fold creases into the material's own normal (the baker bakes it into the normal map) and a touch of
    shadow in the crease valleys (baked into the colour): drapery lines falling from above, wavy, never a grid"""
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    rest = AL.attr(m, "rest", -2600, -1400).outputs["Vector"]
    def band(rot, sc, dist):
        mp = AL.N(m, "ShaderNodeMapping", -2300, -1400)
        AL.L(m, rest, mp.inputs["Vector"])
        mp.inputs["Rotation"].default_value = (0.25 * math.sin(seed + rot), 0.2 * math.cos(seed), rot)
        mp.inputs["Location"].default_value = (seed * 0.37, seed * 0.11, 0)
        w = AL.N(m, "ShaderNodeTexWave", -2100, -1400)
        AL.L(m, mp.outputs[0], w.inputs["Vector"])
        w.wave_type = "BANDS"
        w.bands_direction = "X"
        w.wave_profile = "SIN"
        w.inputs["Scale"].default_value = sc
        w.inputs["Distortion"].default_value = dist
        w.inputs["Detail"].default_value = 2.0
        w.inputs["Detail Scale"].default_value = 1.5
        return w.outputs["Fac"]
    a = band(0.12, scale, 1.4)  # low distortion: long falling folds (high distortion read as bark / scales)
    b = band(-0.18, scale * 1.37, 1.1)
    c = band(0.3, scale * 0.8, 1.6)
    q = AL.mathn(m, "MINIMUM", AL.mathn(m, "MINIMUM", a, b, -1900, -1400), c, -1800, -1400)
    groove = AL.maprange(m, q, 0.0, 0.12, 1, 0, -1700, -1400)  # 1 in a crease valley
    h = AL.mathn(m, "SUBTRACT", 1.0, groove, -1600, -1450)
    bp = AL.N(m, "ShaderNodeBump", -1450, -1400)
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = 0.03
    AL.L(m, h, bp.inputs["Height"])
    nin = p.inputs["Normal"]
    if nin.is_linked:
        AL.L(m, nin.links[0].from_socket, bp.inputs["Normal"])
    AL.L(m, bp.outputs[0], nin)
    bc = p.inputs["Base Color"]
    if bc.is_linked and darken:
        src = bc.links[0].from_socket
        shade = AL.mixc(m, AL.mathn(m, "MULTIPLY", groove, darken, -1500, -1300), src, (0.0, 0.0, 0.0), -1300, -1300)
        AL.L(m, shade, bc)
        sh = p.inputs.get("Sheen Tint")
        if sh is not None and sh.is_linked:
            AL.L(m, shade, sh)
    return m


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ straps + hardware
def strap_loop(name, part, coll, mats, z, h, off, A=None, B=None, cx=None, cy=None, t=0.035, nu=48, r=None, tilt=0.0,
               tilt_dir=0.0):
    """a flat band (belt, boot strap, bracer strap) all the way round a part at height z, `off` out from the box"""
    A = (part.h.x if A is None else A) + off
    B = (part.h.y if B is None else B) + off
    cx = part.c.x if cx is None else cx
    cy = part.c.y if cy is None else cy
    r = (0.03 + off) if r is None else r
    xy, nn, S = rrect(A, B, r, nu, cx, cy)
    rings = []
    for dz in (-h / 2, h / 2):
        ring = []
        for j in range(nu):
            ang = 2 * math.pi * S[j]
            zz = z + dz + tilt * math.cos(ang - tilt_dir)
            ring.append(V((xy[j, 0], xy[j, 1], zz)))
        rings.append(ring)
    ob = loft(name, rings, coll, mats, closed=True)
    return finish(ob, part.name, t=t, bevel=0.008, bevel_angle=30, seg=2)


def buckle_on(bm, p, n, up, w, h, mat, bar=0.018, depth=0.022):
    SL.buckle(bm, p, n, up, w, h, bar=bar, depth=depth, mat=mat)


def stud(bm, p, n, r=0.03, h=0.02, mat=0):
    AL.rivet(bm, V(p) - V(n) * 0.004, n, r=r, h=h, mat=mat, seg=8)


def plate(bm, c, ex, ey, ez, mat=0):
    SL.box(bm, V(c), V(ex), V(ey), V(ez), mat)


def strap_path(bm, pts, n_out, w, th, mat=0):
    """a flat strap along a polyline lying on a surface (n_out = the surface normal per point)"""
    P = [V(p) for p in pts]
    N = [V(n).normalized() for n in n_out]
    rows = []
    for k, p in enumerate(P):
        d = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
        side = d.cross(N[k]).normalized()
        rows.append([p - side * w / 2, p + side * w / 2, p + side * w / 2 + N[k] * th, p - side * w / 2 + N[k] * th])
    vs = [[bm.verts.new(q) for q in r] for r in rows]
    out = []
    for k in range(len(vs) - 1):
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            out.append(bm.faces.new((vs[k][a], vs[k][b], vs[k + 1][b], vs[k + 1][a])))
    out.append(bm.faces.new((vs[0][3], vs[0][2], vs[0][1], vs[0][0])))
    out.append(bm.faces.new((vs[-1][0], vs[-1][1], vs[-1][2], vs[-1][3])))
    for f in out:
        f.material_index = mat
    return out


def cyl(bm, a, b, r, seg=10, mat=0, r2=None):
    SL.tube(bm, [V(a), V(b)], [r, r if r2 is None else r2], seg=seg, mat=mat, cap=True)


# ------------------------------------------------------------------------------------------------ split skirts, capes
def u_section(side, x_front, x_back, x_out, cy, B, r, n):
    """the half of a robe skirt that rides ONE leg: from its front edge (x_front, may cross the centre to overlap the
    other half) round the OUTER side to its back edge (x_back). side = +1 left leg (+X), -1 right leg. ccw order."""
    if side > 0:
        xi = min(x_front, x_back) - 1e-3
        A = (x_out - xi) / 2
        cx = xi + A
    else:
        xi = max(x_front, x_back) + 1e-3
        A = (xi - x_out) / 2
        cx = x_out + A
    rr = max(1e-4, min(r, A - 1e-4, B - 1e-4))
    per = 4 * (A - rr) + 4 * (B - rr) + 2 * math.pi * rr
    if side > 0:
        s0 = -(cx - x_front) / per
        s1 = 0.5 + (cx - x_back) / per
    else:
        s0 = 0.5 - (x_back - cx) / per
        s1 = 1.0 + (x_front - cx) / per
    xy, nn, S = rrect(A, B, rr, n, cx, cy, s0, s1, closed=False)
    S = (S - np.mod(s0, 1.0)) % 1.0
    S = S / max(S.max(), 1e-6)  # 0 at the first column -> 1 at the last
    return xy, nn, S


def yoke_cape(name, part_name, coll, mats, A, B, z_top, rs, hem_z, neck, nu=64, nv=20, s0=0.0, s1=1.0, closed=True,
              cx=0.0, cy=0.0, r=0.12, grow=None, tear=None, collar=None, t=0.05, lining=True, wall_top=None,
              flare=None, neck_r=0.06, tuck=None, roll_steps=5, flat_steps=5, slope=None, even=True):
    """a cape/mantle that rests on the shoulder tops: walls hang from z_top - rs down to hem_z(s) (torn), roll over a
    shoulder edge of radius rs, run in flat across the top to the neck opening (hx, hy) and optionally rise into a
    stand collar (dict h=height, flare=out at the top). A/B = half sizes of the hanging wall's INNER side."""
    xy0, nn0, S = rrect(A, B, r, nu, cx, cy, s0, s1, closed)
    ztw = z_top - rs if wall_top is None else wall_top
    rings = []
    for k in range(nv + 1):
        v = k / nv
        ring = []
        for j in range(nu):
            s = (j / nu) if closed else (j / (nu - 1))
            zh = hem_z(s)
            if tear is not None:
                zh = ztw - (ztw - zh) * tear[j]
            z = zh + (ztw - zh) * v
            g = (grow(s, v) if grow else 0.0) + (flare(s) * (1 - v) ** 1.6 if flare else 0.0)
            ring.append(V((xy0[j, 0] + nn0[j, 0] * g, xy0[j, 1] + nn0[j, 1] * g, z)))
        rings.append(ring)
    for k in range(1, roll_steps + 1):
        th = (math.pi / 2) * k / roll_steps
        d = rs * (1 - math.cos(th))
        xy2, _, _ = rrect(A - d, B - d, max(r - d, 0.02), nu, cx, cy, s0, s1, closed)
        rings.append([V((xy2[j, 0], xy2[j, 1], ztw + rs * math.sin(th))) for j in range(nu)])
    A2, B2 = A - rs, B - rs
    hx, hy = neck
    for k in range(1, flat_steps + 1):
        q = k / flat_steps
        a_, b_ = A2 + (hx - A2) * q, B2 + (hy - B2) * q
        xy2, _, _ = rrect(a_, b_, max(r - rs, 0.02) * (1 - q) + neck_r * q, nu, cx, cy, s0, s1, closed)
        rings.append([V((xy2[j, 0], xy2[j, 1], z_top + 0.015 * q)) for j in range(nu)])
    if collar:
        for k in range(1, 5):
            q = k / 4
            fl = collar.get("flare", 0.0) * q ** 2
            xy2, _, _ = rrect(hx + fl, hy + fl, neck_r + fl, nu, cx, cy, s0, s1, closed)
            rings.append([V((xy2[j, 0], xy2[j, 1], z_top + 0.015 + collar["h"] * q)) for j in range(nu)])
    if slope is not None:  # the shoulders fall away from the neck: everything drops by slope(|x|) (0 at the neck)
        rings = [[V((p.x, p.y, p.z + slope(abs(p.x - cx)))) for p in ring] for ring in rings]
    if tuck is not None:  # the neck edge turns down into the garment below and the body box (where it is seated)
        xy2, _, _ = rrect(hx, hy, neck_r, nu, cx, cy, s0, s1, closed)
        for k in range(1, 4):  # from the (sloped) neck edge down to the ABSOLUTE tuck height
            ring = []
            for j in range(nu):
                zs = z_top + 0.015 + (slope(abs(xy2[j, 0] - cx)) if slope else 0.0)
                ring.append(V((xy2[j, 0], xy2[j, 1], zs + (tuck - zs) * k / 3)))
            rings.append(ring)
    ob = loft(name, rings, coll, mats, closed=closed)
    zmin = min(hem_z(s) for s in np.linspace(0, 1, 33)) - (abs(slope(A)) if slope else 0.0)
    hem = lambda P: 1 - (P[:, 2] - zmin) / HEM
    return finish(ob, part_name, t=t, lining=lining, bevel=0.012, hem=hem, even=even)


def neck_roll(name, part_name, coll, mats, cz, A, B, r, rad_out, rad_up, nu=64, nk=12, seed=0, amp=0.02, t=0.0):
    """a thick wrapped scarf: a closed tube following a rounded rect round the neck, its section an ellipse
    (rad_out across, rad_up tall) with lumpy wraps along it. Closed volume, no solidify."""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(3)]
    xy, nn, S = rrect(A, B, r, nu)
    rings = []
    for k in range(nk):
        a = 2 * math.pi * k / nk
        ring = []
        for j in range(nu):
            s = S[j]
            wob = 1 + amp / max(rad_out, 1e-3) * (math.sin(2 * math.pi * 5 * s + ph[0] + 0.8 * a) +
                                                   0.5 * math.sin(2 * math.pi * 11 * s + ph[1]))
            ro, ru = rad_out * wob, rad_up * (1 + 0.5 * (wob - 1))
            c = V((xy[j, 0], xy[j, 1], cz))
            n = V((nn[j, 0], nn[j, 1], 0))
            ring.append(c + n * (ro * math.cos(a)) + V((0, 0, ru * math.sin(a))))
        rings.append(ring)
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    for k in range(nk):
        k2 = (k + 1) % nk
        for j in range(nu):
            j2 = (j + 1) % nu
            bm.faces.new((vs[k][j], vs[k][j2], vs[k2][j2], vs[k2][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = SL.new_mesh_object(name, bm, coll, mats)
    return tag(ob, part_name)


def strip(name, part_name, coll, mats, pts, normals, width, nw=8, t=0.03, tear=None, seed=0, amp=0.012,
          lining=False):
    """a hanging cloth strip (scarf tail, stole, flap) along pts (top -> bottom) lying on normals; folds across it,
    optional torn end"""
    rnd = random.Random(seed)
    ph = rnd.uniform(0, 6.28)
    P = [V(p) for p in pts]
    N = [V(n).normalized() for n in normals]
    rings = []
    L = len(P)
    for k in range(L - 1, -1, -1):  # bottom -> top so the loft faces point along +normal
        d = (P[min(k + 1, L - 1)] - P[max(k - 1, 0)]).normalized()
        side = N[k].cross(d).normalized()
        v = k / (L - 1)
        ring = []
        for i in range(nw):
            u = i / (nw - 1) - 0.5
            cut = 0.0
            if tear is not None and k == L - 1:
                cut = tear[i]
            fold = amp * (0.5 + 0.5 * math.sin(2 * math.pi * 2.2 * u + ph + 3 * v)) * (0.3 + 0.7 * v)
            ring.append(P[k] + side * u * width + N[k] * fold + d * (-cut))
        rings.append(ring)
    ob = loft(name, rings, coll, mats, closed=False)
    return finish(ob, part_name, t=t, lining=lining, bevel=0.008)
