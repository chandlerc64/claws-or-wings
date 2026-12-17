"""Sparrow remodel (2026-12-16): same rig as models/Sparrow (part names, parents, pivots, poses incl. fold/foldPeck).

Run: blender.exe -b --factory-startup --python-exit-code 1 -P build_sparrow.py   then paint_sparrow.py
What changed against the first Sparrow: Catmull-Rom profiles everywhere (round, plump body and skull, no steps), a short
conical beak, bead eyes, inner wing strips with more rings, the wingtip (WingL3) split into four swept primary feathers
so the spread wing ends in a scalloped edge, a fanned tail of five feathers, and toes instead of a box foot.
Only Body1 / WingL1 / WingL2 are parents, so those stay a single closed shell (parity joint test); leaf parts
(Head, Tail1, WingL3, legs) may hold several closed shells.
"""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from creaturekit import Creature, Y, X, DOWN
from remodelkit import lathe2, smooth_profile
from mathutils import Vector

K = Creature("Sparrow", HERE, tri_budget=4600, colours={
    "Brown": (0.48, 0.33, 0.20, 1), "Pale": (0.86, 0.80, 0.70, 1), "Dark": (0.22, 0.15, 0.10, 1),
    "Beak": (0.80, 0.62, 0.30, 1), "Eye": (0.03, 0.03, 0.04, 1)})
N_BODY, N_HEAD, N_WING, N_FEATHER = 20, 16, 10, 8
BZ = 0.55


def along_y(keys, steps=2):
    return [(Vector((0, y, z)), Y, r, su, sv) for y, r, z, su, sv in smooth_profile(keys, steps)]


# ---- body: plump round chest, belly hangs a touch low, tapers to the tail
p = K.part("Body1", (0, 0.0, BZ), None)
lathe2(K, p, along_y([(-0.45, 0.06, 0.56, 0.90, 0.90), (-0.37, 0.16, 0.555, 0.90, 0.92), (-0.22, 0.27, 0.545, 0.88, 0.98),
                      (-0.02, 0.315, 0.535, 0.88, 1.02), (0.15, 0.30, 0.54, 0.90, 1.02), (0.27, 0.23, 0.56, 0.92, 1.0),
                      (0.34, 0.14, 0.58, 0.92, 0.98), (0.385, 0.05, 0.59, 0.92, 0.95)]), N_BODY, "Brown")

# ---- head: neck sunk in the chest, round skull, short conical beak, bead eyes
p = K.part("Head", (0, 0.26, 0.70), "Body1")
rs = lathe2(K, p, along_y([(0.22, 0.09, 0.66, 1.0, 1.0), (0.28, 0.16, 0.71, 1.0, 1.0), (0.36, 0.20, 0.78, 1.0, 0.98),
                           (0.45, 0.19, 0.81, 0.97, 0.96), (0.52, 0.14, 0.815, 0.95, 0.92), (0.565, 0.07, 0.81, 0.92, 0.88),
                           (0.585, 0.02, 0.805, 0.9, 0.85)]), N_HEAD, "Brown")
p.sink = rs[0]
lathe2(K, p, [(Vector((0, y, z)), Y, r, 1.0, 0.86) for y, r, z in
              [(0.50, 0.062, 0.79), (0.56, 0.058, 0.787), (0.61, 0.040, 0.783), (0.65, 0.022, 0.779), (0.685, 0.007, 0.776)]], 10, "Beak")
for sx in (1, -1):
    ax = Vector((sx, 0.25, 0.1)).normalized()
    c = Vector((sx * 0.165, 0.44, 0.85))
    lathe2(K, p, [(c + ax * dx, ax, r, 1.0, 1.0) for dx, r in [(-0.03, 0.03), (0.0, 0.038), (0.016, 0.032), (0.027, 0.012)]], 8, "Eye")

def dome(t0, R, stretch=1.0, angles=(24, 46, 66, 82)):
    """round tip (review rule 2): rings every ~22 deg of a quarter circle, so no wall-to-cap edge is sharper than
    the kit's 30 deg hard-edge split and no grey ring shows at the tip"""
    return [(t0 + stretch * R * math.sin(math.radians(a)), max(0.0045, R * math.cos(math.radians(a)))) for a in angles]


def feather(K, p, c0, dh, L, prof, sv, droop, mat, n=8, angles=(30, 58, 82)):
    """thick, curved feather (review rule 3): body profile + domed tip, axis bends down by `droop` studs at the tip"""
    up = Vector((0, 0, 1))
    pts = prof + dome(prof[-1][0], prof[-1][1], 1.3, angles)
    s = L / pts[-1][0]
    rings = []
    for t, r in pts:
        u = t * s / L
        c = c0 + dh * (t * s) - up * (droop * u * u)
        d = (dh - up * (2 * droop * u / L)).normalized()
        rings.append((c, d, r, 1.0, sv))
    return lathe2(K, p, rings, n, mat)


