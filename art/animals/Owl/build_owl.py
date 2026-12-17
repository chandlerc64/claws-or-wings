"""Owl (tier 4 flyer, new 2026-12-16): the Crow's rig (same part names, parents, poses, fold spec) at 1.3x the Crow,
built at the remodel bar (models/remodel/REVIEW_RULES.md).

Run: blender.exe -b --factory-startup --python-exit-code 1 -P build_owl.py   then paint_owl.py
Parts: Body1 (root), Head, Tail1, LegL/LegR, wing chain WingL1-3 / WingR1-3 (spread at rest; flap = local Y, fold = local Z).
Pivots = the Crow's pivots x 1.3 exactly (checked against models/Crow/crow_rig.json), so bird animations transfer.
Shape: round barrel body, big round head with a flat facial disc, big forward eyes, small hooked beak, ear tufts,
broad rounded wings, short fan tail, feathered legs with dark talons.
Rook's rules: 1) wing chain segments start on the previous segment's radius, 0.08 studs inside it; 2) every open end
tapers through closely spaced rings to a tiny cap (no flat disc / grey ring); 3) tufts and wings have real thickness
and follow the head/body curve; 4) leg, wing and neck roots are sunk inside the body.
"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from creaturekit import Creature, Y, X, DOWN
from remodelkit import lathe2, smooth_profile
from mathutils import Vector

S = 1.5 * 1.3          # Sparrow units -> Owl studs (Crow was 1.5)

class SmoothCreature(Creature):
    """creaturekit marks every edge > 30 deg sharp (flat-shaded creases); an owl has none, so shade everything smooth
    (same subclass as models/remodel/Fox/build_fox.py)."""
    def _build_scene(self, order):
        super()._build_scene(order)
        for ob in self.obj.values():
            a = ob.data.attributes.get("sharp_edge")
            if a: ob.data.attributes.remove(a)
            for pl in ob.data.polygons: pl.use_smooth = True


K = SmoothCreature("Owl", HERE, tri_budget=4800, colours={
    "Fur": (0.62, 0.44, 0.26, 1), "Pale": (0.88, 0.80, 0.66, 1), "Dark": (0.10, 0.08, 0.07, 1),
    "Beak": (0.32, 0.29, 0.25, 1), "Eye": (0.95, 0.62, 0.12, 1)})
N_BODY, N_HEAD, N_WING, N_TAIL, N_LEG = 18, 18, 12, 8, 10


def V(x, y, z):
    return Vector((x * S, y * S, z * S))


def shell(p, keys, n, mat, steps=2, pre=(), post=()):
    """keys: (centre Vector in base units, axis, r, su, sv) -> Catmull-Rom smoothed lathe in studs; pre/post cap rings
    are added unsmoothed (no overshoot near the tiny cap); returns rings"""
    flat = [tuple(c) + tuple(a) + (r, su, sv) for c, a, r, su, sv in keys]
    sm = [(Vector(k[0:3]), Vector(k[3:6]), k[6], k[7], k[8]) for k in smooth_profile(flat, steps)]
    rings = [(V(*c), Vector(a).normalized(), r * S, su, sv) for c, a, r, su, sv in list(pre) + sm + list(post)]
    return lathe2(K, p, rings, n, mat)


def cap(end, axis, r_last, su=1.0, sv=1.0, rev=False):
    """rule 2: close an open end through 3 closely spaced shrinking rings, so the ladder cap is tiny and inside the curve.
    axis = the shell's own running direction (never flipped: a flipped axis mirrors the ring frame and twists the
    faces). rev=True closes the START of a shell: rings sit behind `end`-point... i.e. `end` is the tip, shell runs +axis."""
    c, a = Vector(end), Vector(axis).normalized()
    if rev:
        return [(c, a, 0.0045, su, sv), (c + a * 0.008, a, r_last * 0.25, su, sv), (c + a * 0.020, a, r_last * 0.55, su, sv)]
    return [(c - a * 0.012, a, r_last * 0.55, su, sv), (c - a * 0.004, a, r_last * 0.25, su, sv), (c, a, 0.0045, su, sv)]


def cap_tail(keys, end, axis, r_last, su=1.0, sv=1.0):
    return keys + cap(end, axis, r_last, su, sv)


# ---- body: round barrel, a little taller than wide, chest raised
p = K.part("Body1", tuple(V(0, 0, 0.55)), None)
keys = [(Vector((0, y, z)), Y, r, su, sv) for y, r, z, su, sv in
        [(-0.45, 0.21, 0.57, 0.90, 1.18), (-0.36, 0.28, 0.56, 0.90, 1.30), (-0.22, 0.31, 0.53, 0.90, 1.35),
         (-0.06, 0.325, 0.57, 0.90, 1.36), (0.10, 0.315, 0.61, 0.90, 1.34), (0.22, 0.27, 0.64, 0.90, 1.28),
         (0.31, 0.19, 0.66, 0.90, 1.18)]]
shell(p, keys, N_BODY, "Fur", pre=cap((0, -0.49, 0.57), (0, 1, 0), 0.21, 0.90, 1.18, rev=True),
      post=cap((0, 0.355, 0.665), (0, 1, 0), 0.19, 0.90, 1.18))

# ---- head: one round ball, a little wider than tall (su 1.14, sv 0.95), smooth Catmull-Rom profile; only a gentle front
# flattening (front half-depth 0.86 of the radius). The facial disc is PAINTED, not modelled. Neck sunk in the chest.
p = K.part("Head", tuple(V(0, 0.28, 0.70)), "Body1")
hk = [(Vector((0, y, z)), Y, r, su, sv) for y, r, z, su, sv in
      [(0.16, 0.085, 0.82, 1.0, 1.0), (0.18, 0.17, 0.95, 1.08, 0.97), (0.22, 0.225, 1.02, 1.12, 0.95),
       (0.28, 0.258, 1.045, 1.14, 0.95), (0.34, 0.268, 1.05, 1.14, 0.95), (0.40, 0.26, 1.05, 1.14, 0.95),
       (0.46, 0.232, 1.048, 1.13, 0.94), (0.51, 0.18, 1.045, 1.12, 0.93), (0.545, 0.115, 1.043, 1.10, 0.92),
       (0.563, 0.05, 1.042, 1.08, 0.92), (0.570, 0.012, 1.042, 1.05, 0.92)]]
rs = shell(p, hk, N_HEAD, "Fur")
p.sink = rs[0]
# eyes: bead-like, set into the ball (front only just proud of the surface)
EYES = []
for sx in (1, -1):
    ax = Vector((sx * 0.30, 1, 0.05)).normalized()
    c = V(sx * 0.11, 0.505, 1.08)
    EYES.append((tuple(c), tuple(ax)))
    lathe2(K, p, [(c + ax * d * S, ax, r * S, 1.0, 1.0) for d, r in
                  [(-0.05, 0.045), (-0.02, 0.058), (0.012, 0.060), (0.034, 0.050), (0.048, 0.032), (0.055, 0.014), (0.0575, 0.005)]],
           8, "Eye")
# small hooked beak out of the ball's front, curving down (every axis |z| < 0.9: frame() never swaps its up vector)
bk = [((0, 0.535, 1.0), (0, 1, -0.2), 0.030), ((0, 0.572, 0.995), (0, 1, -0.35), 0.032), ((0, 0.600, 0.978), (0, 0.7, -1), 0.026),
      ((0, 0.615, 0.950), (0, 0.52, -1), 0.017), ((0, 0.617, 0.925), (0, 0.5, -1), 0.009), ((0, 0.613, 0.913), (0, 0.5, -1), 0.0045)]
lathe2(K, p, [(V(*c), Vector(a).normalized(), r * S, 0.85, 1.0) for c, a, r in bk], 8, "Beak")
# ear tufts: thick (sv 0.5), leaning out and back with the skull, tapered tips
for sx in (1, -1):
    base = Vector((sx * 0.16, 0.34, 1.22))
    d = Vector((sx * 0.42, -0.18, 1)).normalized()
    tk = [(base + d * t, d, r, 1.0, 0.8) for t, r in [(-0.04, 0.042), (0.02, 0.052), (0.08, 0.044), (0.13, 0.028)]]
    tk = cap_tail(tk, tuple(base + d * 0.17), tuple(d), 0.020, 1.0, 0.8)
    lathe2(K, p, [(V(*c), a, r * S, su, sv) for c, a, r, su, sv in tk], 8, "Fur")

# ---- tail: a rounded fan of 4 overlapping feathers, thick at the root (sunk in the rump), domed tips
p = K.part("Tail1", tuple(V(0, -0.40, 0.55)), "Body1")
TD = Vector((0, -1, -0.45)).normalized()
SIDE = Vector((1, 0, 0))
TAIL_ROOT = None
for i, (yaw, L, dz) in enumerate([(-0.30, 0.30, 0.004), (-0.10, 0.34, 0.0), (0.10, 0.34, 0.0), (0.30, 0.30, 0.004)]):
    d = (TD + SIDE * yaw).normalized()
    T0 = Vector((yaw * 0.10, -0.34, 0.53 + dz))
    tk = [(T0 + d * t, d, r, su, sv) for t, r, su, sv in
          [(0.0, 0.075, 0.9, 0.75), (0.07, 0.08, 1.0, 0.50), (0.16, 0.075, 1.0, 0.36), (0.24, 0.066, 1.0, 0.32)]]
    tk += [(T0 + d * (L - 0.035), d, 0.05, 1.0, 0.32), (T0 + d * (L - 0.012), d, 0.03, 1.0, 0.32), (T0 + d * L, d, 0.008, 1.0, 0.32)]
    rs = lathe2(K, p, [(V(*c), a, r * S, su, sv) for c, a, r, su, sv in tk], N_TAIL, "Fur")
    if i == 1: TAIL_ROOT = rs[0]
p.sink = TAIL_ROOT

# ---- legs: feathered 'trousers' sunk in the belly, pale feathered foot, four dark talons (3 forward, 1 back)
p = K.part("LegL", tuple(V(0.08, -0.02, 0.36)), "Body1")
lk = [((0.08, -0.02, 0.42), 0.06, 1.0), ((0.09, -0.01, 0.30), 0.072, 1.0), ((0.10, 0.0, 0.19), 0.062, 1.0),
      ((0.105, 0.01, 0.11), 0.048, 1.0), ((0.11, 0.02, 0.06), 0.044, 1.05), ((0.11, 0.025, 0.035), 0.040, 1.05),
      ((0.11, 0.025, 0.022), 0.024, 1.0), ((0.11, 0.025, 0.017), 0.008, 1.0)]
rs = lathe2(K, p, [(V(*c), DOWN, r * S, 1.0, sv) for c, r, sv in lk], N_LEG, "Pale")
p.sink = rs[0]
foot = Vector((0.11, 0.025, 0.036))
for d in [(-0.40, 1, -0.25), (0, 1, -0.25), (0.40, 1, -0.25), (0, -1, -0.25)]:
    d = Vector(d).normalized()
    tl = [(foot + d * t, d, r) for t, r in [(0.0, 0.016), (0.04, 0.017), (0.075, 0.013), (0.095, 0.008), (0.105, 0.004)]]
    # claw tip hooks down
    tl[-2] = (tl[-2][0] + Vector((0, 0, -0.004)), d, tl[-2][2])
    tl[-1] = (tl[-1][0] + Vector((0, 0, -0.008)), d, tl[-1][2])
    lathe2(K, p, [(V(*c), a, max(r, 0.0024) * S, 1.0, 0.85) for c, a, r in tl], 6, "Dark")
K.mirror("LegL", "LegR", parent="Body1")

# ---- wings: broad, rounded, thick; each strip starts on the previous strip's radius, 0.04 base (0.08 studs) inside it
WZ = 0.66


def wy(x):
    return 0.08 - 0.14 * (x - 0.14)


def interp(prof, x):
    for (x0, r0), (x1, r1) in zip(prof, prof[1:]):
        if x0 <= x <= x1:
            return r0 + (r1 - r0) * (x - x0) / (x1 - x0)
    return prof[-1][1]


P1 = [(0.10, 0.14), (0.16, 0.25), (0.34, 0.29), (0.54, 0.275), (0.60, 0.25), (0.625, 0.20)]
# child root rings sit just behind the hinge (pivot - 0.01): they barely move in flap poses, and are still
# ~0.12 base (0.23 studs) inside the parent's end, so the joint stays covered (rule 1)
P2 = [(0.53, interp(P1, 0.53) * 0.97), (0.58, 0.27), (0.78, 0.27), (0.96, 0.255), (1.02, 0.225), (1.045, 0.17)]
P3 = [(0.95, interp(P2, 0.95) * 0.97), (1.00, 0.25), (1.14, 0.24), (1.25, 0.20), (1.32, 0.14), (1.36, 0.08)]
TH = 0.22   # thickness ratio: a 0.29 chord-radius strip is ~0.17 studs thick, never a paper flap


def wing_keys(prof, sv, child=False):
    k = [(Vector((x, wy(x), WZ + 0.012 * (x - 0.1))), X, r, 1.0, sv) for x, r in prof]
    if child:   # root ring hidden inside the parent strip in every flap pose: 0.78 radius, 0.50 thickness
        c, a, r, su, v = k[0]; k[0] = (c, a, r * 0.78, su, v * 0.50)
    return k


def airfoil(rings, scallop=0.0, x_sc=9.0):
    """rule 3: reshape each elliptical wing ring into an airfoil: thick rounded leading edge (+Y) tapering to a thin
    trailing edge, cambered (arches up mid-chord, edges down), a slight downward droop toward the tip, and (scallop>0)
    a scalloped trailing edge of feather tips. A pure function of world position, so chained strips stay matched."""
    for i, ring in enumerate(rings):
        n = len(ring)
        cy = sum(v.co.y for v in ring) / n; cz = sum(v.co.z for v in ring) / n
        rch = max(abs(v.co.y - cy) for v in ring) or 1e-6
        for v in ring:
            t = (v.co.y - cy) / rch                       # +1 leading edge, -1 trailing edge
            f = 0.40 + 0.85 * min(1.0, max(0.0, (t + 1) / 1.35))
            x = abs(v.co.x) / S
            camber = 0.10 * rch * (1 - t * t)
            droop = 0.05 * S * max(0.0, (x - 0.5) / 0.9) ** 2
            v.co.z = cz + (v.co.z - cz) * f + camber - droop
            if scallop and i > 1 and t < -0.3:      # root rings stay plain: they sit inside the parent strip
                k = (-t - 0.3) / 0.7
                v.co.y -= scallop * S * k * (0.5 + 0.5 * math.cos(2 * math.pi * x * x_sc))


def wing_cap(prof, sv):
    xe = prof[-1][0] + 0.022
    return cap((xe, wy(xe), WZ + 0.012 * (xe - 0.1)), (1, 0, 0), prof[-1][1], 1.0, sv)


STRIPS = [("WingL1", "Body1", 0.14, P1, TH, "Fur"), ("WingL2", "WingL1", 0.54, P2, TH * 0.95, "Fur"),
          ("WingL3", "WingL2", 0.96, P3, TH * 0.9, "Fur")]
for name, parent, px, prof, sv, mat in STRIPS:
    p = K.part(name, tuple(V(px, wy(px), WZ)), parent)
    rs = shell(p, wing_keys(prof, sv, parent != "Body1"), N_WING, mat, steps=1, post=wing_cap(prof, sv))
    airfoil(rs, scallop={"WingL1": 0.0, "WingL2": 0.012, "WingL3": 0.03}[name])
    p.sink = rs[0]
for i in (1, 2, 3):
    K.mirror("WingL%d" % i, "WingR%d" % i, parent="Body1" if i == 1 else "WingR%d" % (i - 1))

ORDER = ["Body1", "Head", "Tail1", "LegL", "LegR", "WingL1", "WingL2", "WingL3", "WingR1", "WingR2", "WingR3"]


def wings(a1, a2, a3, z1=0):
    return {"WingL1": (0, -a1, z1), "WingL2": (0, -a2, 0), "WingL3": (0, -a3, 0),
            "WingR1": (0, a1, -z1), "WingR2": (0, a2, 0), "WingR3": (0, a3, 0)}


def fold(e1, e2, e3):
    m = lambda e: (e[0], -e[1], -e[2])
    return {"WingL1": e1, "WingL2": e2, "WingL3": e3, "WingR1": m(e1), "WingR2": m(e2), "WingR3": m(e3),
            "_open": ["WingL2", "WingL3", "WingR2", "WingR3"]}


FOLD = fold((-68.8, 18.7, -87.9), (0.0, -6.0, 180.0), (1.7, -11.9, 171.8))   # the Crow's fold, unchanged
POSES = {
    "rest": {},
    "fold": FOLD,
    "foldPeck": {**FOLD, "Head": (20, 0, 0), "LegL": (-20, 0, 0), "LegR": (-20, 0, 0)},
    "upstroke": {**wings(40, 20, 15, 10), "Head": (-15, 0, 20), "Tail1": (15, 0, 0), "LegL": (40, 0, 0), "LegR": (40, 0, 0)},
    "downstroke": {**wings(-35, -15, -15, -10), "Head": (20, 0, -20), "Tail1": (-10, 0, 15), "LegL": (-25, 0, 0), "LegR": (25, 0, 0)},
}


def same_rig(k):
    src = os.path.join(HERE, "..", "..", "Crow", "crow_rig.json")
    if not os.path.exists(src): src = os.path.join(HERE, "crow_rig_reference.json")
    old = json.load(open(src))
    om = {q["name"]: q for q in old["parts"]}
    bad = []
    for n in ORDER:
        q = om.get(n)
        par = k.parts[n].parent
        if not q or (q["parent"] if q["parent"] != "CrowRig" else None) != par:
            bad.append(n + "(name/parent)"); continue
        if max(abs(a * 1.3 - b) for a, b in zip(q["pivot"], k.parts[n].pivot)) > 2e-3:
            bad.append(n + "(pivot)")
    same_poses = set(old["posesTested"]) == set(POSES) and all(
        {a: list(b) if not isinstance(b, list) else b for a, b in POSES[pn].items()} ==
        {a: b for a, b in old["posesTested"][pn].items()} for pn in POSES)
    good = not bad and len(om) == len(ORDER) and same_poses
    return good, "same names/parents as the Crow, pivots = Crow x 1.3, same posesTested: %s%s" % (
        "yes" if same_poses else "NO", (" | bad: " + ", ".join(bad)) if bad else "")


def head_turn(k):
    k._apply(ORDER, POSES["foldPeck"])
    z = min(v.z for v in k.world_verts("Head"))
    k._apply(ORDER, {})
    return True, "foldPeck: lowest point of the head %.2f studs above ground" % z


VIEWS = {"front": ((0, 10.0, 1.4), (0, 0, 1.3), 6.0),
         "side": ((10.0, 0.0, 1.4), (0, -0.1, 1.2), 4.6),
         "three_quarter": ((6.5, 5.7, 4.4), (0, -0.1, 1.2), None)}
CLOSEUPS = [("fold_closeup_hinge.png", "fold", (2.6, 2.2, 2.4), (0.3, 0.0, 1.2)),
            ("upstroke_closeup_wingjoints.png", "upstroke", (2.8, 3.1, 3.1), (1.2, 0.0, 1.5)),
            ("closeup_head.png", "rest", (1.6, 3.4, 2.2), (0, 1.0, 1.95))]
K.finish(ORDER, POSES, VIEWS, CLOSEUPS, ref_block_at=(-4.2, 2.0, 0.5),
         checks=[("same rig", same_rig), ("head reach", head_turn),
                 ("fold spec", lambda k: k.fold_check(ORDER, FOLD, ["WingL1", "WingL2", "WingL3", "WingR1", "WingR2", "WingR3"]))])
