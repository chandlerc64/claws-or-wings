# qkit.py - DF3 copy of the RobloxKit Hollow Errant plate toolkit (examples/hollow/blender/q1/qkit.py, Fishlez / Captain Quad
# method: smooth many-sided shells, sharp edges only where a plate ends, watertight all-quad shells, detail PAINTED per pixel).
# DF3 changes: the body is the LOCKED R15 Man body (../reference/r15_model.json + parts/*.obj, Atlas run 887), not the kit's
# r15_official blocky boxes; band rings may carry their own centre (z, rx, ry, cx, cy) so a plate follows a tapered, slanted limb.
# Frame: Blender x = -Roblox X (the character's LEFT is +x), y = Roblox Z (FRONT = -y), z = up. 1 unit = 1 stud. Floor z = 0.
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lightkit import vnoise, fbm, smooth, stroke, raster, uv_islands, stretched

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "..", "reference")
_J = json.load(open(os.path.join(REF, "r15_model.json")))
R15 = {p["Name"]: p for p in _J["Parts"]}
FLOOR = -min(R15[f]["CFrame"][1] - R15[f]["Size"][1] / 2 for f in ("LeftFoot", "RightFoot"))   # Roblox Y of the soles -> z 0

def to_b(X, Y, Z):
    """Roblox (HumanoidRootPart space) -> Blender frame"""
    return V((-X, Z, Y + FLOOR))

def box_of(name):
    """(centre, half size) of a body part in the Blender frame"""
    p = R15[name]; cf, sz = p["CFrame"], p["Size"]
    return to_b(cf[0], cf[1], cf[2]), V((sz[0] / 2, sz[2] / 2, sz[1] / 2))

_MESH = {}
def body_mesh(name):
    """the body part's real mesh (parts/<name>.obj, true size) in the Blender frame: (verts (n, 3), faces [index lists])"""
    if name in _MESH: return _MESH[name]
    c, h = box_of(name)
    fn = os.path.join(REF, "parts", ("Head_box" if name == "Head" else name) + ".obj")
    vs, fs = [], []
    for l in open(fn):
        if l.startswith("v "): vs.append(tuple(map(float, l.split()[1:4])))
        elif l.startswith("f "): fs.append([int(t.split("/")[0]) - 1 for t in l.split()[1:]])
    a = np.array(vs, np.float64)
    _MESH[name] = (np.stack([c[0] - a[:, 0], c[1] + a[:, 2], c[2] + a[:, 1]], 1), fs); return _MESH[name]

def body_verts(name): return body_mesh(name)[0]

def section(name, z):
    """the points where the part's mesh edges cross the plane at height z"""
    v, fs = body_mesh(name); pts = []
    for f in fs:
        for i in range(len(f)):
            p, q = v[f[i]], v[f[(i + 1) % len(f)]]
            if (p[2] - z) * (q[2] - z) < 0:
                t = (z - p[2]) / (q[2] - p[2]); pts.append(p + (q - p) * t)
    return np.array(pts)

