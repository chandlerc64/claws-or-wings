"""Crow remodel (2026-12-16): same rig as models/Crow (part names, parents, pivots, poses incl. fold/foldPeck), with
much higher-detail shells, built to Rook's review rules (models/remodel/REVIEW_RULES.md).

Run: blender.exe -b --factory-startup --python-exit-code 1 -P build_crow.py   then paint_crow.py
What changed against the first Crow: 20-sided Catmull-Rom body with a deep breast; a flat-crowned heavy head; a thick,
deep, down-curved beak; scaled legs with feathered "trousers", three forward toes and a hind toe (was a box);
wing chain sampled from ONE chord/thickness profile so the three segments meet without steps (rule 1); five
splayed, rounded primary "fingers" on the wing tip; a thicker, longer wedge tail. Tips close to a point (rule 2).
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from creaturekit import Creature, Y, X, DOWN
from remodelkit import lathe2, smooth_profile
from mathutils import Vector

S = 1.5          # the first Crow was authored at sparrow scale x1.5; keep its numbers so pivots match exactly
K = Creature("Crow", HERE, tri_budget=4600, colours={
    "Black": (0.06, 0.06, 0.08, 1), "Sheen": (0.10, 0.11, 0.16, 1), "Beak": (0.12, 0.12, 0.13, 1),
    "Eye": (0.30, 0.22, 0.10, 1)})


def V(x, y, z):
    return Vector((x * S, y * S, z * S))


def interp(keys, x):
    for (x0, *a), (x1, *b) in zip(keys, keys[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            return [p + (q - p) * t for p, q in zip(a, b)]
    return list(keys[0][1:] if x < keys[0][0] else keys[-1][1:])


BZ = 0.55

# ---- body: deep breast, high rounded back and full flanks so the folded wing sits wholly inside it (no specks);
#      the folded-wing wedge on the flank is painted (paint_crow.py), one closed shell (parent of everything)
p = K.part("Body1", tuple(V(0, 0, BZ)), None)
lathe2(K, p, [(V(0, y, z), Y, r * S, su, sv) for y, r, z, su, sv in smooth_profile(
    [(-0.58, 0.03, 0.585, 0.85, 0.85), (-0.54, 0.09, 0.582, 0.86, 0.95), (-0.47, 0.155, 0.588, 0.97, 1.14),
     (-0.38, 0.22, 0.596, 1.03, 1.41),
     (-0.22, 0.27, 0.578, 1.02, 1.39), (-0.02, 0.297, 0.562, 0.95, 1.24), (0.16, 0.285, 0.565, 0.89, 1.22),
     (0.29, 0.23, 0.57, 0.86, 1.02), (0.37, 0.14, 0.60, 0.88, 0.96), (0.42, 0.05, 0.62, 0.90, 0.90),
     (0.435, 0.012, 0.625, 0.9, 0.9)], 2)], 18, "Black")

# ---- head: flat crown, full cheeks, heavy beak, eye beads 0.06 studs radius (read at player distance)
p = K.part("Head", tuple(V(0, 0.28, 0.70)), "Body1")
rs = lathe2(K, p, [(V(0, y, z), Y, r * S, su, sv) for y, r, z, su, sv in smooth_profile(
    [(0.24, 0.075, 0.66, 1.0, 1.0), (0.29, 0.13, 0.705, 0.96, 1.0), (0.35, 0.165, 0.75, 0.93, 1.0),
     (0.42, 0.175, 0.778, 0.92, 0.96), (0.49, 0.155, 0.788, 0.90, 0.91), (0.545, 0.11, 0.786, 0.86, 0.85),
     (0.575, 0.06, 0.782, 0.82, 0.80), (0.585, 0.02, 0.78, 0.8, 0.8)], 2)], 16, "Black")
p.sink = rs[0]
# beak: deep at the base (taller than wide), curved culmen dropping to a hooked-down tip; closes to a point
lathe2(K, p, [(V(0, y, z), Y, r * S, su, sv) for y, r, z, su, sv in smooth_profile(
    [(0.50, 0.082, 0.776, 0.70, 1.0), (0.56, 0.079, 0.773, 0.68, 1.0), (0.63, 0.062, 0.762, 0.64, 1.0),
     (0.70, 0.044, 0.747, 0.60, 1.0), (0.76, 0.026, 0.731, 0.60, 1.0), (0.80, 0.012, 0.715, 0.62, 1.0),
     (0.815, 0.004, 0.706, 0.7, 1.0)], 1)], 12, "Beak")
for sx in (1, -1):
    ax = Vector((sx, 0.12, 0.0)).normalized()
    c = V(sx * 0.125, 0.45, 0.80)
    lathe2(K, p, [(c + ax * dx * S, ax, r * S, 1.0, 1.0) for dx, r in
                  [(-0.035, 0.030), (0.0, 0.040), (0.018, 0.032), (0.030, 0.014), (0.034, 0.005)]], 10, "Eye")

# ---- tail (rule 3: 0.19-0.30 thickness ratio, not a flat flap): thick, long, rounded wedge (wider then closing to a rounded point); root sunk in the body
p = K.part("Tail1", tuple(V(0, -0.40, BZ)), "Body1")
TAIL = [(-0.36, 0.070, 0.30), (-0.42, 0.090, 0.28), (-0.52, 0.118, 0.25), (-0.64, 0.145, 0.22), (-0.76, 0.165, 0.20),
        (-0.86, 0.178, 0.19), (-0.93, 0.170, 0.19), (-0.975, 0.135, 0.20), (-1.0, 0.085, 0.22), (-1.013, 0.03, 0.3),
        (-1.016, 0.006, 0.5)]
rs = lathe2(K, p, [(V(0, y, BZ - 0.03 * (-0.36 - y)), Y, r * S, 1.0, sv) for y, r, sv in TAIL], 10, "Sheen")
p.sink = rs[0]

# ---- legs (rules 4/7): tarsus top sunk in the body, trousers' widest ring at the body surface, three front toes + hind toe
LX, LY = 0.08, -0.02
p = K.part("LegL", tuple(V(0.08, -0.02, 0.36)), "Body1")
rs = lathe2(K, p, [(V(LX, LY, z), DOWN, r * S, 1.0, 1.0) for z, r in
                   [(0.40, 0.034), (0.30, 0.029), (0.20, 0.025), (0.12, 0.022), (0.06, 0.021), (0.035, 0.024)]], 8, "Beak")
p.sink = rs[0]
lathe2(K, p, [(V(LX, LY + 0.01, z), DOWN, r * S, 1.0, 1.1) for z, r in
              [(0.34, 0.03), (0.27, 0.05), (0.225, 0.058), (0.19, 0.045), (0.165, 0.02), (0.158, 0.006)]], 8, "Black")
ank = V(LX, LY, 0.03)
for ang, ln in [(-24, 0.15), (0, 0.17), (24, 0.15), (180, 0.09)]:
    import math
    a = math.radians(ang)
    d = Vector((math.sin(a), math.cos(a), -0.10)).normalized()
    lathe2(K, p, [(ank + d * t * S, d, r * S, 1.0, 0.8) for t, r in
                  [(-0.01, 0.014), (0.02, 0.018), (ln * 0.7, 0.012), (ln, 0.004)]], 6, "Beak")
K.mirror("LegL", "LegR", parent="Body1")

# ---- wings: one chord/thickness profile for the whole span, sampled by every segment (rule 1)
WZ = 0.66


def wy(x):
    return 0.08 - 0.14 * (x - 0.14)


WING = smooth_profile([(0.10, 0.12, 0.30), (0.16, 0.225, 0.19), (0.30, 0.258, 0.175), (0.54, 0.238, 0.165),
                       (0.78, 0.205, 0.16), (0.96, 0.180, 0.16), (1.06, 0.160, 0.16), (1.14, 0.128, 0.17),
                       (1.20, 0.080, 0.21), (1.235, 0.030, 0.34), (1.245, 0.006, 0.6)], 3)


def wring(x, k=1.0):
    r, sv = interp(WING, x)
    return (V(x, wy(x), WZ), X, r * S * k, 1.0, sv)


def wing_seg(name, parent, x0, x1, mat):
    """x0 = pivot (child starts just inside the parent), x1 = next pivot or None (tip).
    Rook rule 1: the child's front end sits 0.08 studs (0.055 here) back inside the parent, growing 0.5 -> 0.94 -> 0.98
    -> 1.0 of the shared profile. Rule 5: the parent narrows to 0.92 at the joint and ends in a 0.82 -> 0.40 dome
    inside the child's opening, so the child covers the joint at rest and the bend shows no bead/crease."""
    p = K.part(name, tuple(V(x0, wy(x0), WZ)), parent)
    xs = [x0 - 0.055, x0 - 0.03, x0, x0 + 0.04] if parent != "Body1" else [0.05, 0.10, 0.16]
    ks = [0.5, 0.94, 0.98, 1.0] if parent != "Body1" else [0.75, 1.0, 1.0]
    rings = [wring(x, k) for x, k in zip(xs, ks)]
    end = x1 if x1 else 1.245
    n_mid = max(2, int((end - xs[-1]) / 0.05))
    rings += [wring(xs[-1] + (end - xs[-1]) * i / n_mid, 0.92 if (x1 and i == n_mid) else 1.0) for i in range(1, n_mid + 1)]
    if x1:   # Rook rule 5: the dome under the child's opening is ~0.85x the child's front radius
        rings += [wring(x1 + 0.025, 0.82), wring(x1 + 0.045, 0.40)]
    rs = lathe2(K, p, rings, 10, mat)
    p.sink = rs[0]
    return p


