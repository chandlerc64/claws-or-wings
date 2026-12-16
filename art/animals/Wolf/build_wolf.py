"""Wolf (tier 4, 2026-12-16): new animal on the Fox remodel kit and the Fox's rig layout.

Same part names, parents and pose set as the Fox (Body1, Body2, Head, EarL/R, LegFL/FR/BL/BR, Tail1-3) so Rook's
quadruped animations transfer; every pivot is the Fox pivot x 1.45 except Tail2/Tail3, which follow a lower tail line.
Run: blender.exe -b --factory-startup --python-exit-code 1 -P build_wolf.py   then paint_wolf.py
Wolf, not a big fox: broad heavy head with a wide skull and a blunt, deep muzzle; short rounded ears set wide; a big
neck/shoulder ruff so the front half stands taller and deeper than the hips; deep chest, tucked waist; thick forelegs
with big paws; bushy tail hanging low and nearly straight. All coordinates are written in Fox units and scaled by S.
Review rules (models/remodel/REVIEW_RULES.md) are noted where they apply.
"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from creaturekit import Creature, Y, X, DOWN, frame
from remodelkit import lathe2, smooth_profile, paw, limb_root
from mathutils import Vector


class SmoothCreature(Creature):
    """creaturekit marks every edge > 30 deg sharp, which flat-shades leg tops and tail joints (Rook review);
    a wolf has no hard creases, so every edge is shaded smooth (same as the approved Fox)."""
    def _build_scene(self, order):
        super()._build_scene(order)
        for ob in self.obj.values():
            a = ob.data.attributes.get("sharp_edge")
            if a: ob.data.attributes.remove(a)
            for pl in ob.data.polygons: pl.use_smooth = True


S = 1.45
K = SmoothCreature("Wolf", HERE, tri_budget=4800, colours={
    "Fur": (0.50, 0.46, 0.40, 1), "Pale": (0.88, 0.84, 0.75, 1), "Dark": (0.12, 0.11, 0.11, 1),
    "Eye": (0.72, 0.48, 0.10, 1)})
N_BODY, N_HEAD, N_LEG, N_TAIL = 18, 18, 12, 14


def V(x, y, z):
    return Vector((x, y, z)) * S


def along_y(keys, steps=2):
    return [(V(0, y, z), Y, r * S, su, sv) for y, r, z, su, sv in smooth_profile(keys, steps)]


# ---- torso: deep, tall chest with the back highest over the shoulders; tucked waist; lower, narrower hips
p = K.part("Body1", tuple(V(0, 0.35, 1.0)), None)
B1_KEYS = [(-0.32, 0.30, 1.02, 0.80, 1.00), (-0.18, 0.34, 1.02, 0.80, 1.06), (0.05, 0.40, 1.00, 0.82, 1.18),
                      (0.30, 0.44, 0.99, 0.84, 1.24), (0.52, 0.44, 1.04, 0.88, 1.20), (0.68, 0.39, 1.11, 0.92, 1.10),
                      (0.78, 0.27, 1.16, 0.92, 1.02), (0.85, 0.12, 1.18, 0.90, 1.00)]
lathe2(K, p, along_y(B1_KEYS), N_BODY, "Fur")
p = K.part("Body2", tuple(V(0, -0.15, 1.0)), "Body1")
B2_KEYS = [(-0.97, 0.10, 1.04, 0.90, 1.00), (-0.88, 0.25, 1.03, 0.86, 1.00), (-0.70, 0.34, 1.02, 0.86, 1.00),
                           (-0.45, 0.34, 1.03, 0.82, 0.95), (-0.20, 0.30, 1.06, 0.80, 0.86), (-0.05, 0.33, 1.04, 0.80, 0.98),
                           (0.08, 0.36, 1.01, 0.80, 1.10), (0.17, 0.30, 1.00, 0.80, 1.15)]
rs = lathe2(K, p, along_y(B2_KEYS), N_BODY, "Fur")
p.sink = rs[-1]

def underside_z(keys, x, y):
    """z (Fox units) where a vertical line at (x, y) leaves the bottom of the torso shell built from `keys`"""
    rings = smooth_profile(keys, 2)
    for a, b in zip(rings, rings[1:]):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0]); yy, r, zc, su, sv = [p + (q - p) * t for p, q in zip(a, b)]
            break
    u, v = frame(Y)
    best = None
    for k in range(1440):
        ang = 2 * math.pi * k / 1440
        q = u * math.cos(ang) * r * su + v * math.sin(ang) * r * sv
        if q.z < 0 and (best is None or abs(q.x - x) < abs(best.x - x)): best = q
    return zc + best.z


# ---- head: big neck/shoulder ruff (part of the shell, rule 3: no flaps), wide flat skull, blunt deep muzzle
p = K.part("Head", tuple(V(0, 0.70, 1.22)), "Body1")
# chest bib: the lower rings drop their centre and stretch down (sv up to 1.2) so the ruff bulges below the jaw into a
# rounded bib whose back half is sunk in Body1 - depth, not a flat pale plate
rs = lathe2(K, p, along_y([(0.46, 0.14, 1.08, 1.00, 1.00), (0.58, 0.30, 1.08, 1.05, 1.30), (0.68, 0.36, 1.13, 1.08, 1.34),
                           (0.78, 0.35, 1.29, 1.08, 1.08), (0.87, 0.31, 1.40, 1.10, 0.92), (0.95, 0.28, 1.44, 1.10, 0.90),
                           (1.03, 0.235, 1.42, 1.05, 0.93), (1.11, 0.19, 1.36, 0.98, 1.05), (1.21, 0.17, 1.32, 0.95, 1.10),
                           (1.32, 0.16, 1.30, 0.94, 1.10), (1.42, 0.145, 1.30, 0.94, 1.06), (1.48, 0.115, 1.30, 0.94, 1.00),
                           (1.515, 0.07, 1.31, 0.92, 0.95), (1.53, 0.03, 1.31, 0.90, 0.90)]), N_HEAD, "Fur")
p.sink = rs[0]
nose = V(0, 1.535, 1.33)
lathe2(K, p, [(nose + Y * dy * S, Y, r * S, 1.2, 0.85) for dy, r in [(-0.04, 0.035), (-0.015, 0.068), (0.02, 0.064), (0.04, 0.025)]], 8, "Dark")
EYE_X = 0.215
for sx in (1, -1):
    ax = Vector((sx, 0.75, 0.12)).normalized()
    c = V(sx * EYE_X, 1.05, 1.49)
    lathe2(K, p, [(c + ax * dx * S, ax, r * S, 1.0, 0.75) for dx, r in [(-0.04, 0.03), (0.0, 0.04), (0.02, 0.031), (0.032, 0.01)]], 8, "Eye")

# ---- ears: short, rounded, set wide (tilted out from the same Fox pivots)
ear_dir = Vector((0.50, -0.05, 1.0)).normalized()
p = K.part("EarL", tuple(V(0.11, 0.86, 1.58)), "Head")
rs = lathe2(K, p, [(p.pivot + ear_dir * t * S, ear_dir, r * S, 1.0, 0.50) for t, r in
                   [(-0.08, 0.06), (0.0, 0.135), (0.09, 0.15), (0.18, 0.125), (0.25, 0.08), (0.30, 0.02)]], 12, "Fur")
p.sink = rs[0]
K.mirror("EarL", "EarR", parent="Head")

# ---- front legs: ~25% thicker than before, heavy forelegs and big paws.
# Rules 4+6 via remodelkit.limb_root: the leg starts 0.16 studs inside the chest at its exit point, swells to 1.25x
# just inside the surface and eases back out, so it fillets into the body (no plate, no notch at a 30 deg swing).
p = K.part("LegFL", tuple(V(0.17, 0.50, 0.80)), "Body1")
x, y = 0.135, 0.50   # leg axis under the chest, inside the 0.17 pivot, so its outer side meets the curved underside
FL_EXIT = underside_z(B1_KEYS, x, y)     # measured on the chest shell, not guessed
# exit raised 0.10 above the measured underside: the 1.25x flare then sits fully inside the narrow chest bottom
# (no shelf/boot rim from the front); the outside part eases 1.15r -> r right at the surface
root = limb_root(V(x, y, FL_EXIT + 0.10), DOWN, 0.13 * S, flare=1.25, inside=0.16)
rs = lathe2(K, p, root + [(V(x, y, z), DOWN, r * S, 1.0, 1.0) for z, r in
                          [(0.30, 0.106), (0.16, 0.10), (0.08, 0.10), (0.055, 0.094)]], N_LEG, "Fur")
paw(K, p, V(x, y + 0.06, 0.055), 0.30 * S, 0.21 * S, 0.115 * S, "Dark")
p.sink = rs[0]
K.mirror("LegFL", "LegFR", parent="Body1")

# ---- hind legs: rules 4+7 via limb_root on the thigh axis (exit where it leaves the hips), then hock and shin
p = K.part("LegBL", tuple(V(0.18, -0.60, 0.84)), "Body2")
d1, d2, d3 = Vector((0.15, 0.2, -1)).normalized(), Vector((0, -0.1, -1)).normalized(), Vector((0, -0.3, -1)).normalized()
BL_EXIT = underside_z(B2_KEYS, 0.15, -0.61)
print('leg exits (Fox units): front z %.3f, hind z %.3f' % (FL_EXIT, BL_EXIT))
root = limb_root(V(0.15, -0.61, BL_EXIT + 0.08), d1, 0.145 * S, flare=1.25, inside=0.16)
rs = lathe2(K, p, root + [(V(0.215, -0.55, 0.46), d2, 0.11 * S, 1.0, 1.0), (V(0.22, -0.59, 0.34), d3, 0.098 * S, 1.0, 1.0),
                          (V(0.22, -0.63, 0.22), d3, 0.089 * S, 1.0, 1.0), (V(0.22, -0.65, 0.10), d3, 0.085 * S, 1.0, 1.0),
                          (V(0.22, -0.66, 0.06), d3, 0.08 * S, 1.0, 1.0)], N_LEG, "Fur")
paw(K, p, V(0.22, -0.62, 0.055), 0.29 * S, 0.20 * S, 0.11 * S, "Dark")
p.sink = rs[0]
K.mirror("LegBL", "LegBR", parent="Body2")

# ---- tail: thick and bushy, hanging low and nearly straight (dark tip painted over the cap)
P0 = V(0, -0.86, 1.06)
D = Vector((0, -1, -0.95)).normalized()
R = [(0.0, 0.10), (0.12, 0.18), (0.30, 0.245), (0.52, 0.27), (0.75, 0.26), (0.84, 0.235), (0.91, 0.195), (0.97, 0.15),
     (1.02, 0.10), (1.06, 0.058), (1.085, 0.026), (1.10, 0.01)]
TAIL_END = 1.10   # the dome ends at 1.045 + rad(1.045)


def rad(s):
    for (s0, r0), (s1, r1) in zip(R, R[1:]):
        if s0 <= s <= s1:
            return r0 + (r1 - r0) * (s - s0) / (s1 - s0)
    return R[-1][1]


# Rules 1+5 (the Fox's approved ball joints): the child starts 0.10 back inside the parent and reaches full radius
# at its pivot; the parent ends in a dome of 0.99x the tail there, centred on that pivot, smooth-shaded so the joint
# reads as one curve. Rule 2: the tip rounds off over several rings into a point-sized cap.
SEG = [("Tail1", "Body2", 0.0, 0.37), ("Tail2", "Tail1", 0.37, 0.74), ("Tail3", "Tail2", 0.74, TAIL_END)]
for i, (name, parent, s0, s1) in enumerate(SEG):
    p = K.part(name, tuple(P0 + D * s0 * S), parent)
    if i == 0:
        ss = [(0.0, 0.10), (0.15, 0.20), (0.28, 0.24)]
    else:
        ss = [(s0 - 0.10, 0.45 * rad(s0)), (s0 - 0.05, 0.80 * rad(s0)), (s0, rad(s0)), (s0 + 0.12, rad(s0 + 0.12))]
    if s1 >= TAIL_END:
        # soft point: the radius falls gradually over the last ~40% (Fox tip rings 1.04/1.10/1.15/1.19, scaled)
        # taper to s 1.045, then a round dome (radius = the tail there) so the end-on silhouette is a smooth dome
        # with no notch; s strictly increasing and r strictly decreasing -> no self-intersecting tip rings
        ss += [(t, rad(t)) for t in (0.91, 0.97, 1.02, 1.045)]
        rd = rad(1.045)
        ss += [(1.045 + rd * math.sin(math.radians(a)), rd * math.cos(math.radians(a))) for a in (25, 45, 62, 76, 86)]
    else:
        r0 = 0.99 * rad(s1)   # the Fox recipe: dome = the child's opening, smooth-shaded
        ss += [(s1 + r0 * math.sin(math.radians(a)), r0 * math.cos(math.radians(a))) for a in (0, 45, 80)]
    rs = lathe2(K, p, [(P0 + D * s * S, D, r * S, 1.0, 1.0) for s, r in ss], N_TAIL, "Fur")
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


def head_low(k, pose):
    k._apply(ORDER, pose)
    z = min(v.z for v in k.world_verts("Head"))
    k._apply(ORDER, {})
    return z


def nose_reach(k):
    z = head_low(k, POSES["eat"])
    # Rook's eat animation sets the real angle; report the head's lowest point over head pitches. Body1 is the rig
    # root, so pitching it tips the whole animal (legs too) and is no way to lower the head.
    zs = ", ".join("%d deg %.2f" % (a, head_low(k, dict(POSES["eat"], Head=(-a, 0, 0)))) for a in (40, 55, 70, 90))
    return True, "eat pose (Head -40): lowest point of the head %.2f studs; by head pitch: %s" % (z, zs)


def tail_up(k):
    def tip():
        vs, vp = k.world_verts("Tail3"), k.world_verts("Tail2")
        c = sum(vp, Vector()) / len(vp)          # tip = the Tail3 vertex farthest from the Tail2 centre
        return max(vs, key=lambda v: (v - c).length)
    k._apply(ORDER, POSES["tailUp"]); up = tip()
    k._apply(ORDER, {}); rest = tip()
    return up.z > rest.z, "tailUp: tail tip z %.2f (rest %.2f)" % (up.z, rest.z)


def same_layout(k):
    src = os.path.join(HERE, "..", "..", "Fox", "fox_rig.json")
    if not os.path.exists(src): src = os.path.join(HERE, "fox_rig_layout.json")
    old = json.load(open(src))
    om = {q["name"]: q["parent"].replace("FoxRig", "WolfRig") for q in old["parts"]}
    bad = [n for n in ORDER if om.get(n) != (k.parts[n].parent or "WolfRig")]
    return not bad and len(om) == len(ORDER), "same part names/parents as the Fox rig" + (": " + ", ".join(bad) if bad else "")


def front_taller(k):
    top = lambda n: max(v.z for v in k.world_verts(n))
    sh, hp = top("Body1"), top("Body2")
    return sh > hp, "shoulder top z %.2f vs hip top z %.2f" % (sh, hp)


VIEWS = {"side": ((13.0, -0.4, 1.6), (0, -0.4, 1.4), 7.0),
         "front": ((0, 13.0, 1.5), (0, 0, 1.4), 4.4),
         "three_quarter": ((8.0, 7.0, 5.0), (0, -0.3, 1.3), None)}
CLOSEUPS = [("poseB_closeup_tail.png", "poseB", (3.5, -3.8, 2.9), (0, -1.9, 1.0)),
            ("poseA_closeup_head.png", "poseA", (2.9, 4.0, 2.9), (0, 1.45, 1.9))]
K.finish(ORDER, POSES, VIEWS, CLOSEUPS, ref_block_at=(-3.4, 3.4, 0.5),
         checks=[("same layout", same_layout), ("nose reach", nose_reach), ("tail up", tail_up), ("front taller", front_taller)])
