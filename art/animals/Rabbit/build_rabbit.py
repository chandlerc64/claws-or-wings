"""Rabbit remodel (2026-12-16): same rig as models/Rabbit (part names, parents, pivots, poses), higher-detail shells.

Run: blender.exe -b --factory-startup --python-exit-code 1 -P build_rabbit.py   then paint_rabbit.py
What changed against the first Rabbit: 20-sided torso with per-ring shape (round rump, rounded haunches that bulge past
the hips), Catmull-Rom profiles, a rounder head with cheeks and a split muzzle bump, long upright cupped ears,
rounded front paws and long hind feet (were boxes), and a round cotton tail.
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from creaturekit import Creature, Y, X, DOWN
from remodelkit import lathe2, smooth_profile, paw
from mathutils import Vector

K = Creature("Rabbit", HERE, tri_budget=4600, colours={
    "Fur": (0.62, 0.52, 0.42, 1), "Pale": (0.90, 0.86, 0.80, 1), "Pink": (0.88, 0.62, 0.62, 1),
    "Eye": (0.04, 0.04, 0.05, 1)})
N_BODY, N_HEAD, N_LEG, N_EAR = 20, 20, 10, 12
BZ = 0.73
EYE = (0.255, 0.86, 1.14)   # paint_rabbit.py uses the same centre


def along_y(keys, steps=2):
    return [(Vector((0, y, z)), Y, r, su, sv) for y, r, z, su, sv in smooth_profile(keys, steps)]


# ---- torso: chest (Body1) and round rump (Body2) on one profile, each tapers only inside the other
p = K.part("Body1", (0, 0.30, BZ), None)
lathe2(K, p, along_y([(-0.16, 0.40, 0.74, 0.86, 1.00), (-0.08, 0.50, 0.74, 0.86, 1.00), (0.02, 0.50, 0.75, 0.86, 1.00),
                      (0.14, 0.475, 0.75, 0.84, 1.00), (0.26, 0.45, 0.76, 0.82, 1.00), (0.40, 0.385, 0.77, 0.82, 1.00),
                      (0.52, 0.28, 0.79, 0.85, 1.00), (0.62, 0.12, 0.81, 0.90, 1.00)]), N_BODY, "Fur")
p = K.part("Body2", (0, -0.10, BZ), "Body1")
rs = lathe2(K, p, along_y([(-0.84, 0.10, 0.74, 0.90, 1.00), (-0.78, 0.30, 0.74, 0.90, 1.00), (-0.64, 0.47, 0.74, 0.90, 1.00),
                           (-0.44, 0.56, 0.73, 0.90, 1.00), (-0.22, 0.55, 0.73, 0.88, 1.00), (-0.06, 0.51, 0.73, 0.86, 1.00),
                           (0.04, 0.48, 0.74, 0.86, 1.00), (0.12, 0.36, 0.75, 0.86, 1.00)]), N_BODY, "Fur")
p.sink = rs[-1]

# ---- head: neck sunk in the chest, round skull, full cheeks, short blunt muzzle, pink nose
p = K.part("Head", (0, 0.56, 0.92), "Body1")
rs = lathe2(K, p, along_y([(0.46, 0.12, 0.86, 1.00, 1.00), (0.56, 0.24, 0.95, 0.92, 1.00), (0.68, 0.32, 1.06, 0.86, 1.00),
                           (0.82, 0.33, 1.08, 0.85, 0.98), (0.95, 0.28, 1.05, 0.90, 0.92), (1.05, 0.20, 1.02, 0.95, 0.86),
                           (1.12, 0.13, 1.00, 0.95, 0.82), (1.16, 0.06, 0.995, 0.90, 0.80)]), N_HEAD, "Fur")
p.sink = rs[0]
nose = Vector((0, 1.155, 0.995))
lathe2(K, p, [(nose + Y * dy, Y, r, 1.15, 0.85) for dy, r in [(-0.04, 0.025), (-0.015, 0.05), (0.015, 0.05), (0.035, 0.022)]], 8, "Pink")
for sx in (1, -1):
    ax = Vector((sx, 0.25, 0.1)).normalized()
    c = Vector((sx * EYE[0], EYE[1], EYE[2]))  # sits on the skull surface (x 0.27 there) so it bulges out
    lathe2(K, p, [(c + ax * dx, ax, r, 1.0, 0.9) for dx, r in [(-0.04, 0.05), (0.0, 0.066), (0.025, 0.052), (0.042, 0.02)]], 10, "Eye")
    # muzzle pad (pale), one each side of the nose: the rabbit's split upper lip
    d = Vector((sx * 0.35, 1.0, -0.25)).normalized()
    c = Vector((sx * 0.06, 1.06, 0.94))
    lathe2(K, p, [(c + d * t, d, r, 1.0, 0.85) for t, r in [(-0.05, 0.04), (0.0, 0.07), (0.05, 0.065), (0.09, 0.03)]], 8, "Pale")

# ---- ears: long, upright, cupped (wide front-back, thin side-side at the tip), tilted slightly back
ear_dir = Vector((0.12, -0.28, 1.0)).normalized()
p = K.part("EarL", (0.11, 0.74, 1.34), "Head")
prof = [(-0.07, 0.06, 1.0, 0.55), (0.0, 0.09, 1.0, 0.45), (0.15, 0.115, 1.0, 0.36), (0.32, 0.13, 1.0, 0.32),
        (0.52, 0.125, 1.0, 0.30), (0.68, 0.10, 1.0, 0.32), (0.80, 0.065, 1.0, 0.38), (0.86, 0.03, 1.0, 0.5)]
rs = lathe2(K, p, [(p.pivot + ear_dir * t, ear_dir, r, su, sv) for t, r, su, sv in smooth_profile(prof, 2)], N_EAR, "Pink")
p.sink = rs[0]
K.mirror("EarL", "EarR", parent="Head")

# ---- front legs: short, slim, rounded pale paws
p = K.part("LegFL", (0.16, 0.38, 0.55), "Body1")
x, y = 0.16, 0.38
rs = lathe2(K, p, [(Vector((x, y, z)), DOWN, r, su, sv) for z, r, su, sv in
                   [(0.70, 0.06, 1.0, 1.0), (0.60, 0.085, 0.95, 1.1), (0.50, 0.09, 0.9, 1.12), (0.38, 0.075, 0.95, 1.05), (0.24, 0.062, 1.0, 1.0),
                    (0.12, 0.055, 1.0, 1.0), (0.06, 0.05, 1.0, 1.0)]], N_LEG, "Fur")
paw(K, p, Vector((x, y + 0.05, 0.04)), 0.19, 0.115, 0.075, "Pale")
p.sink = rs[0]
K.mirror("LegFL", "LegFR", parent="Body1")

# ---- hind legs: big round haunch bulging past the hips, angled shank, long flat pale foot
p = K.part("LegBL", (0.29, -0.38, 0.60), "Body2")
d1, d2, d3 = Vector((0.25, 0.3, -1)).normalized(), Vector((0, 0.25, -1)).normalized(), Vector((-0.05, -0.2, -1)).normalized()
keys = [(0.27, -0.40, 0.70, 0.10, 0.90), (0.31, -0.40, 0.62, 0.20, 0.85), (0.34, -0.38, 0.52, 0.25, 0.85),
        (0.35, -0.35, 0.41, 0.235, 0.88), (0.35, -0.31, 0.31, 0.17, 0.92), (0.345, -0.28, 0.22, 0.10, 1.0),
        (0.34, -0.27, 0.14, 0.075, 1.0), (0.33, -0.28, 0.08, 0.065, 1.0)]
sm = smooth_profile(keys, 2)
rings = []
for i, (x_, y_, z_, r_, su_) in enumerate(sm):
    a = Vector(sm[max(i - 1, 0)][:3]) - Vector(sm[min(i + 1, len(sm) - 1)][:3])  # local axis, pointing down the leg
    rings.append((Vector((x_, y_, z_)), a.normalized(), r_, su_, 1.0))
rs = lathe2(K, p, rings, 12, "Fur")
paw(K, p, Vector((0.33, -0.15, 0.045)), 0.48, 0.15, 0.085, "Pale")
p.sink = rs[0]
K.mirror("LegBL", "LegBR", parent="Body2")

# ---- tail: round cotton puff on the rump
p = K.part("Tail1", (0, -0.80, 0.80), "Body2")
TZ = 0.82
# a true ball (as deep along Y as it is wide), centre 0.18 behind the rump surface, neck ring sunk in the rump
TC, TR = -0.975, 0.185
ball = [(TC + TR * math.cos(math.radians(a)), TR * math.sin(math.radians(a))) for a in (32, 55, 78, 100, 122, 143, 160, 172)]
rs = lathe2(K, p, [(Vector((0, y, TZ)), Y, r, 1.0, 1.0) for y, r in [(-0.74, 0.07)] + ball], 12, "Pale")
p.sink = rs[0]

ORDER = ["Body1", "Body2", "Head", "EarL", "EarR", "LegFL", "LegFR", "LegBL", "LegBR", "Tail1"]
POSES = {
    "rest": {},
    "poseA": {"LegFL": (35, 0, 0), "LegFR": (-35, 0, 0), "LegBL": (-30, 0, 0), "LegBR": (30, 0, 0),
              "Head": (-15, 0, 25), "Body2": (0, 0, -10), "EarL": (30, 0, 0), "EarR": (-20, 0, 15),
              "Tail1": (0, 0, 25)},
    "poseB": {"LegFL": (-35, 0, 0), "LegFR": (35, 0, 0), "LegBL": (30, 0, 0), "LegBR": (-30, 0, 0),
              "Head": (20, 0, -25), "Body2": (20, 0, 0), "EarL": (-30, 15, 0), "EarR": (35, -15, 0),
              "Tail1": (20, 0, 0)},
}


def same_rig(k):
    import json
    src = os.path.join(HERE, "..", "..", "Rabbit", "rabbit_rig.json")
    if not os.path.exists(src): src = os.path.join(HERE, "original_rig.json")  # repo copy of the rig Rook animates on
    old = json.load(open(src))
    om = {q["name"]: q for q in old["parts"]}
    bad = [n for n in ORDER if n not in om or om[n]["parent"] != (k.parts[n].parent or "RabbitRig")
           or max(abs(a - b) for a, b in zip(om[n]["pivot"], k.parts[n].pivot)) > 1e-4]
    same_poses = old["posesTested"] == {a: {b: list(c) for b, c in v.items()} for a, v in POSES.items()}
    return not bad and len(om) == len(ORDER) and same_poses, \
        "same names/parents/pivots/poses as models/Rabbit/rabbit_rig.json" + (": " + ", ".join(bad) if bad else "") + ("" if same_poses else " POSES DIFFER")


def ears_up(k):
    tip = max(max(v.z for v in k.world_verts(n)) for n in ("EarL", "EarR"))
    head = max(v.z for v in k.world_verts("Head"))
    return tip - head > 0.6, "ears stand %.2f studs above the skull (tip z %.2f)" % (tip - head, tip)


VIEWS = {"side": ((7.0, 0.1, 0.9), (0, 0.1, 0.8), 3.6),
         "front": ((0, 7.0, 1.0), (0, 0, 0.9), 3.0),
         "three_quarter": ((4.2, 3.6, 2.6), (0, 0.0, 0.75), None)}
CLOSEUPS = [("poseA_closeup_head.png", "poseA", (1.8, 2.0, 1.7), (0, 0.8, 1.15)),
            ("poseA_closeup_hindlegs.png", "poseA", (2.0, -1.4, 0.7), (0.1, -0.3, 0.35))]
K.finish(ORDER, POSES, VIEWS, CLOSEUPS, ref_block_at=(0, 2.4, 0.5),
         checks=[("same rig", same_rig), ("ears up", ears_up)])