wing_seg("WingL1", "Body1", 0.14, 0.54, "Black")
wing_seg("WingL2", "WingL1", 0.54, 0.96, "Black")
p = wing_seg("WingL3", "WingL2", 0.96, None, "Sheen")
# five splayed primaries ("fingers"): rounded, ~0.035 studs thick, fanned from the leading edge back
for i in range(5):
    f = i / 4
    root = V(1.04 + 0.03 * f, wy(1.04) + 0.085 - 0.19 * f, WZ)
    d = Vector((1.0, 0.03 - 0.34 * f, -0.02 * f)).normalized()
    ln = 0.33 - 0.10 * f
    lathe2(K, p, [(root + d * t * S, d, r * S, 1.0, 0.42) for t, r in
                  [(0.0, 0.020), (0.05, 0.036), (ln * 0.55, 0.032), (ln * 0.9, 0.016), (ln, 0.004)]],
           6, "Sheen")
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


FOLD = fold((-68.8, 18.7, -87.9), (0.0, -6.0, 180.0), (1.7, -11.9, 171.8))
POSES = {
    "rest": {},
    "fold": FOLD,
    "foldPeck": {**FOLD, "Head": (20, 0, 0), "LegL": (-20, 0, 0), "LegR": (-20, 0, 0)},
    "upstroke": {**wings(40, 20, 15, 10), "Head": (-15, 0, 20), "Tail1": (15, 0, 0), "LegL": (40, 0, 0), "LegR": (40, 0, 0)},
    "downstroke": {**wings(-35, -15, -15, -10), "Head": (20, 0, -20), "Tail1": (-10, 0, 15), "LegL": (-25, 0, 0), "LegR": (25, 0, 0)},
}