# ---- tail: root plug sunk in the body (holds the sink) + five thick feathers fanned back, curving down a touch
p = K.part("Tail1", (0, -0.34, BZ), "Body1")
rs = lathe2(K, p, [(Vector((0, y, BZ)), Y, r, 1.0, 0.5) for y, r in
                   [(-0.30, 0.07), (-0.36, 0.09), (-0.44, 0.085)] + [(-0.44 - dt, r) for dt, r in dome(0.0, 0.085)]],
            N_FEATHER, "Dark")
p.sink = rs[0]
for ang, L in [(-20, 0.47), (-10, 0.51), (0, 0.53), (10, 0.51), (20, 0.47)]:
    a = math.radians(ang)
    dh = Vector((math.sin(a), -math.cos(a), -0.05)).normalized()
    c0 = Vector((0, -0.37, BZ + 0.006 * (2 - abs(ang) / 10)))
    feather(K, p, c0, dh, L, [(0.0, 0.042), (0.14, 0.072), (0.38, 0.082)], 0.30, 0.035, "Dark")

# ---- legs: top ring sunk deep in the belly (rules 4/6), feathered thigh widest right at the belly surface z~0.23 (rule 7), thin shank, three toes forward and one back
p = K.part("LegL", (0.08, -0.02, 0.36), "Body1")
rs = lathe2(K, p, [(Vector((0.08, -0.02, z)), DOWN, r, 1.0, 1.0) for z, r in
                   [(0.40, 0.05), (0.30, 0.065), (0.24, 0.062), (0.20, 0.035), (0.14, 0.022), (0.08, 0.020), (0.04, 0.022)]], 8, "Beak")
p.sink = rs[0]
heel = Vector((0.08, -0.02, 0.026))
for sx, dy, L in [(0.30, 1.0, 0.14), (0.0, 1.0, 0.16), (-0.30, 1.0, 0.14), (0.0, -1.0, 0.09)]:
    d = Vector((sx, dy, -0.06)).normalized()
    pts = [(-0.012, 0.016), (L * 0.70, 0.013)] + dome(L * 0.70, 0.013, 1.0, (45, 80))
    lathe2(K, p, [(heel + d * t, d, r, 1.0, 0.85) for t, r in pts], 6, "Beak")
K.mirror("LegL", "LegR", parent="Body1")

# ---- wings (review rule 1): each strip's front ring starts ~0.08 back inside the strip before it with that strip's
# radius there, and each strip's end tapers inside the next one to ~0.85x its radius (rule 5), so the chain never shows a step when it bends.
WZ = 0.66


def wy(x):          # chord centre drifts back toward the tip (same line as the first Sparrow)
    return 0.08 - 0.16 * (x - 0.14)


def strip(keys):
    """keys [(x, half-chord, thickness ratio)] -> lathe rings along +X, Catmull-Rom smoothed"""
    return [(Vector((x, wy(x), WZ)), X, r, 1.0, sv) for x, r, sv in smooth_profile(keys, 2)]


p = K.part("WingL1", (0.14, wy(0.14), WZ), "Body1")
rs = lathe2(K, p, strip([(0.10, 0.12, 0.25), (0.16, 0.20, 0.25), (0.32, 0.23, 0.24), (0.48, 0.21, 0.23), (0.53, 0.16, 0.21),
                         (0.58, 0.06, 0.20)]), N_WING, "Brown")
p.sink = rs[0]
p = K.part("WingL2", (0.50, wy(0.50), WZ), "WingL1")
rs = lathe2(K, p, strip([(0.46, 0.15, 0.12), (0.50, 0.168, 0.15), (0.56, 0.19, 0.22), (0.72, 0.18, 0.22), (0.82, 0.162, 0.21),
                         (0.86, 0.145, 0.20), (0.885, 0.11, 0.19), (0.925, 0.045, 0.18)]), N_WING, "Brown")
p.sink = rs[0]
p = K.part("WingL3", (0.86, wy(0.86), WZ), "WingL2")
rs = lathe2(K, p, strip([(0.82, 0.11, 0.11), (0.86, 0.125, 0.16), (0.92, 0.135, 0.20), (0.98, 0.12, 0.20), (1.01, 0.08, 0.20),
                         (1.03, 0.04, 0.20)]), N_WING, "Dark")
