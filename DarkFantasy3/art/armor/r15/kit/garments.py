# garments.py - cloth and leather shapes for the DF3 class sets on the locked R15 Man body (rigid: every piece rides ONE
# body part, so a robe is a set of panels that part when the legs swing, like a split robe).
#   shell(S, L, th)   a thick open shell from rings of points (bottom open, top closed to a point): hoods, cowls
#   hood(S, rings)    a hood round the (hidden) head: its front sector pushed deep into a dark face cavity
#   panel(S, ...)     a hanging cloth / leather panel on a limb or the hips, fitted off the body's real cross-section
#   ragged(...)       a width profile with a torn hem
# Frame: Blender x = -Roblox X (LEFT is +x), y = Roblox Z (FRONT = -y), z = up, 1 unit = 1 stud. Head centre z 5.76.
import math
from mathutils import Vector as V
from qkit import ring_pt, wrap, leaf, thin, slice_of, body_verts, CLOTH, UNDER, HID
from armour_set import reach

PI = math.pi


def shell(S, L, th, reg=CLOTH, inner_reg=UNDER, rim_reg=None, label="shell", soft=60.0):
    """L = rings of outer points, bottom -> top (the last ring small: the tip). Inner skin = each point pulled th toward its
    ring's centre; the bottom rim joins them (open bottom), the tip is capped. All quads, watertight."""
    rim_reg = reg if rim_reg is None else rim_reg
    N = len(L[0]); assert N % 2 == 0
    part = S.new_part(label, (sum((V(q) for q in L[-1]), V((0, 0, 0))) - sum((V(q) for q in L[0]), V((0, 0, 0)))) / N)
    def inner(r):
        c = sum((V(q) for q in r), V((0, 0, 0))) / len(r)
        out = []
        for q in r:
            d = V((c.x, c.y, q[2])) - V(q); out.append(V(q) + d.normalized() * min(th, d.length * 0.5))   # the tip never turns inside out
        return out
    O = [[S.bm.verts.new(q) for q in r] for r in L]
    I = [[S.bm.verts.new(q) for q in inner(r)] for r in L]
    for k in range(len(L) - 1):
        for i in range(N):
            j = (i + 1) % N
            S.face([O[k][i], O[k][j], O[k + 1][j], O[k + 1][i]], reg, part); S.thr(O[k][i], O[k + 1][i], 100.0)
            S.face([I[k][j], I[k][i], I[k + 1][i], I[k + 1][j]], inner_reg, part); S.thr(I[k][i], I[k + 1][i], 100.0)
    for k in range(1, len(L) - 1):
        for i in range(N): S.thr(O[k][i], O[k][(i + 1) % N], soft); S.thr(I[k][i], I[k][(i + 1) % N], 100.0)
    for i in range(N):                                                    # the open bottom: a rim from outer to inner
        j = (i + 1) % N; S.face([O[0][j], O[0][i], I[0][i], I[0][j]], rim_reg, part)
    S.ladder(O[-1], reg, part); S.ladder(list(reversed(I[-1])), inner_reg, part)
    b = N // 2
    S.seams.extend((O[k][b], O[k + 1][b]) for k in range(len(L) - 1)); S.seams.extend((I[k][b], I[k + 1][b]) for k in range(len(L) - 1))
    S.seams.append((O[0][b], I[0][b]))
    return dict(part=part, O=O, I=I)


def hood(S, rings, th=0.05, open_w=0.95, N=32, sq=2.1, reg=CLOTH, void=UNDER, void_at=0.45, void_min=0.0, label="hood"):
    """rings = [(z, rx, ry, cy, depth)] from the drape (bottom) to the tip. The front sector (|angle| < open_w) is pushed back by
    depth (the face opening); where the push is deeper than void_at of a ring's depth (on rings at least void_min deep: a
    shallow ring is a cloth mask, not void) the cloth is painted as the dark void"""
    L, deep = [], []
    for z, rx, ry, cy, d in rings:
        r, m = [], []
        for i in range(N):
            a = 2 * PI * (i + 0.5) / N; p = ring_pt((0.0, cy), rx, ry, a, sq, 1.0, z)
            f = math.sin(0.5 * PI * max(0.0, 1 - abs(wrap(a)) / open_w)) ** 0.8 if d > 0 else 0.0   # a rounded cavity, not a flat recess
            p.y += d * f; r.append(p); m.append(f > void_at and d >= void_min)
        L.append(r); deep.append(m)
    h = shell(S, L, th, reg=reg, inner_reg=UNDER, label=label)
    O = h["O"]; dv = {O[k][i] for k in range(len(L)) for i in range(N) if deep[k][i]}
    for f in S.bm.faces:
        if f[S.PART] == h["part"] and f[S.REG] == reg and all(v in dv for v in f.verts): f[S.REG] = void
    return h