def same_rig(k):
    src = os.path.join(HERE, "..", "..", "Crow", "crow_rig.json")
    if not os.path.exists(src): src = os.path.join(HERE, "original_rig.json")
    old = json.load(open(src))
    om = {q["name"]: q for q in old["parts"]}
    bad = [n for n in ORDER if n not in om or om[n]["parent"] != (k.parts[n].parent or "CrowRig")
           or max(abs(a - b) for a, b in zip(om[n]["pivot"], k.parts[n].pivot)) > 1e-4]
    bad += [n for n in POSES if json.loads(json.dumps(POSES[n])) != old["posesTested"].get(n)]
    return not bad and len(om) == len(ORDER), "same names/parents/pivots/poses as models/Crow/crow_rig.json" + (
        ": " + ", ".join(bad) if bad else "")


def fold_back(k, need=0.03):
    """Rook (Crow review 2): folded, every wing point whose nearest body surface faces up (normal z > 0.35, the back)
    sits at least `need` studs INSIDE the body (no specks); lower-flank points are counted and logged (all inside on the current build)."""
    worst_back, flank_out, flank_max, n_back, shallow, proud = 9.0, 0, 0.0, 0, [], []
    k._apply(ORDER, FOLD)
    bvh = k._bvh(k.obj["Body1"])
    for w in ("WingL1", "WingL2", "WingL3", "WingR1", "WingR2", "WingR3"):
        for q in k.world_verts(w):
            loc, nrm, _i, dist = bvh.find_nearest(q)
            depth = dist if k._inside(bvh, q) else -dist
            if nrm.z > 0.35:
                n_back += 1
                if depth < 0.03: shallow.append((w, round(depth, 3), tuple(round(c, 2) for c in q)))
                worst_back = min(worst_back, depth)
            elif depth < 0:
                flank_out += 1; flank_max = max(flank_max, -depth)
                proud.append((w, round(-depth, 3), tuple(round(c, 2) for c in q)))
    k._apply(ORDER, {})
    if proud:
        k.log("    proud flank points (%d): %s" % (len(proud), sorted(proud, key=lambda t: -t[1])[:8]))
    if shallow:
        k.log("    shallow back points (%d): %s" % (len(shallow), sorted(shallow, key=lambda t: t[1])[:12]))
    return worst_back >= need, ("back: %d wing points, shallowest %.3f studs inside (need >= %.2f); flank: %d points "
                                "outside, max %.3f studs" % (n_back, worst_back, need, flank_out, flank_max))


VIEWS = {"front": ((0, 8.0, 1.0), (0, 0, 1.0), 4.6),
         "side": ((8.0, 0.0, 1.0), (0, -0.1, 0.9), 3.4),
         "three_quarter": ((5.0, 4.4, 3.4), (0, -0.1, 0.9), None),
         "top": ((0, 0, 9.0), (0, -0.1, 0), 4.6)}
CLOSEUPS = [("fold_closeup_hinge.png", "fold", (1.95, 1.65, 1.8), (0.22, 0.0, 0.9)),
            ("upstroke_closeup_wingjoints.png", "upstroke", (2.1, 2.4, 2.4), (0.9, 0.0, 1.2)),
            ("rest_closeup_wingtip.png", "rest", (2.2, -1.0, 3.0), (1.75, -0.1, 1.0))]
K.finish(ORDER, POSES, VIEWS, CLOSEUPS, ref_block_at=(-3.2, 1.5, 0.5),
         checks=[("same rig", same_rig), ("fold back depth", fold_back),
                 ("fold spec", lambda k: k.fold_check(ORDER, FOLD, ["WingL1", "WingL2", "WingL3", "WingR1", "WingR2", "WingR3"]))])