p.sink = rs[0]
# primaries: thick, round-tipped, spread along the chord at the wrist, each swept further back than the one in front
for k, (off, ang, L) in enumerate([(0.05, -8, 0.30), (0.015, -15, 0.31), (-0.02, -22, 0.29), (-0.055, -30, 0.26)]):
    a = math.radians(ang)
    dh = Vector((math.cos(a), math.sin(a), 0.0))
    c0 = Vector((0.90, wy(0.90) + off, WZ + 0.005 * (1.5 - k)))
    feather(K, p, c0, dh, L, [(0.0, 0.045), (0.08, 0.062), (0.19, 0.066)], 0.25, 0.02, "Dark")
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


FOLD = fold((-45.0, 0.0, -85.0), (1.7, -11.9, 171.8), (-3.4, -11.5, -163.7))
POSES = {
    "rest": {},
    "fold": FOLD,
    "foldPeck": {**FOLD, "Head": (20, 0, 0), "LegL": (-20, 0, 0), "LegR": (-20, 0, 0)},
    "upstroke": {**wings(40, 20, 15, 10), "Head": (-15, 0, 20), "Tail1": (15, 0, 0), "LegL": (40, 0, 0), "LegR": (40, 0, 0)},
    "downstroke": {**wings(-35, -15, -15, -10), "Head": (20, 0, -20), "Tail1": (-10, 0, 15), "LegL": (-25, 0, 0), "LegR": (25, 0, 0)},
}


def fold_worst(k):
    """diagnostic: where WingL3 sits furthest outside the body in the fold pose (rest-space coords of that vertex)"""
    k._apply(ORDER, FOLD)
    bvh = k._bvh(k.obj["Body1"])
    ob = k.obj["WingL3"]; mw = ob.matrix_world
    rows = []
    for v in ob.data.vertices:
        p = mw @ v.co
        if not k._inside(bvh, p):
            rows.append(((bvh.find_nearest(p)[0] - p).length, tuple(round(c, 3) for c in (v.co + k.parts["WingL3"].pivot)), tuple(round(c, 3) for c in p)))
    k._apply(ORDER, {})
    rows.sort(reverse=True)
    return True, " | ".join("%.3f rest%s world%s" % r for r in rows[:6])


def same_rig(k):
    src = os.path.join(HERE, "..", "..", "Sparrow", "sparrow_rig.json")
    if not os.path.exists(src): src = os.path.join(HERE, "original_rig.json")
    old = json.load(open(src))
    om = {q["name"]: q for q in old["parts"]}
    bad = [n for n in ORDER if n not in om or om[n]["parent"] != (k.parts[n].parent or "SparrowRig")
           or max(abs(a - b) for a, b in zip(om[n]["pivot"], k.parts[n].pivot)) > 1e-4]
    bad += ["poses differ"] if json.dumps(old.get("posesTested"), sort_keys=True) != json.dumps(
        {n: {q: list(v) for q, v in pz.items()} for n, pz in POSES.items()}, sort_keys=True) else []
    return not bad and len(om) == len(ORDER), "same names/parents/pivots/poses as models/Sparrow/sparrow_rig.json" + (
        ": " + ", ".join(bad) if bad else "")


VIEWS = {"front": ((0, 6.0, 0.7), (0, 0, 0.7), 3.0),
         "side": ((6.0, 0.0, 0.7), (0, -0.1, 0.6), 2.4),
         "three_quarter": ((3.4, 3.0, 2.4), (0, -0.05, 0.6), None),
         "top": ((0, 0, 7.0), (0, -0.1, 0), 3.0)}
CLOSEUPS = [("fold_closeup_hinge.png", "fold", (1.3, 1.1, 1.2), (0.15, 0.0, 0.6)),
            ("upstroke_closeup_wingjoints.png", "upstroke", (1.4, 1.6, 1.6), (0.6, 0.0, 0.8)),
            ("downstroke_closeup_wingjoints.png", "downstroke", (1.4, 1.6, 0.4), (0.6, 0.0, 0.5))]
K.finish(ORDER, POSES, VIEWS, CLOSEUPS, ref_block_at=(-2.2, 1.0, 0.5),
         checks=[("same rig", same_rig),
                 ("fold per wing", lambda k: (True, "; ".join("%s %s" % (w, k.fold_check(ORDER, FOLD, [w])[1].split(" (")[0]) for w in ("WingL1", "WingL2", "WingL3")))),
                 ("fold worst", fold_worst),
                 ("fold spec", lambda k: k.fold_check(ORDER, FOLD, ["WingL1", "WingL2", "WingL3", "WingR1", "WingR2", "WingR3"]))])