def panel(S, part, a, z0, L, W, pad=0.06, flare=0.18, curl=6, bow=0.22, reg=CLOTH, under=None, th=0.04, wprof=None, label="panel", lean=0.0, R=8):
    """a hanging panel on body part `part`, at angle a round it (0 front, pi/2 the +x side, pi back), from z0 down L studs.
    flare = how far it swings out per stud of fall; bow wraps its sides round the limb; lean tips it sideways"""
    cx, cy, rx, ry = slice_of(part, z0 - 0.05)
    out = V((math.sin(a), -math.cos(a), 0.0)); side = V((math.cos(a), math.sin(a), 0.0))
    # stand off the body's real reach toward `out` over the panel's whole fall (not the slice's ellipse: the body is boxier)
    lo, hi = body_verts(part)[:, 2].min() + 0.03, body_verts(part)[:, 2].max() - 0.03
    r = max(reach(part, min(max(z, lo), hi), a, cx, cy) for z in (z0 - 0.05 - L * t / 4 for t in range(5)))
    root = V((cx, cy, z0)) + out * (r + pad)
    fwd = (V((0, 0, -1)) + out * flare + side * lean).normalized()
    wp = wprof or (lambda f: 1.0)
    return S.plate(leaf(root, fwd, out, L=L, W=W, R=R, C=7, wprof=wp, curl=curl, bow=bow, keel=0.02, power=1.4), thin(th, W, wp, R),
                   reg=reg, rim=reg, root_rim=reg, under=under if under is not None else reg, label=label, away=V((cx, cy, z0 - L * 0.5)), soft=70)


def ragged(seed, teeth=3, depth=0.22, start=0.80):
    """a width profile with a torn hem: full width to `start`, then `teeth` ragged tongues closing to a point"""
    def prof(f):
        if f < start: return 1.0
        g = (f - start) / (1 - start)
        return max(0.10, 1.0 - depth * abs(((g * teeth + seed) % 1.0) * 2 - 1) - 0.55 * g ** 2)
    return prof


def _ring_at(rings, z):
    """(rx, ry, cx, cy) of a band's rings [(z, rx, ry, cx, cy)] (top -> bottom) at height z, linearly between rings"""
    for (z0, *a), (z1, *b) in zip(rings, rings[1:]):
        if z1 <= z <= z0:
            t = (z0 - z) / max(z0 - z1, 1e-9); return [p + (q - p) * t for p, q in zip(a, b)]
    return list((rings[0] if z > rings[0][0] else rings[-1])[1:])


def strap(S, rings, p0, p1, w=0.14, off=0.012, back=False, sq=2.15, n=10, th=0.03, reg=CLOTH, label="strap"):
    """a flat strap lying ON a band (rings as for S.band): from p0 = (x, z) to p1 across its front (or back), w wide,
    off clear of the surface. Every point sits on the band's own superellipse, so the strap touches it all the way"""
    sgn = 1.0 if back else -1.0
    def on(x, z):
        rx, ry, cx, cy = _ring_at(rings, z); u = min(abs(x - cx) / rx, 0.999)
        return V((x, cy + sgn * (ry * (1 - u ** sq) ** (1 / sq) + off), z))
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]; ln = math.hypot(dx, dz); px, pz = -dz / ln * w / 2, dx / ln * w / 2
    P = []
    for k in range(n + 1):
        t = k / n; x, z = p0[0] + dx * t, p0[1] + dz * t
        P.append([on(x + px * s, z + pz * s) for s in (-1.0, -0.5, 0.0, 0.5, 1.0)])
    rx, ry, cx, cy = _ring_at(rings, (p0[1] + p1[1]) / 2)
    return S.plate(P, th, reg=reg, rim=reg, root_rim=reg, under=reg, label=label, away=V((cx, cy, (p0[1] + p1[1]) / 2)), soft=70)
