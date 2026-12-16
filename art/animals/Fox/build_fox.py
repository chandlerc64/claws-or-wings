"""Fox remodel (2026-12-16): same rig as models/Fox (part names, parents, pivots, poses), much higher-detail shells.

Run: blender.exe -b --factory-startup --python-exit-code 1 -P build_fox.py   then paint_fox.py
What changed against the first Fox: 20-sided torso/head with per-ring shape (deep chest, tucked waist), Catmull-Rom
profiles (round silhouette, no steps), a cheek ruff, bigger triangular ears, slimmer legs with elbow/thigh/hock shape and
rounded paws (were boxes), a longer, fuller tail with a white tip painted (not a white third).
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from creaturekit import Creature, Y, X, DOWN
from remodelkit import lathe2, smooth_profile, paw, limb_root
from mathutils import Vector

class SmoothCreature(Creature):
    """creaturekit marks every edge > 30 deg sharp, which flat-shades leg tops and tail joints (Rook review 3);
    a fox has no hard creases, so every edge is shaded smooth."""
    def _build_scene(self, order):
        super()._build_scene(order)
        for ob in self.obj.values():
            a = ob.data.attributes.get("sharp_edge")
            if a: ob.data.attributes.remove(a)
            for pl in ob.data.polygons: pl.use_smooth = True


K = SmoothCreature("Fox", HERE, tri_budget=4600, colours={
    "Fur": (0.85, 0.42, 0.15, 1), "Pale": (0.93, 0.89, 0.83, 1), "Dark": (0.14, 0.10, 0.08, 1),
    "Eye": (0.03, 0.03, 0.04, 1)})
N_BODY, N_HEAD, N_LEG, N_TAIL = 20, 20, 10, 14


def along_y(keys, steps=2):
    return [(Vector((0, y, z)), Y, r, su, sv) for y, r, z, su, sv in smooth_profile(keys, steps)]


# ---- torso: chest (Body1) and hips (Body2) on one shared profile; each tapers only inside the other
p = K.part("Body1", (0, 0.35, 1.0), None)
lathe2(K, p, along_y([(-0.32, 0.30, 1.00, 0.80, 1.00), (-0.18, 0.35, 1.00, 0.82, 1.00), (0.05, 0.38, 0.98, 0.85, 1.02),
                      (0.30, 0.41, 0.96, 0.86, 1.05), (0.52, 0.39, 0.98, 0.84, 1.04), (0.68, 0.31, 1.03, 0.82, 1.00),
                      (0.78, 0.20, 1.08, 0.85, 1.00), (0.83, 0.10, 1.10, 0.90, 1.00)]), N_BODY, "Fur")
p = K.part("Body2", (0, -0.15, 1.0), "Body1")
rs = lathe2(K, p, along_y([(-0.97, 0.10, 1.05, 0.90, 1.00), (-0.88, 0.26, 1.03, 0.86, 1.00), (-0.70, 0.37, 1.01, 0.86, 1.00),
                           (-0.45, 0.39, 1.00, 0.84, 0.98), (-0.20, 0.355, 1.02, 0.80, 0.92), (-0.05, 0.35, 1.02, 0.80, 0.93),
                           (0.08, 0.33, 1.01, 0.80, 0.95), (0.17, 0.25, 1.00, 0.80, 1.00)]), N_BODY, "Fur")
p.sink = rs[-1]

# ---- head: neck sunk in the chest, wide cheeks, brow, long narrow muzzle, black nose
p = K.part("Head", (0, 0.70, 1.22), "Body1")
rs = lathe2(K, p, along_y([(0.60, 0.12, 1.13, 1.00, 1.00), (0.70, 0.22, 1.27, 1.05, 1.00), (0.80, 0.28, 1.36, 1.15, 0.95),
                           (0.90, 0.29, 1.40, 1.18, 0.92), (0.99, 0.25, 1.41, 1.05, 0.95), (1.08, 0.17, 1.35, 0.95, 0.92),
                           (1.18, 0.12, 1.30, 0.85, 0.85), (1.28, 0.08, 1.27, 0.80, 0.80), (1.36, 0.05, 1.25, 0.80, 0.80),
                           (1.41, 0.025, 1.245, 0.80, 0.80)]), N_HEAD, "Fur")
p.sink = rs[0]
nose = Vector((0, 1.405, 1.245))
lathe2(K, p, [(nose + Y * dy, Y, r, 1.1, 0.9) for dy, r in [(-0.03, 0.022), (-0.01, 0.042), (0.02, 0.040), (0.036, 0.016)]], 8, "Dark")
for sx in (1, -1):
    ax = Vector((sx, 0.5, 0.15)).normalized()
    c = Vector((sx * 0.19, 1.02, 1.52))
    lathe2(K, p, [(c + ax * dx, ax, r, 1.0, 0.8) for dx, r in [(-0.04, 0.034), (0.0, 0.046), (0.022, 0.036), (0.036, 0.012)]], 8, "Eye")
    # cheek ruff: a thick tuft swept back along the jaw, rooted inside the cheek (round section, no flat flap)
    d = Vector((sx * 0.30, -0.88, -0.30)).normalized()
    c = Vector((sx * 0.15, 0.90, 1.28))
    lathe2(K, p, [(c + d * t, d, r, 1.0, 0.85) for t, r in
                  [(-0.08, 0.05), (-0.02, 0.095), (0.06, 0.105), (0.15, 0.075), (0.23, 0.014)]], 8, "Pale")

# ---- ears: big, triangular, thin front-to-back
ear_dir = Vector((0.25, -0.1, 1.0)).normalized()
p = K.part("EarL", (0.11, 0.86, 1.58), "Head")
rs = lathe2(K, p, [(p.pivot + ear_dir * t, ear_dir, r, 1.0, 0.38) for t, r in
                   [(-0.06, 0.06), (0.0, 0.12), (0.10, 0.135), (0.22, 0.11), (0.33, 0.065), (0.42, 0.02)]], 12, "Fur")
p.sink = rs[0]
K.mirror("EarL", "EarR", parent="Head")

# ---- front legs: shoulder, elbow, slim foreleg, rounded paw
p = K.part("LegFL", (0.17, 0.50, 0.80), "Body1")
x, y = 0.17, 0.50
rs = lathe2(K, p, [(Vector((x, y, z)), DOWN, r, su, sv) for z, r, su, sv in
                   [(0.95, 0.045, 1.0, 1.0), (0.89, 0.07, 0.95, 1.05), (0.82, 0.095, 0.9, 1.12), (0.775, 0.104, 0.9, 1.12), (0.72, 0.11, 0.9, 1.12), (0.58, 0.085, 0.9, 1.0), (0.44, 0.066, 1.0, 1.0),
                    (0.30, 0.058, 1.0, 1.0), (0.16, 0.052, 1.0, 1.0), (0.08, 0.055, 1.0, 1.0), (0.055, 0.05, 1.0, 1.0)]], N_LEG, "Fur")
paw(K, p, Vector((x, y + 0.05, 0.045)), 0.21, 0.12, 0.085, "Dark")
p.sink = rs[0]
K.mirror("LegFL", "LegFR", parent="Body1")

# ---- hind legs: full thigh past the hips, hock angled back, rounded paw
p = K.part("LegBL", (0.18, -0.60, 0.84), "Body2")
d1, d2, d3 = Vector((0.15, 0.2, -1)).normalized(), Vector((0, -0.1, -1)).normalized(), Vector((0, -0.3, -1)).normalized()
rs = lathe2(K, p, [*limb_root(Vector((0.20, -0.59, 0.70)), d1, 0.12, flare=1.40, inside=0.20, su=0.88, sv=1.06),
                   (Vector((0.23, -0.53, 0.50)), d2, 0.10, 0.9, 1.0),
                   (Vector((0.22, -0.58, 0.36)), d3, 0.07, 1.0, 1.0), (Vector((0.22, -0.63, 0.22)), d3, 0.058, 1.0, 1.0),
                   (Vector((0.22, -0.65, 0.10)), d3, 0.052, 1.0, 1.0), (Vector((0.22, -0.66, 0.06)), d3, 0.05, 1.0, 1.0)], N_LEG, "Fur")
paw(K, p, Vector((0.22, -0.62, 0.045)), 0.21, 0.12, 0.085, "Dark")
p.sink = rs[0]
K.mirror("LegBL", "LegBR", parent="Body2")

# ---- tail: fuller and longer chain, same pivots (0, 0.40, 0.80 along the tail line)
P0 = Vector((0, -0.86, 1.06))
D = Vector((0, -1, -0.3)).normalized()
R = [(0.0, 0.08), (0.12, 0.17), (0.30, 0.25), (0.52, 0.28), (0.75, 0.26), (0.95, 0.19), (1.10, 0.10), (1.20, 0.03)]
TAIL_END = 1.20


def rad(s):
    for (s0, r0), (s1, r1) in zip(R, R[1:]):
        if s0 <= s <= s1:
            return r0 + (r1 - r0) * (s - s0) / (s1 - s0)
    return R[-1][1]


SEG = [("Tail1", "Body2", 0.0, 0.40), ("Tail2", "Tail1", 0.40, 0.80), ("Tail3", "Tail2", 0.80, TAIL_END)]
for i, (name, parent, s0, s1) in enumerate(SEG):
    p = K.part(name, P0 + D * s0, parent)
    # ball joints (Rook's review): each segment ENDS in a dome centred on the next pivot (radius 0.97x the tail there),
    # so whatever way the child turns about that pivot, the dome fills the joint; the child starts at full radius
    # right at the pivot and its front shrinks away inside the dome. Round section (sv 1) so the dome stays round.
    if i == 0:
        ss = [(0.0, 0.08), (0.15, 0.18), (0.30, 0.25)]
    else:
        ss = [(s0 - 0.10, 0.45 * rad(s0)), (s0 - 0.05, 0.80 * rad(s0)), (s0, 0.955 * rad(s0)), (s0 + 0.12, rad(s0 + 0.12))]  # rim just inside the 0.99 dome -> no raised lip when bent
    if s1 >= TAIL_END:
        # tip: rounded off over several rings into a point-sized cap (no visible end ring)
        ss += [(1.04, rad(1.04)), (1.10, 0.095), (1.15, 0.06), (1.19, 0.018)]
    else:
        r0 = 0.99 * rad(s1)  # dome = the child's opening (Rook review 3), smooth-shaded so the joint reads as one curve
        ss += [(s1 + r0 * math.sin(math.radians(a)), r0 * math.cos(math.radians(a))) for a in (0, 45, 80)]
    rs = lathe2(K, p, [(P0 + D * s, D, r, 1.0, 1.0) for s, r in ss], N_TAIL, "Fur")
    p.sink = rs[0]

ORDER = ["Body1", "Body2", "Head", "EarL", "EarR", "LegFL", "LegFR", "LegBL", "LegBR", "Tail1", "Tail2", "Tail3"]
POSES = {
    "rest": {},
    "poseA": {"LegFL": (30, 0, 0), "LegFR": (-30, 0, 0), "LegBL": (-30, 0, 0), "LegBR": (30, 0, 0),
              "Head": (-15, 0, 25), "Body2": (0, 0, -10), "EarL": (20, 0, 0), "EarR": (-20, 0, 15),
              "Tail1": (0, 0, 25), "Tail2": (0, 0, 25), "Tail3": (0, 0, 25)},
    "poseB": {"LegFL": (-30, 0, 0), "LegFR": (30, 0, 0), "LegBL": (30, 0, 0), "LegBR": (-30, 0, 0),
              "Head": (20, 0, -25), "Body2": (12, 0, 0), "EarL": (-20, 15, 0), "EarR": (25, -15, 0),
              "Tail1": (25, 0, -15), "Tail2": (25, 0, -15), "Tail3": (25, 0, -15)},
    "eat": {"Head": (-40, 0, 0), "EarL": (-20, 0, 0), "EarR": (-20, 0, 0), "Tail1": (10, 0, 0), "Tail2": (10, 0, 0)},
    "eatTurn": {"Head": (-40, 0, 20), "Body2": (6, 0, 0)},
    "tailUp": {"Tail1": (-15, 0, 0), "Tail2": (-15, 0, 0), "Tail3": (-15, 0, 0), "Body2": (12, 0, 0),
               "LegFL": (30, 0, 0), "LegFR": (-30, 0, 0), "LegBL": (-30, 0, 0), "LegBR": (30, 0, 0)},
    "tailUpSwish": {"Tail1": (-15, 0, 20), "Tail2": (-15, 0, 20), "Tail3": (-15, 0, 20)},
}


def nose_reach(k):
    k._apply(ORDER, POSES["eat"])
    z = min(v.z for v in k.world_verts("Head"))
    k._apply(ORDER, {})
    return True, "eat pose: lowest point of the head %.2f studs above ground" % z


def tail_up(k):
    k._apply(ORDER, POSES["tailUp"])
    tip = max(k.world_verts("Tail3"), key=lambda v: -v.y)
    k._apply(ORDER, {})
    rest = max(k.world_verts("Tail3"), key=lambda v: -v.y)
    return tip.z > rest.z, "tailUp: tail tip z %.2f (rest %.2f)" % (tip.z, rest.z)


def same_rig(k):
    import json
    src = os.path.join(HERE, "..", "..", "Fox", "fox_rig.json")
    if not os.path.exists(src): src = os.path.join(HERE, "original_rig.json")  # repo copy of the rig Rook animates on
    old = json.load(open(src))
    om = {q["name"]: q for q in old["parts"]}
    bad = [n for n in ORDER if n not in om or om[n]["parent"] != (k.parts[n].parent or "FoxRig")
           or max(abs(a - b) for a, b in zip(om[n]["pivot"], k.parts[n].pivot)) > 1e-4]
    return not bad and len(om) == len(ORDER), "same names/parents/pivots as models/Fox/fox_rig.json" + (": " + ", ".join(bad) if bad else "")


VIEWS = {"side": ((9.0, -0.3, 1.1), (0, -0.3, 1.0), 4.8),
         "front": ((0, 9.0, 1.0), (0, 0, 0.95), 3.0),
         "three_quarter": ((5.5, 4.8, 3.4), (0, -0.2, 0.9), None)}
CLOSEUPS = [("poseB_closeup_tail.png", "poseB", (2.4, -2.6, 2.0), (0, -1.3, 0.9)),
            ("poseA_closeup_head.png", "poseA", (2.0, 2.8, 2.0), (0, 1.0, 1.35))]
K.finish(ORDER, POSES, VIEWS, CLOSEUPS, ref_block_at=(-2.4, 2.4, 0.5),
         checks=[("same rig", same_rig), ("nose reach", nose_reach), ("tail up", tail_up)])