def slice_of(name, z):
    """the body part's cross-section at height z: (cx, cy, rx, ry) = centre and half extents"""
    b = section(name, z)
    if len(b) < 3: raise ValueError("no section of %s at z %.3f" % (name, z))
    lo, hi = b.min(0), b.max(0)
    return (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2

def fit_rings(name, zs, pad, grow=None, sq_x=1.0, sq_y=1.0, hold=None):
    """band rings [(z, rx, ry, cx, cy)] that clear the real part mesh by pad at each z; grow(f) adds extra flare (f 0 top .. 1 bottom);
    hold = (cx, cy) keeps one centre for every ring"""
    out = []
    for k, z in enumerate(zs):
        f = k / max(len(zs) - 1, 1); cx, cy, rx, ry = slice_of(name, z)
        if hold: cx, cy = hold
        g = grow(f) if grow else 0.0
        out.append((z, rx * sq_x + pad + g, ry * sq_y + pad + g, cx, cy))
    return out

# ---------------------------------------------------------------- palette: region -> shadow / mid / light, and a kind
PLATE, TRIM, HORN, CLOTH, UNDER, CLAW, HID, WRAP, STONE = range(9)
METAL, BONE, FABRIC, LEATHER, NONE, BIND, ROCK = range(7)
KIND = np.array([METAL, METAL, BONE, FABRIC, LEATHER, METAL, NONE, BIND, ROCK])
TONES = np.array([
    [(0.055, 0.042, 0.048), (0.190, 0.150, 0.152), (0.430, 0.355, 0.340)],   # PLATE  charcoal steel, cool shadow, warm light
    [(0.100, 0.082, 0.090), (0.310, 0.265, 0.262), (0.640, 0.570, 0.545)],   # TRIM   brighter worn steel (bosses, collars)
    [(0.050, 0.042, 0.045), (0.170, 0.150, 0.150), (0.430, 0.400, 0.385)],   # HORN   dark ribbed horn
    [(0.036, 0.028, 0.032), (0.135, 0.105, 0.108), (0.330, 0.270, 0.262)],   # CLOTH  burnt black-red cloth
    [(0.022, 0.020, 0.024), (0.060, 0.056, 0.062), (0.130, 0.125, 0.135)],   # UNDER  black leather between plates
    [(0.200, 0.190, 0.200), (0.480, 0.465, 0.460), (0.820, 0.800, 0.770)],   # CLAW   pale steel talons
    [(0.060, 0.055, 0.060), (0.060, 0.055, 0.060), (0.060, 0.055, 0.060)],   # HID
    [(0.300, 0.250, 0.200), (0.600, 0.530, 0.430), (0.860, 0.800, 0.680)],   # WRAP   pale cloth binding on a grip, and its tails
    [(0.150, 0.095, 0.085), (0.470, 0.355, 0.270), (0.790, 0.660, 0.500)],   # STONE  warm cathedral sandstone
], np.float64)
STONE_PALE = np.array((0.940, 0.850, 0.700))    # a fresh chip in sandstone
PALE = np.array((0.760, 0.645, 0.590))          # the chipped silver of every worn edge
EMBER = np.array((0.95, 0.13, 0.03))            # what the cracks throw on the steel beside them

def se(c, n):
    return math.copysign(abs(c) ** (2.0 / n), c)

def ring_pt(c, rx, ry, a, sq, inner, z):
    """a point of a rounded-box ring: a = 0 is the FRONT (-y), a = pi/2 the +x side. inner < 1 thins the side toward the body's middle"""
    x = rx * se(math.sin(a), sq)
    if x * (1 if c[0] >= 0 else -1) < 0: x *= inner
    return V((c[0] + x, c[1] - ry * se(math.cos(a), sq), z))

def bump(a, at, w, p=1.5):
    return max(0.0, 1 - abs(wrap(a - at)) / w) ** p

def shape_pt(sh, a, rx, ry, z, w, inset=0.0):
    """a point of a band: the rounded box, plus its keel, its winged rim (weighted by w, 1 at the rim) and its hem"""
    k = 1.0 + sh["wing"] * w * sum(bump(a, at, sh["ww"]) for at in sh["wing_at"])
    p = ring_pt(sh["c"], (rx - inset) * k, (ry - inset) * k, a, sh["sq"], sh["inner"], z + (sh["hem"](a) * w if sh["hem"] else 0.0))
    if sh["prow"]: p.y -= sh["prow"] * (0.6 + 0.4 * w) * bump(a, 0.0, sh["pw"], 1.0)
    if sh["spine"]: p.y += sh["spine"] * (0.6 + 0.4 * w) * bump(a, math.pi, sh["pw"], 1.0)
    return p

def surf(b, a, z):
    """(point, outward normal) on a band's outer surface at angle a and height z (z counted without the hem)"""
    R = b["rings"]; k = 0
    while k < len(R) - 2 and z < R[k + 1][0]: k += 1
    (z0, x0, y0), (z1, x1, y1) = R[k][:3], R[k + 1][:3]; b = dict(b, c=R[k][3:5]) if len(R[k]) == 5 else b; f = min(max((z0 - z) / max(z0 - z1, 1e-9), 0), 1); w0, w1 = b["hemw"][k], b["hemw"][k + 1]
    pt = lambda aa, ff: shape_pt(b, aa, x0 + (x1 - x0) * ff, y0 + (y1 - y0) * ff, z0 + (z1 - z0) * ff, w0 + (w1 - w0) * ff)
    p = pt(a, f); n = (pt(a + 0.02, f) - pt(a - 0.02, f)).cross(pt(a, min(f + 0.02, 1)) - pt(a, max(f - 0.02, 0)))
    n = n.normalized(); c3 = V((b["c"][0], b["c"][1], p.z))
    return p, (n if n.dot(p - c3) > 0 else -n)

# ---------------------------------------------------------------- hems: how far a band's lower rim dips at angle a (0 = front, pi/2 = the character's left)
def wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi
def vhem(depth, at=0.0, width=1.1, power=1.0):
    return lambda a: -depth * max(0.0, 1 - abs(wrap(a - at)) / width) ** power
def hems(*fs):
    return lambda a: sum(f(a) for f in fs)

class Suit:
    """one atlas: many shells in one bmesh. Face layers: region (paint), part (one per shell), piece (the MeshPart it ships in)."""
    def __init__(s, name):
        s.name = name; s.bm = bmesh.new()
        s.REG = s.bm.faces.layers.int.new("region"); s.PART = s.bm.faces.layers.int.new("part"); s.PIECE = s.bm.faces.layers.int.new("piece")
        s.THR = s.bm.edges.layers.float.new("thr")
        s.seams = []; s.parts = []; s.pieces = []; s.cur = -1; s.rivets = []; s.grain = []; s.wear = []; s.vcol = {}

    def piece(s, name, rides, kind="Armour", hinge=None, axis=None, mirror=False, with_=None, extra=None):
        s.pieces.append(dict(name=name, rides=rides, kind=kind, hinge=hinge, axis=axis, mirror=mirror, with_=with_, extra=extra or {})); s.cur = len(s.pieces) - 1

    def new_part(s, label, grain=(0, 0, 1), wear=1.0):
        s.parts.append(label); s.grain.append(V(grain).normalized()); s.wear.append(wear); return len(s.parts) - 1

    def face(s, vs, reg, part):
        f = s.bm.faces.new(vs); f[s.REG] = reg; f[s.PART] = part; f[s.PIECE] = s.cur; f.smooth = True
        for e in f.edges:
            if e[s.THR] == 0: e[s.THR] = 32.0
        return f

    def thr(s, a, b, deg):
        e = s.bm.edges.get((a, b))
        if e: e[s.THR] = deg

    def ladder(s, ring, reg, part):
        n = len(ring); assert n % 2 == 0
        for i in range(n // 2 - 1): s.face([ring[i], ring[i + 1], ring[n - 2 - i], ring[n - 1 - i]], reg, part)

    # ---- a ring lame: a thick band round a limb. rings = [(z, rx, ry)] top to bottom. The lower rim dips by hem(angle); prow = a
    # sharp keel down the front (spine = down the back); wing = the rim's side corners flick outward (the chevron lame of the sheet)
    def band(s, c, rings, N=20, th=0.07, sq=2.7, hem=None, hemw=None, top=None, reg=PLATE, top_reg=None, inner_reg=HID, label="band", rivets=(), rivet_r=0.022, rivet_up=0.10,
             inner=1.0, prow=0.0, pw=1.0, spine=0.0, wing=0.0, ww=0.55, wing_at=(math.pi / 2, -math.pi / 2)):
        part = s.new_part(label); m = len(rings); hemw = hemw or [0.0] * (m - 1) + [1.0]; top_reg = reg if top_reg is None else top_reg
        sh = dict(c=c, sq=sq, inner=inner, hem=hem, prow=prow, pw=pw, spine=spine, wing=wing, ww=ww, wing_at=wing_at, rings=rings, hemw=hemw)
        def ring(k, inset):
            z, rx, ry = rings[k][:3]; shk = dict(sh, c=rings[k][3:5]) if len(rings[k]) == 5 else sh
            return [s.bm.verts.new(shape_pt(shk, 2 * math.pi * i / N, rx, ry, z, hemw[k], inset) + V((0, 0, top(2 * math.pi * i / N) if (top and k == 0) else 0.0))) for i in range(N)]
        O = [ring(k, 0.0) for k in range(m)]; I = [ring(k, th) for k in range(m)]
        seq = O + I[::-1]; regs = [reg] * (m - 1) + [reg] + [inner_reg] * (m - 1) + [top_reg]
        for k in range(len(seq)):
            a, b = seq[k], seq[(k + 1) % len(seq)]
            for i in range(N): s.face([a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]], regs[k], part)
        keel = {0} if prow else set()
        if spine: keel.add(N // 2)
        for k in range(m - 1):
            for i in range(N): s.thr(O[k][i], O[k + 1][i], 12.0 if i in keel else 100.0); s.thr(I[k][i], I[k + 1][i], 100.0)
        for k in range(1, m - 1):
            for i in range(N): s.thr(O[k][i], O[k][(i + 1) % N], 40.0)
        b_ = N // 2
        for L in (O, I): s.seams.extend((L[k][b_], L[k + 1][b_]) for k in range(m - 1))
        s.seams.append((O[0][b_], I[0][b_])); s.seams.append((O[-1][b_], I[-1][b_]))
        if prow: s.seams.extend((O[k][0], O[k + 1][0]) for k in range(m - 1))
        for a in rivets:
            z, rx, ry = rings[-1][:3]; z2, rx2, ry2 = rings[-2][:3]
            sa = dict(sh, c=rings[-1][3:5]) if len(rings[-1]) == 5 else sh; sb = dict(sh, c=rings[-2][3:5]) if len(rings[-2]) == 5 else sh
            pa = shape_pt(sa, a, rx, ry, z, hemw[-1]); pb = shape_pt(sb, a, rx2, ry2, z2, hemw[-2])
            s.rivets.append((pa + (pb - pa).normalized() * rivet_up, rivet_r))
        sh.update(part=part, O=O, I=I); return sh

    # ---- a closed solid from rings [(z, rx, ry, cx, cy)] (a boot, a fist, a skull): ladder caps, all quads
    def pod(s, rings, N=20, sq=2.7, reg=PLATE, cap0=HID, cap1=HID, label="pod", inner=1.0, soft=38.0):
        part = s.new_part(label); L = []
        for z, rx, ry, cx, cy in rings:
            L.append([s.bm.verts.new(ring_pt((cx, cy), rx, ry, 2 * math.pi * (i + 0.5) / N, sq, inner, z)) for i in range(N)])
        for k in range(len(L) - 1):
            a, b = L[k], L[k + 1]
            for i in range(N): s.face([a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]], reg, part); s.thr(a[i], b[i], 100.0)
        for k in range(1, len(L) - 1):
            for i in range(N): s.thr(L[k][i], L[k][(i + 1) % N], soft)
        s.ladder(list(reversed(L[0])), cap0, part); s.ladder(L[-1], cap1, part)
        if cap1 != HID:
            for i in range(N): s.thr(L[-1][i], L[-1][(i + 1) % N], 100.0)
        s.seams.extend((L[k][N // 2], L[k + 1][N // 2]) for k in range(len(L) - 1))
        return dict(part=part, L=L)

    # ---- a thin ribbon lying on a surface: pts = [(position, normal)], w wide (a crack of light)
    def ribbon(s, pts, w=0.045, th=0.03, lift=0.012, reg=PLATE, label="crack", taper=True, col=None):
        rows = []; n = len(pts)
        for k, (p, nr) in enumerate(pts):
            p = V(p); nr = V(nr).normalized(); a = V(pts[max(k - 1, 0)][0]); b = V(pts[min(k + 1, n - 1)][0])
            side = (b - a).cross(nr); side = side.normalized() if side.length > 1e-9 else V((1, 0, 0))
            ww = w * (0.35 + 0.65 * math.sin(math.pi * (k + 0.5) / n)) if taper else w
            rows.append([p + nr * lift - side * ww / 2, p + nr * (lift + 0.004), p + nr * lift + side * ww / 2])
        r = s.plate(rows, th, reg=reg, under=reg, root_rim=reg, label=label, away=V(pts[0][0]) - V(pts[0][1]))
        if col: s.vcol[r["part"]] = col
        return r

    # ---- a plate from a grid of points (rows root -> tip, columns across), given thickness; root rim hidden (tucked under)
    def plate(s, P, th, reg=PLATE, under=HID, root_rim=HID, rim=None, label="plate", away=None, crease=(), soft=55.0, grain=None):
        R_ = len(P); C = len(P[0]); wid = max((V(r[0]) - V(r[-1])).length for r in P)
        part = s.new_part(label, grain or (P[-1][C // 2] - P[0][C // 2]), min(1.0, max(0.22, wid / 0.85)))
        rim = reg if rim is None else rim
        def nrm(j, i):
            du = P[j][min(i + 1, C - 1)] - P[j][max(i - 1, 0)]; dv = P[min(j + 1, R_ - 1)][i] - P[max(j - 1, 0)][i]
            n = du.cross(dv); return n.normalized() if n.length > 1e-9 else V((0, 0, 0))
        Nn = [[nrm(j, i) for i in range(C)] for j in range(R_)]
        mid = P[R_ // 2][C // 2]; flip = away is not None and Nn[R_ // 2][C // 2].dot(mid - V(away)) < 0
        if flip: Nn = [[-n for n in row] for row in Nn]
        O = [[s.bm.verts.new(P[j][i]) for i in range(C)] for j in range(R_)]
        thj = th if isinstance(th, (list, tuple)) else [th] * R_
        I = [[s.bm.verts.new(V(P[j][i]) - Nn[j][i] * thj[j]) for i in range(C)] for j in range(R_)]
        for j in range(R_ - 1):
            for i in range(C - 1):
                s.face([O[j][i], O[j][i + 1], O[j + 1][i + 1], O[j + 1][i]], reg, part)
                s.face([I[j][i], I[j][i + 1], I[j + 1][i + 1], I[j + 1][i]], under, part)
        per = [(0, i) for i in range(C)] + [(j, C - 1) for j in range(1, R_)] + [(R_ - 1, i) for i in range(C - 2, -1, -1)] + [(j, 0) for j in range(R_ - 2, 0, -1)]
        for k in range(len(per)):
            (j, i), (j2, i2) = per[k], per[(k + 1) % len(per)]
            s.face([O[j][i], O[j2][i2], I[j2][i2], I[j][i]], root_rim if (j == 0 and j2 == 0) else rim, part)
        for j in range(R_):
            for i in range(C):
                if i + 1 < C: s.thr(O[j][i], O[j][i + 1], soft) if 0 < j < R_ - 1 else None
                if j + 1 < R_ and 0 < i < C - 1: s.thr(O[j][i], O[j + 1][i], 14.0 if i in crease else soft)
                if i + 1 < C and 0 < j < R_ - 1: s.thr(I[j][i], I[j][i + 1], 100.0)
                if j + 1 < R_ and 0 < i < C - 1: s.thr(I[j][i], I[j + 1][i], 100.0)
        s.seams.append((O[0][0], I[0][0]))
        return dict(part=part, O=O, I=I, N=Nn)

    # ---- a tapering tube along a curve (horns, claws, spikes). segs > 0 = ribbed: each segment starts with a raised collar
    def sweep(s, pts, r0, r1, N=10, reg=HORN, segs=0, rim=1.14, squash=1.0, power=0.6, label="sweep", cap0=HID, M=48, flat=0.0, edge=100.0, up=None):
        ctrl = [V(p) for p in pts]; cr = [ctrl[0] * 2 - ctrl[1]] + ctrl + [ctrl[-1] * 2 - ctrl[-2]]; dense = []
        for i in range(1, len(cr) - 2):
            a, b, c_, d = cr[i - 1], cr[i], cr[i + 1], cr[i + 2]
            for q in range(16):
                t = q / 16; dense.append(0.5 * ((2 * b) + (-a + c_) * t + (2 * a - 5 * b + 4 * c_ - d) * t * t + (-a + 3 * b - 3 * c_ + d) * t ** 3))
        dense.append(ctrl[-1]); ln = [0.0]
        for i in range(1, len(dense)): ln.append(ln[-1] + (dense[i] - dense[i - 1]).length)
        tot = ln[-1]
        def at(f):
            d_ = min(max(f, 0.0), 1.0) * tot
            for i in range(1, len(ln)):
                if ln[i] >= d_:
                    k = (d_ - ln[i - 1]) / max(ln[i] - ln[i - 1], 1e-9); return dense[i - 1].lerp(dense[i], k)
            return dense[-1]
        path = [at(i / M) for i in range(M + 1)]
        T = [(path[min(i + 1, M)] - path[max(i - 1, 0)]).normalized() for i in range(M + 1)]
        up0 = V(up) if up else (V((0, 0, 1)) if abs(T[0].z) < 0.9 else V((1, 0, 0))); sd = T[0].cross(up0).normalized(); u = sd.cross(T[0]).normalized(); fr = [(sd, u)]
        for i in range(1, M + 1):
            sd = T[i].cross(u).normalized(); u = sd.cross(T[i]).normalized(); fr.append((sd, u))
        rad = lambda f: r1 + (r0 - r1) * (1 - f) ** power
        spec = []
        if segs:
            for k in range(segs):
                f0, f1 = k / segs, (k + 1) / segs
                spec += [(f0, rim), (f0 + 0.3 / segs, rim * 0.985), (f1, 0.93)]
        else:
            spec = [(i / 8, 1.0) for i in range(8)]
        spec.append((1.0, 1.0))
        part = s.new_part(label, ctrl[-1] - ctrl[0], min(1.0, max(0.25, r0 / 0.3))); rings = []
        for f, k in spec:
            i = min(int(round(f * M)), M); sd, u = fr[i]; r = rad(f) * k
            rings.append([s.bm.verts.new(path[i] + (sd * math.cos(2 * math.pi * q / N) * squash + u * math.sin(2 * math.pi * q / N) * (1 - flat)) * r) for q in range(N)])
        for k in range(len(rings) - 1):
            a, b = rings[k], rings[k + 1]
            for q in range(N): s.face([a[q], a[(q + 1) % N], b[(q + 1) % N], b[q]], reg, part); s.thr(a[q], b[q], edge)
        s.ladder(list(reversed(rings[0])), cap0, part); s.ladder(rings[-1], reg, part)
        s.seams.extend((rings[k][0], rings[k + 1][0]) for k in range(len(rings) - 1))
        return dict(part=part, rings=rings, path=path)

    def loft(s, rings, reg=PLATE, cap0=HID, cap1=None, sharp=(), label="loft", grain=None, wear=1.0, soft=40.0, col=None):
        N = len(rings[0]); assert N % 2 == 0
        cen = lambda r: sum((V(q) for q in r), V((0, 0, 0))) / len(r)
        part = s.new_part(label, grain or (cen(rings[-1]) - cen(rings[0])), wear); L = [[s.bm.verts.new(q) for q in r] for r in rings]
        if col: s.vcol[part] = col
        for k in range(len(L) - 1):
            a, b = L[k], L[k + 1]
            for i in range(N): s.face([a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]], reg, part); s.thr(a[i], b[i], 10.0 if i in sharp else 100.0)
        for k in range(1, len(L) - 1):
            for i in range(N): s.thr(L[k][i], L[k][(i + 1) % N], soft)
        s.ladder(list(reversed(L[0])), cap0, part); s.ladder(L[-1], reg if cap1 is None else cap1, part)
        sc = sharp[0] if sharp else N // 2
        s.seams.extend((L[k][sc], L[k + 1][sc]) for k in range(len(L) - 1))
        return dict(part=part, L=L)

    # ---- a domed stud (a real boss: use few; ordinary rivets are painted)
    def stud(s, pos, nrm, r=0.06, h=0.05, reg=TRIM, N=8, label="stud"):
        n = V(nrm).normalized(); a = n.cross(V((0, 0, 1)) if abs(n.z) < 0.9 else V((1, 0, 0))).normalized(); b = n.cross(a); part = s.new_part(label, n); rings = []
        for hh, rr in ((-0.03, 1.0), (h * 0.45, 0.94), (h * 0.85, 0.62), (h, 0.28)):
            rings.append([s.bm.verts.new(V(pos) + n * hh + (a * math.cos(2 * math.pi * q / N) + b * math.sin(2 * math.pi * q / N)) * r * rr) for q in range(N)])
        for k in range(len(rings) - 1):
            A, B = rings[k], rings[k + 1]
            for q in range(N): s.face([A[q], A[(q + 1) % N], B[(q + 1) % N], B[q]], reg, part); s.thr(A[q], B[q], 100.0)
            if k: [s.thr(A[q], A[(q + 1) % N], 100.0) for q in range(N)]
        s.ladder(list(reversed(rings[0])), HID, part); s.ladder(rings[-1], reg, part)
        [s.thr(rings[-1][q], rings[-1][(q + 1) % N], 100.0) for q in range(N)]
        s.seams.extend((rings[k][0], rings[k + 1][0]) for k in range(len(rings) - 1))
        return part

    def roughen(s, amount, scale, from_vert, seed):
        s.bm.verts.ensure_lookup_table(); vs = s.bm.verts[from_vert:]
        p = np.array([v.co[:] for v in vs], np.float64) * scale
        for ax in range(3):
            off = (vnoise(p + 31.7 * ax, seed * 7 + ax) - 0.5) * 2 * amount
            for v, o in zip(vs, off): v.co[ax] += float(o)

    def nverts(s): return len(s.bm.verts)

    def mark(s): return (len(s.bm.verts), len(s.pieces), len(s.rivets))
    def scale(s, mark, pivot, k):
        s.bm.verts.ensure_lookup_table(); pv = V(pivot)
        for v in s.bm.verts[mark[0]:]: v.co = pv + (v.co - pv) * k
        for pc in s.pieces[mark[1]:]:
            if pc["hinge"] is not None: pc["hinge"] = pv + (V(pc["hinge"]) - pv) * k
        s.rivets[mark[2]:] = [(pv + (c - pv) * k, r * k) for c, r in s.rivets[mark[2]:]]

    def finish(s):
        bm = s.bm; bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for e in bm.edges:
            ang = e.calc_face_angle(0.0) if len(e.link_faces) == 2 else 0.0
            sharp = ang > math.radians(e[s.THR]); e.smooth = not sharp; e.seam = sharp and ang > math.radians(40)
        for a, b in s.seams:
            e = bm.edges.get((a, b))
            if e: e.seam = True
        me = bpy.data.meshes.new(s.name); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(s.name, me); bpy.context.scene.collection.objects.link(ob); s.ob = ob
        if s.vcol:
            ca = me.color_attributes.new("Col", 'BYTE_COLOR', 'CORNER'); fp = [v.value for v in me.attributes["part"].data]
            for pl in me.polygons:
                c = s.vcol.get(fp[pl.index], (1, 1, 1))
                for li in range(pl.loop_start, pl.loop_start + pl.loop_total): ca.data[li].color = (*c, 1.0)
        return ob

# ---------------------------------------------------------------- plate grids
def leaf(root, fwd, out, L, W, R=6, C=5, wprof=None, curl=0.0, bow=0.12, keel=0.0, power=1.4, yaw=0.0, edge_curl=0.0, arch=0.0, sway=0.0):
    """a tongue of plate: starts at root running along fwd with its face toward out; curl (degrees) turns it toward out along its
    length (a flared hem), bow bends its sides back, keel raises its centre line. Rows root -> tip."""
    fwd = V(fwd).normalized(); out = V(out).normalized(); side = fwd.cross(out).normalized(); out = side.cross(fwd).normalized()
    wprof = wprof or (lambda f: 1.0); rows = []; pos = V(root)
    for j in range(R + 1):
        f = j / R; ang = math.radians(curl) * f ** power; t = fwd * math.cos(ang) + out * math.sin(ang); n = out * math.cos(ang) - fwd * math.sin(ang)
        if j:
            fm = (j - 0.5) / R; am = math.radians(curl) * fm ** power; pos = pos + (fwd * math.cos(am) + out * math.sin(am)) * (L / R)
        w = W * wprof(f); row = []
        for i in range(C):
            u = -1 + 2 * i / (C - 1)
            row.append(pos + side * (u * w / 2 + sway * L * f * f) + n * (keel * (1 - abs(u)) * W - bow * w * u * u + arch * math.sin(math.pi * f)) + t * (-edge_curl * w * u * u))
        rows.append(row)
    return rows

def crack(G, band, path, w=0.05, sub=3):
    """a jagged crack of light on a band: path = [(angle, z)], followed across the surface"""
    pts = []
    for k in range(len(path) - 1):
        (a0, z0), (a1, z1) = path[k], path[k + 1]
        for q in range(sub): pts.append(surf(band, a0 + (a1 - a0) * q / sub, z0 + (z1 - z0) * q / sub))
    pts.append(surf(band, *path[-1]))
    G.ribbon(pts, w=w); return [p for p, n in pts]

def thin(th, W, wprof, R):
    """a plate's thickness per row: never more than 0.42 of its width there (a thick point turns inside out)"""
    return [min(th, 0.42 * W * wprof(j / R)) for j in range(R + 1)]

def kite(f):        # a diamond: pointed both ends, widest 42 % along
    return max(0.14, f / 0.42) if f < 0.42 else max(0.12, 1 - ((f - 0.42) / 0.58) ** 1.3)
def kite2(f):       # pointed both ends, widest in the middle
    return max(0.10, 1 - abs(2 * f - 1) ** 1.4)
def shield(f):      # broad at the root, widest a third down, closing to a blunt point
    return (0.86 + 0.14 * f / 0.3) if f < 0.3 else max(0.09, 1 - ((f - 0.3) / 0.7) ** 1.7)
def tongue(f):      # nearly straight, rounded point
    return 1.0 if f < 0.6 else max(0.12, 1 - ((f - 0.6) / 0.4) ** 2.2)
def quill(f):       # a long blade: narrow root, widest at 30 %, needle tip
    return (0.55 + 0.45 * f / 0.3) if f < 0.3 else max(0.06, 1 - ((f - 0.3) / 0.7) ** 1.25)

# ---------------------------------------------------------------- UV
def unwrap(ob, margin=0.004, hid_scale=0.08):
    me = ob.data
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=margin); bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    isl, n = uv_islands(me); reg = me.attributes["region"].data; uvl = me.uv_layers.active.data
    by = {}
    for p in me.polygons: by.setdefault(isl[p.index], []).append(p)
    hid = 0
    for i, ps in by.items():
        if any(reg[p.index].value != HID for p in ps): continue
        loops = [li for p in ps for li in range(p.loop_start, p.loop_start + p.loop_total)]
        c = sum((uvl[l].uv for l in loops), V((0, 0))) / len(loops)
        for l in loops: uvl[l].uv = c + (uvl[l].uv - c) * hid_scale
        hid += 1
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin=margin)
    bpy.ops.object.mode_set(mode='OBJECT')
    return n, hid

def density(ob, size):
    me = ob.data; uvl = me.uv_layers.active.data; reg = me.attributes["region"].data; out = []
    for p in me.polygons:
        if reg[p.index].value == HID: continue
        pts = [uvl[l].uv for l in range(p.loop_start, p.loop_start + p.loop_total)]
        a2 = abs(sum(pts[i].x * pts[i - 1].y - pts[i - 1].x * pts[i].y for i in range(len(pts)))) / 2
        out.append(size * math.sqrt(a2 / max(p.area, 1e-9)))
    return np.array(out)

# ---------------------------------------------------------------- AO against everything that will be worn (mirrored halves too)
def world_bvh(suits):
    verts, polys = [], []
    for s in suits:
        me = s.ob.data; pc = [v.value for v in me.attributes["piece"].data]; base = len(verts)
        verts += [v.co.copy() for v in me.vertices]; polys += [tuple(base + i for i in p.vertices) for p in me.polygons]
        mir = [p for p in me.polygons if s.pieces[pc[p.index]]["mirror"]]
        if mir:
            base = len(verts); verts += [V((-v.co.x, v.co.y, v.co.z)) for v in me.vertices]
            polys += [tuple(base + i for i in reversed(p.vertices)) for p in mir]
    return BVHTree.FromPolygons(verts, polys)

def loop_ao(me, bvh, dist, rays=20, seed=5):
    rng = np.random.default_rng(seed); out = np.ones(len(me.loops), np.float32); verts = [v.co.copy() for v in me.vertices]
    for p in me.polygons:
        n = p.normal.copy(); t = n.cross(V((0.3, 0.9, 0.1))).normalized(); b = n.cross(t)
        for li in range(p.loop_start, p.loop_start + p.loop_total):
            o = verts[me.loops[li].vertex_index] * 0.92 + p.center * 0.08 + n * 0.012
            u1, u2 = rng.random(rays), rng.random(rays); occ = 0.0
            for a, c in zip(u1, u2):
                r = math.sqrt(a); ph = 2 * math.pi * c
                d = (t * (r * math.cos(ph)) + b * (r * math.sin(ph)) + n * math.sqrt(1 - a)).normalized()
                hit = bvh.ray_cast(o, d, dist)
                if hit[0] is not None and hit[1].dot(d) < 0: occ += 1.0 - hit[3] / dist
            out[li] = 1.0 - occ / rays
    return out

def texel_ao(P, N, ys, xs, S, bvh, dist, rays=14, step=6, seed=5):
    """ray-cast AO at one texel per step x step cell, spread back over the map (bleed, then bilinear)"""
    Sl = S // step + 1; cell = (ys // step) * Sl + xs // step
    uq, idx = np.unique(cell, return_index=True); rng = np.random.default_rng(seed)
    p = P[idx]; n = N[idx]; t = np.cross(n, np.array((0.31, 0.89, 0.13))); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); b = np.cross(n, t)
    occ = np.zeros(len(idx)); o = p + n * 0.012
    for r in range(rays):
        a = rng.random(len(idx)); ph = rng.random(len(idx)) * 2 * np.pi; rr = np.sqrt(a)
        d = t * (rr * np.cos(ph))[:, None] + b * (rr * np.sin(ph))[:, None] + n * np.sqrt(1 - a)[:, None]
        ol = o.tolist(); dl = d.tolist()
        for i in range(len(ol)):
            hit = bvh.ray_cast(ol[i], dl[i], dist)
            if hit[0] is not None: occ[i] += 1.0 - hit[3] / dist
    A = np.zeros(Sl * Sl); M = np.zeros(Sl * Sl, bool); A[uq] = 1.0 - occ / rays; M[uq] = True; A = A.reshape(Sl, Sl); M = M.reshape(Sl, Sl)
    for _ in range(6):
        acc = np.zeros_like(A); cnt = np.zeros_like(A)
        for ax, sg in ((0, 1), (0, -1), (1, 1), (1, -1)):
            m2 = np.roll(M, sg, ax); acc += np.roll(A, sg, ax) * m2; cnt += m2
        g = (~M) & (cnt > 0); A[g] = acc[g] / cnt[g]; M |= g
    fy = ys / step - 0.0; fx = xs / step - 0.0; y0 = np.clip(np.floor(fy).astype(int), 0, Sl - 2); x0 = np.clip(np.floor(fx).astype(int), 0, Sl - 2); wy = np.clip(fy - y0, 0, 1); wx = np.clip(fx - x0, 0, 1)
    v = [A[y0, x0], A[y0, x0 + 1], A[y0 + 1, x0], A[y0 + 1, x0 + 1]]; w = [(1 - wy) * (1 - wx), (1 - wy) * wx, wy * (1 - wx), wy * wx]
    mk = [M[y0, x0], M[y0, x0 + 1], M[y0 + 1, x0], M[y0 + 1, x0 + 1]]
    num = sum(vi * wi * mi for vi, wi, mi in zip(v, w, mk)); den = sum(wi * mi for wi, mi in zip(w, mk))
    return np.where(den > 1e-6, num / np.maximum(den, 1e-6), 1.0)

def stroke_lin(buf, p0, p1, W):
    lo = np.floor(np.minimum(p0, p1) - W).astype(int).clip(0, buf.shape[0] - 1); hi = np.ceil(np.maximum(p0, p1) + W).astype(int).clip(0, buf.shape[0] - 1)
    X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); dd = p1 - p0; L2 = max(dd @ dd, 1e-9)
    k = (((X - p0[0]) * dd[0] + (Y - p0[1]) * dd[1]) / L2).clip(0, 1); ds = np.hypot(X - (p0[0] + k * dd[0]), Y - (p0[1] + k * dd[1]))
    sub = buf[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]; np.maximum(sub, np.clip(1 - ds / W, 0, 1), out=sub)

# ---------------------------------------------------------------- the painter
def paint(s, size, png, bvh, glow_pts=(), ao_dist=0.50, ao_s=0.92, edge_w=0.026, wear_w=0.13, edge_s=0.9, seed=3, ss=2, bleed=12, lift=0.0, median=0.115, level=False, unit=1.0, glow_bvh=None, glow_r=0.11, glow_s=0.45, mottle=1.0, chroma=1.0):
    # mottle scales the broad forge blotches on metal (1 = the house look; Ironbound 0.45: lantern light turned them to camouflage)
    ob = s.ob; me = ob.data; S = size * ss
    ras = raster(me, S, np.ones(len(me.loops), np.float32))
    fidx = ras["fidx"]; cov = fidx >= 0; ys, xs = np.nonzero(cov); f = fidx[ys, xs]
    P = ras["pos"][ys, xs].astype(np.float64)
    N = ras["nrm"][ys, xs].astype(np.float64); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    ao = texel_ao(P, N, ys, xs, S, bvh, ao_dist, step=3 * ss)
    freg = np.array([v.value for v in me.attributes["region"].data]); fpart = np.array([v.value for v in me.attributes["part"].data])
    reg = freg[f]; pid = fpart[f]; kind = KIND[reg]; D = np.array([g[:] for g in s.grain], np.float64)[pid]
    npart = len(s.parts); zlo = np.full(npart, 1e9); zhi = np.full(npart, -1e9)
    for p in me.polygons:
        zs = [me.vertices[i].co.z for i in p.vertices]; k = fpart[p.index]; zlo[k] = min(zlo[k], min(zs)); zhi[k] = max(zhi[k], max(zs))
    hgt = np.clip((P[:, 2] - zlo[pid]) / np.maximum(zhi[pid] - zlo[pid], 1e-6), 0, 1)
    prand = np.random.default_rng(seed).random(npart)[pid]
    Pw = P; P = P / unit                                                     # unit = how many times bigger than a character the thing is: every painted feature grows with it
    big = fbm(P * 1.3, 3, seed + 1); med = fbm(P * 4.2, 3, seed + 2); fine = vnoise(P * 15.0, seed + 3)
    metal, bone, fabric, leather, rock = kind == METAL, kind == BONE, kind == FABRIC, kind == LEATHER, kind == ROCK

    # tone: top light, a part is a touch lighter toward its top, broad forge blotches, a different cast per plate
    t = 0.50 + 0.30 * N[:, 2] + 0.10 * (hgt - 0.5) + 0.30 * np.where(metal, mottle, 1.0) * (big - 0.5) + lift
    t = np.where(metal, t + 0.34 * mottle * (med - 0.5) + 0.12 * (fine - 0.5) + 0.14 * (prand - 0.5), t)
    g1 = stretched(P, D, 7.0, 0.07, seed + 4, warp=0.1)
    t = np.where(bone, t + 0.55 * (g1 - 0.5) + 0.10 * (prand - 0.5), t)
    t = np.where(fabric, t + 0.70 * (stretched(P, D, 3.0, 0.045, seed + 9, warp=0.25) - 0.5) + 0.30 * (stretched(P, D, 9.0, 0.12, seed + 10, warp=0.3) - 0.5) + 0.22 * (prand - 0.5) - 0.18 * (1 - hgt) ** 2, t)
    t = np.where(leather, t + 0.30 * (med - 0.5), t)
    t = np.where(rock, t + 0.30 * (med - 0.5) + 0.12 * (fine - 0.5) + 0.42 * (prand - 0.5), t)                # every block its own cast
    bind = kind == BIND
    if bind.any():
        ax = D; rad = P - ax * (P * ax).sum(1)[:, None]; ang = np.arctan2(rad[:, 1], rad[:, 0]) / (2 * np.pi); along = (P * ax).sum(1)
        w1 = (along * 3.4 + ang) % 1.0; w2 = (along * 3.4 - ang + 0.37) % 1.0
        gap = np.minimum(np.minimum(w1, 1 - w1), np.minimum(w2, 1 - w2))
        t = np.where(bind, t + 0.20 * (stretched(P, D, 14.0, 0.5, seed + 51, warp=0.3) - 0.5) - 0.75 * (1 - smooth(0.0, 0.07, gap)) + 0.10 * smooth(0.07, 0.25, gap), t)
    sh, md, li = TONES[reg, 0], TONES[reg, 1], TONES[reg, 2]
    col = sh + (md - sh) * smooth(0.08, 0.52, t)[:, None]; col = col + (li - col) * smooth(0.58, 1.05, t)[:, None]
    col = np.where(metal[:, None], col + (1 - col) * (0.16 * smooth(0.64, 0.98, t))[:, None], col)            # sheen band
    # hammer pits + a few scratches on metal
    pit = smooth(0.80, 0.90, vnoise(P * 11.0, seed + 21)); col = np.where(metal[:, None], col * (1 - 0.22 * pit)[:, None], col)
    if rock.any():                                                           # stone: pores, hairline cracks, soot rising from the fire below
        ridge = np.abs(fbm(P * 2.3, 3, seed + 61) - 0.5); crk = (1 - smooth(0.0, 0.011, ridge)) * smooth(0.42, 0.60, vnoise(P * 0.9, seed + 62))
        soot = 0.30 * (1 - hgt) ** 2 * smooth(0.3, 0.7, fbm(P * 1.6, 2, seed + 63))
        col = np.where(rock[:, None], col * ((1 - 0.16 * pit) * (1 - 0.62 * crk) * (1 - soot))[:, None], col)
    sc_ = stretched(P, np.tile(np.array((0.45, 0.2, 0.87)), (len(P), 1)), 9.0, 0.03, seed + 31, warp=0.4)
    scr = (1 - smooth(0.0, 0.012, np.abs(sc_ - 0.5))) * smooth(0.60, 0.72, vnoise(P * 1.7, seed + 32))
    col = np.where(metal[:, None], col + (PALE - col) * (0.42 * scr)[:, None], col)
    # horn: dark growth lines
    gl = 1 - (1 - smooth(0.0, 0.07, np.abs(stretched(P, D, 9.0, 0.05, seed + 5, warp=0.15) - 0.5))) * 0.30
    col = np.where(bone[:, None], col * gl[:, None], col)

    burn = smooth(0.30, 0.0, hgt) * smooth(0.35, 0.75, fbm(P * 3.0, 2, seed + 41)) * fabric
    col = col + (EMBER * 0.75 - col) * (0.55 * burn)[:, None]

    # AO, tinted cool
    shade = 1 - ao_s * (1 - ao); col = col * (shade[:, None] ** np.array((1.12, 1.04, 0.86)))

    # edges: pale chipped convex rims with wear spreading in from them, dark concave lines
    uvl = me.uv_layers.active.data; ep = {}
    for p in me.polygons:
        for l in range(p.loop_start, p.loop_start + p.loop_total): ep.setdefault(me.loops[l].edge_index, []).append((p.normal.copy(), p.center.copy(), p.index))
    sa = me.attributes.get("sharp_edge"); sharp = {i for i, v in enumerate(sa.data) if v.value} if sa else set()
    convex, concave = {}, set()
    for i in sharp:
        if len(ep.get(i, [])) != 2: continue
        (n0, c0, f0), (n1, c1, f1) = ep[i]
        if n0.angle(n1) <= math.radians(22): continue
        if freg[f0] == HID or freg[f1] == HID: continue                      # a tucked rim does not shine
        if (c1 - c0).dot(n0) < 0: convex[i] = min(max(math.degrees(n0.angle(n1)) / 80.0, 0.18), 1.0)
        else: concave.add(i)
    hl = np.zeros((S, S), np.float32); wide = np.zeros((S, S), np.float32); dk = np.zeros((S, S), np.float32)
    for p in me.polygons:
        if freg[p.index] == HID: continue
        n = p.loop_total
        for k in range(n):
            l0 = p.loop_start + k; l1 = p.loop_start + (k + 1) % n; ei = me.loops[l0].edge_index
            if ei not in convex and ei not in concave: continue
            a, b = np.array(uvl[l0].uv[:]) * S - 0.5, np.array(uvl[l1].uv[:]) * S - 0.5
            va, vb = me.vertices[me.loops[l0].vertex_index].co, me.vertices[me.loops[l1].vertex_index].co
            pxs = np.hypot(*(b - a)) / max((va - vb).length, 1e-6)
            W = float(np.clip(edge_w * pxs, 1.2 * ss, 5.0 * ss))
            if ei in convex: k_ = convex[ei] * s.wear[fpart[p.index]]; stroke(hl, a, b, max(W * min(1.0, 0.4 + k_), 1.0 * ss)); stroke_lin(wide, a, b, wear_w * pxs * k_)
            else: stroke(dk, a, b, 0.9 * W)
    chip = 0.30 + 0.70 * smooth(0.22, 0.70, vnoise(P * 13.0, seed + 8))
    lit = 0.55 + 0.45 * np.clip(N[:, 2] * 0.5 + 0.5, 0, 1)
    teeth = 0.40 + 0.34 * vnoise(P * 15.0, seed + 12) + 0.75 * (fbm(P * 3.2, 2, seed + 13) - 0.5) + 0.12 * vnoise(P * 40.0, seed + 14)
    wear = smooth(-0.03, 0.03, wide[ys, xs] - teeth) * 0.92
    k_edge = np.where(metal, 1.0, np.where(rock, 0.80, np.where(bone, 0.55, np.where(fabric, 0.30, np.where(bind, 0.0, 0.2)))))
    h_ = np.clip(np.maximum(hl[ys, xs] * chip, wear * (metal | rock)) * lit * edge_s * k_edge, 0, 1)
    col = col + (np.where(rock[:, None], STONE_PALE, PALE) - col) * h_[:, None]
    col = col * (1 - 0.55 * dk[ys, xs])[:, None]

    # painted rivets: a domed head lit from above, a dark ring round it, a drop shadow under it
    for c, r in s.rivets:
        c = np.array(c[:]); d2 = ((Pw - c) ** 2).sum(1); near = d2 < (2.0 * r) ** 2
        if not near.any(): continue
        d = np.sqrt(d2[near]); up = (Pw[near, 2] - c[2]) / r
        head = 1 - smooth(0.80 * r, 1.0 * r, d); ring = smooth(0.9 * r, 1.1 * r, d) * (1 - smooth(1.25 * r, 1.6 * r, d))
        q = Pw[near] - c; drop = 1 - smooth(1.0 * r, 1.9 * r, np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2 + (q[:, 2] + 0.55 * r) ** 2))
        cc = col[near]; dome = TONES[TRIM, 1] + (PALE - TONES[TRIM, 1]) * smooth(-0.5, 0.85, up)[:, None]
        cc = cc * (1 - 0.35 * drop * (1 - head))[:, None]; cc = cc * (1 - 0.55 * ring)[:, None]; cc = cc + (dome - cc) * head[:, None]
        col[near] = cc

    # the cracks throw ember light on the steel beside them
    if len(glow_pts):
        best = np.full(len(P), 1e9)
        for g in glow_pts: best = np.minimum(best, np.sqrt(((Pw - np.array(g[:])) ** 2).sum(1)))
        gl_ = np.exp(-(best / glow_r) ** 2) * glow_s
        col = col + (EMBER - col) * (gl_ * (reg != HID))[:, None]

    if glow_bvh is not None:                                                 # a big thing with a fire in it: nearest glowing face, per texel
        far = glow_r * 3.0; best = np.array([(glow_bvh.find_nearest(q, far)[3] or far) for q in Pw.tolist()])
        gl_ = np.exp(-(best / glow_r) ** 2) * glow_s
        col = col + (np.array((1.0, 0.42, 0.08)) - col) * (gl_ * (reg != HID))[:, None]
    col = np.where((kind == NONE)[:, None], TONES[HID, 1], col)
    # the median lift reads and moves only the SURFACE: the under-layer / hood void (UNDER) keeps its own dark value. Lifting
    # it with the rest turned the Rogue's hood void from 0.03 to ~0.08 next to 0.17 cloth, and the face read as a grey bell
    surf = (reg != HID) & (reg != UNDER)
    lum0 = float(np.median(col[surf] @ np.array((0.2126, 0.7152, 0.0722))))
    if lum0 < median or level: col = np.where(surf[:, None], np.clip(col, 0, 1) ** (math.log(median) / math.log(max(lum0, 1e-4))), col)
    # chroma < 1 pulls every texel toward its own grey. A night place with a saturating grade and coloured lights (DF3: grade
    # saturation +0.12, warm lanterns, violet ambient) multiplies albedo chroma ~3x: a wine-black cape r/g 2.1 read crimson
    if chroma != 1.0: L_ = (col @ np.array((0.2126, 0.7152, 0.0722)))[:, None]; col = L_ + (col - L_) * chroma
    buf = np.zeros((S, S, 3), np.float64); buf[ys, xs] = col
    cnt = cov.reshape(size, ss, size, ss).sum((1, 3)); cs = buf.reshape(size, ss, size, ss, 3).sum((1, 3))
    c = np.clip(cs / np.maximum(cnt, 1)[..., None], 0, 1); m_ = cnt > 0
    vis = col[reg != HID]; lum = vis @ np.array((0.2126, 0.7152, 0.0722))
    stats = dict(nan=bool(np.isnan(col).any()), lum_median=float(np.median(lum)), lum_p10=float(np.percentile(lum, 10)), lum_p90=float(np.percentile(lum, 90)),
                 coverage=float(m_.mean()), clash=int(ras["clash"]), islands=int(ras["islands"]))
    c0 = c.copy(); mm = m_.copy()
    for _ in range(bleed):
        acc = np.zeros_like(c0); n_ = np.zeros((size, size))
        for ax, sgn in ((0, 1), (0, -1), (1, 1), (1, -1)):
            sm = np.roll(mm, sgn, ax); sc2 = np.roll(c0, sgn, ax)
            acc += sc2 * sm[..., None]; n_ += sm
        grow = (~mm) & (n_ > 0); c0[grow] = acc[grow] / n_[grow, None]; mm |= grow
    c0[~mm] = c0[mm].mean(0)
    img = bpy.data.images.new(os.path.basename(png)[:-4], size, size, alpha=False)
    rgba = np.ones((size, size, 4), np.float32); rgba[..., :3] = c0
    img.pixels.foreach_set(rgba.ravel()); img.filepath_raw = png; img.file_format = 'PNG'; img.save()
    s.img = img
    return stats

# ---------------------------------------------------------------- checks
def topology(ob):
    b = bmesh.new(); b.from_mesh(ob.data)
    r = dict(quads=sum(len(f.verts) == 4 for f in b.faces), tris=sum(len(f.verts) == 3 for f in b.faces), ngons=sum(len(f.verts) > 4 for f in b.faces),
             boundary=sum(e.is_boundary for e in b.edges), non_manifold=sum((not e.is_manifold) and (not e.is_boundary) for e in b.edges), verts=len(b.verts))
    b.free(); return r

# ---------------------------------------------------------------- split into the MeshParts the game wears
def material_for(img, name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; tex.interpolation = 'Linear'
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.8
    return mat

def glow_material():
    m = bpy.data.materials.new("HE_Glow"); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (1.0, 0.045, 0.012, 1); b.inputs['Emission Color'].default_value = (1.0, 0.045, 0.012, 1); b.inputs['Emission Strength'].default_value = 3.0
    return m

def split(s, mat, tex_name):
    """one object per piece (and its mirror); returns [(object, record)]"""
    me = s.ob.data; out = []
    for pid, pc in enumerate(s.pieces):
        for side in ((1, -1) if pc["mirror"] else (1,)):
            b = bmesh.new(); b.from_mesh(me); L = b.faces.layers.int["piece"]
            bmesh.ops.delete(b, geom=[f for f in b.faces if f[L] != pid], context='FACES')
            if not b.faces: b.free(); continue
            name, rides = pc["name"], pc["rides"]
            if side < 0:
                for v in b.verts: v.co.x = -v.co.x
                bmesh.ops.reverse_faces(b, faces=b.faces[:]); name = name.replace("_L_", "_R_") if "_L_" in name else name[:-2] + "_R"; rides = rides.replace("Left", "Right")
            m2 = bpy.data.meshes.new(name); b.to_mesh(m2); b.free()
            o = bpy.data.objects.new(name, m2); bpy.context.scene.collection.objects.link(o); m2.materials.append(mat)
            vs = [v.co for v in m2.vertices]; mn = V((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))); mx = V((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
            r4 = lambda v: [round(x, 4) for x in v]
            rec = dict(pc["extra"], name=name, rides=rides, kind=pc["kind"], center=r4((mn + mx) / 2), size=r4(mx - mn), triangles=sum(len(p.vertices) - 2 for p in m2.polygons), tex=tex_name)
            if pc["hinge"] is not None:
                h = V(pc["hinge"]); ax = V(pc["axis"])
                if side < 0: h.x = -h.x; ax = V((ax.x, -ax.y, -ax.z))
                tip = max(vs, key=lambda v: (v - h).length)
                rec.update(hinge=r4(h), hinge_axis=r4(ax.normalized()), tip=r4(tip), length=round((tip - h).length, 3))
            if pc["with_"]: rec["with"] = pc["with_"].replace("_L_", "_R_") if side < 0 else pc["with_"]
            out.append((o, rec))
    return out

# ---------------------------------------------------------------- look at it
def scene_lights(bg=(0.10, 0.012, 0.012)):
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'
    try: sc.eevee.taa_render_samples = 32
    except Exception: pass
    w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; nt = w.node_tree
    bgn = next(n for n in nt.nodes if n.type == 'BACKGROUND'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
    bgn.inputs[0].default_value = (*bg, 1)
    amb = nt.nodes.new('ShaderNodeBackground'); amb.inputs[0].default_value = (0.55, 0.55, 0.60, 1); amb.inputs[1].default_value = 1.0
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs['Fac']); nt.links.new(amb.outputs['Background'], mx.inputs[1]); nt.links.new(bgn.outputs['Background'], mx.inputs[2]); nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    def L(name, rot, energy, col):
        ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy; ld.color = col; ld.angle = math.radians(20)
        o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.rotation_euler = [math.radians(r) for r in rot]
    L("key", (52, 0, 35), 2.6, (1.0, 0.95, 0.9)); L("rim", (-60, 0, 200), 1.2, (0.6, 0.7, 1.0))

def shot(path, loc, tgt, ortho, res=(900, 1100)):
    sc = bpy.context.scene; cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho; cam.data.clip_end = 500
    cam.location = loc; cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    cd = cam.data; bpy.data.objects.remove(cam); bpy.data.cameras.remove(cd)
