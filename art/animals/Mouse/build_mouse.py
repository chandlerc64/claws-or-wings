"""Mouse remodel (2026-12-16): same rig as models/Mouse (part names, parents, pivots, poses), much higher-detail shells.

Run: blender.exe -b --factory-startup --python-exit-code 1 -P build_mouse.py   then paint_mouse.py
What changed against the first Mouse: 20-sided pear-shaped torso on one Catmull-Rom profile (round hips, arched back),
a tear-drop head with a pointed muzzle, big round cupped ears with a rolled rim (were flat discs), large domed eyes,
modelled whiskers, slim front legs with pink hand paws, haunches with long flat hind feet, a smooth tail that curls up.

Rook's review rules (models/remodel/REVIEW_RULES.md), built in:
 1 chained tail: ball joints. Each tail segment ends in a half-ball of radius r centred ON the next pivot, and the child
   starts with radius r at that same pivot (its front ring = the parent's back ring), its root ball sunk back inside the
   parent. A ball turned about its own centre stays the same ball, so a bend cannot open a gap or show a step. Sink depth
   is 0.5 r (not 0.08 studs): the mouse tail is only 0.02-0.05 thick and a deeper ring would swing out at 30 degrees.
 2 end caps: every visible end (rump, nose, eyes, paws, tail tip) closes as a dome (rings on a sphere down to 10% radius),
   so the cap meets the wall at < 30 degrees (no sharp edge, no grey ring) and normals are recalculated outward.
 3 no flat flaps: the ears are 0.04-0.05 thick, rimmed with a rolled lip (7 rings round the rim) and cupped.
 4 leg tops: every leg's top ring sits inside the body shell; ring radii change gradually so shading stays smooth.
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from creaturekit import Creature, Y, DOWN
from remodelkit import lathe2, smooth_profile, limb_root
from mathutils import Vector

class SmoothCreature(Creature):
    """creaturekit marks every edge > 30 degrees sharp; on a 10-sided leg or tail that flat-shades every facet (the
    faceted look Rook flagged, rules 2/4). A mouse has no hard creases, so every edge is shaded smooth here."""
    def _build_scene(self, order):
        super()._build_scene(order)
        for ob in self.obj.values():
            me = ob.data
            a = me.attributes.get("sharp_edge")
            if a: me.attributes.remove(a)
            for pl in me.polygons: pl.use_smooth = True


K = SmoothCreature("Mouse", HERE, tri_budget=4600, colours={
    "Fur": (0.42, 0.36, 0.32, 1), "Pink": (0.86, 0.58, 0.58, 1), "Ear": (0.86, 0.55, 0.56, 1),
    "Tail": (0.78, 0.58, 0.56, 1), "Eye": (0.03, 0.03, 0.04, 1), "Whisk": (0.85, 0.84, 0.82, 1)})
N_BODY, N_HEAD, N_LEG, N_TAIL = 16, 16, 12, 8
DOME = (0.45, 0.75, 0.92, 0.985)          # rule 2: dome ring positions (fraction of the dome depth)


def dome(c, d, r, su, sv, depth, sign=1, rmin=0.0045, ts=DOME):
    """rings closing an end as a half-ellipsoid: from (c, r) out to c + sign*d*depth"""
    return [(c + d * (sign * depth * t), d, max(r * math.sqrt(1 - t * t), rmin), su, sv) for t in ts]


def along_y(keys, steps=2):
    return [(Vector((0, y, z)), Y, r, su, sv) for y, r, z, su, sv in smooth_profile(keys, steps)]


ELL = (-0.97, -0.85, -0.55, -0.1, 0.35, 0.7, 0.9, 0.985)
HALF = (-0.9, -0.4, 0.1, 0.5, 0.8, 0.95, 0.99)          # eyes / nose: the back half is buried in the head, so fewer rings


def ellipsoid(K, p, centre, d, length, width, height, mat, n=8, fat=0.0, ts=ELL):
    """rule 2 paw / nose / eye: an ellipsoid along d with domed ends (no flat cap); fat > 0 makes the front fuller"""
    rings = [(centre + d * (t * length / 2), d, max(width / 2 * math.sqrt(1 - t * t) * (1 + fat * t), 0.0045), 1.0, height / width)
             for t in ts]
    return lathe2(K, p, rings, n, mat)


# ---- torso (waist fix, Rook's Mouse review): ONE master profile for both halves. Through the overlap round the waist
#      pivot (y -0.04..0.04) Body1 follows it at full radius and Body2 at 99%, so they meet with the same radius and
#      near-identical normals; each then tapers away only inside the other (Body1 backwards, Body2 forwards).
MASTER = smooth_profile([(-0.62, 0.17, 0.42, 0.92, 1.00), (-0.52, 0.29, 0.43, 0.94, 1.00), (-0.36, 0.35, 0.44, 0.94, 0.99),
                         (-0.16, 0.345, 0.44, 0.92, 0.98), (0.02, 0.33, 0.43, 0.90, 0.98), (0.22, 0.30, 0.42, 0.90, 0.97),
                         (0.36, 0.265, 0.43, 0.90, 0.97), (0.48, 0.20, 0.45, 0.92, 0.97), (0.57, 0.10, 0.47, 0.95, 1.00)], 8)


def master(y, scale=1.0):
    """(centre, axis, r, su, sv) of the master torso profile at y (linear between dense Catmull-Rom samples)"""
    for a, b in zip(MASTER, MASTER[1:]):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            v = [p + (q - p) * t for p, q in zip(a, b)]
            return (Vector((0, y, v[2])), Y, v[1] * scale, v[3], v[4])
    raise ValueError(y)


def taper(y, f, scale=1.0):
    c, d, r, su, sv = master(y, scale)
    return (c, d, r * f, su, sv)


p = K.part("Body1", (0, 0.25, 0.42), None)
# Body1's back taper is very gentle where Body2 (99%) crosses it (~y -0.09: slope ~7 degrees), so the hand-over line
# has matching radius AND near-matching normals; the steep part of the taper is hidden inside Body2.
# rings every 0.05 studs along the visible length (Rook: no shading bands); front end beyond y 0.45 is inside the head
lathe2(K, p, [taper(-0.22, 0.60), taper(-0.18, 0.85), taper(-0.13, 0.96), taper(-0.085, 0.993)]
       + [master(y) for y in (-0.04, 0.01, 0.06, 0.11, 0.16, 0.21, 0.26, 0.31, 0.36, 0.41, 0.48, 0.57)], N_BODY, "Fur")
p = K.part("Body2", (0, -0.05, 0.42), "Body1")
c0, d0, r0, su0, sv0 = master(-0.62, 0.99)
rs = lathe2(K, p, list(reversed(dome(c0, d0, r0, su0, sv0, 0.075, sign=-1)))                  # round rump
            + [master(y, 0.99) for y in (-0.62, -0.57, -0.52, -0.47, -0.42, -0.37, -0.32, -0.27, -0.22, -0.17, -0.12, -0.07, 0.04)]
            + [taper(0.10, 0.90, 0.99), taper(0.18, 0.50, 0.99)], N_BODY, "Fur")
p.sink = rs[-1]

# ---- head: tear-drop, round cranium, pointed muzzle, pink nose, big eyes, round cupped ears, whiskers
p = K.part("Head", (0, 0.55, 0.50), "Body1")
rs = lathe2(K, p, along_y([(0.36, 0.10, 0.46, 1.0, 1.0), (0.44, 0.19, 0.50, 1.0, 1.0), (0.54, 0.235, 0.52, 1.05, 0.97),
                           (0.64, 0.235, 0.52, 1.05, 0.95), (0.74, 0.20, 0.505, 1.0, 0.92), (0.84, 0.14, 0.47, 0.95, 0.90),
                           (0.93, 0.08, 0.44, 0.90, 0.88), (0.975, 0.045, 0.428, 0.90, 0.85)]), N_HEAD, "Fur")
p.sink = rs[0]
NOSE = Vector((0, 0.985, 0.425))
ellipsoid(K, p, NOSE, Y, 0.085, 0.085, 0.07, "Pink", ts=HALF)
EYE_C = (0.168, 0.73, 0.565)
EAR_C = (0.165, 0.60, 0.78)
EAR_N = (0.45, 0.85, 0.12)
EAR_R, RIM = 0.15, 0.022
for sx in (1, -1):
    ax = Vector((sx, 0.35, 0.10)).normalized()
    ellipsoid(K, p, Vector((sx * EYE_C[0], EYE_C[1], EYE_C[2])), ax, 0.10, 0.10, 0.09, "Eye", n=10, ts=HALF)
    # ear (rule 3): back dome -> rolled rim (5 rings, 45 degree steps, smooth shaded) -> dished front, 0.044 thick at the rim
    n = Vector((sx * EAR_N[0], EAR_N[1], EAR_N[2])).normalized()
    c = Vector((sx * EAR_C[0], EAR_C[1], EAR_C[2]))
    ring = [(-0.026, 0.035), (-0.028, 0.09)]
    ring += [(RIM * math.sin(math.radians(a)) - 0.004, EAR_R + RIM * math.cos(math.radians(a))) for a in range(-90, 91, 45)]
    ring += [(0.012, 0.125), (0.0, 0.085), (-0.010, 0.04)]
    lathe2(K, p, [(c + n * t, n, r, 1.0, 1.06) for t, r in ring], 14, "Ear")
    # whiskers: three thin tapering strands fanning out from the muzzle pad
    for k, (dz, dy) in enumerate([(0.10, 0.10), (0.0, 0.0), (-0.10, -0.06)]):
        root = Vector((sx * 0.05, 0.90, 0.447 + 0.012 * (1 - k)))
        d = Vector((sx * 1.0, -0.30 + dy, dz)).normalized()
        lathe2(K, p, [(root - d * 0.02, d, 0.0055, 1, 1), (root + d * 0.14, d, 0.0048, 1, 1), (root + d * 0.30, d, 0.0041, 1, 1)],
               4, "Whisk")

def exit_point(x, y, scale=1.0):
    """where a vertical line at (x, y) leaves the underside of the master torso at rest"""
    c, d, r, su, sv = master(y, scale)
    hw, hh = r * su, r * sv
    return Vector((x, y, c.z - hh * math.sqrt(max(0.0, 1 - (x / hw) ** 2))))


# ---- legs (Rook's Mouse review): 12 sides, smooth shaded; each top is kit.limb_root, which starts 0.16 deep inside the
#      body (sealed sink ring), swells just under the surface and eases out to the leg radius, so the leg FILLETS into
#      the body instead of meeting it with a cut. Feet are domed pads with height (not discs); hind feet are longer.
p = K.part("LegFL", (0.13, 0.37, 0.30), "Body1")
e = exit_point(0.13, 0.37)
rs = lathe2(K, p, limb_root(e, DOWN, 0.045) + [(Vector((0.13, 0.37, z)), DOWN, r, 1, 1) for z, r in
                                                [(0.12, 0.042), (0.085, 0.039), (0.055, 0.037)]], N_LEG, "Fur")
ellipsoid(K, p, Vector((0.13, 0.395, 0.034)), Y, 0.14, 0.095, 0.068, "Pink", fat=0.12)
p.sink = rs[0]
K.mirror("LegFL", "LegFR", parent="Body1")

p = K.part("LegBL", (0.17, -0.30, 0.30), "Body2")
e = exit_point(0.24, -0.31, 0.99)
a = Vector((-0.05, 0.12, -1)).normalized()
root = limb_root(e, a, 0.06, flare=1.7)                     # wide flare = the mouse's haunch
low = e + a * ((e.z - 0.06) / -a.z)
rs = lathe2(K, p, root + [(e + (low - e) * 0.55, a, 0.050, 1, 1), (low, a, 0.042, 1, 1)], N_LEG, "Fur")
ellipsoid(K, p, Vector((low.x, low.y + 0.07, 0.034)), Y, 0.28, 0.095, 0.068, "Pink", fat=0.15)
p.sink = rs[0]
K.mirror("LegBL", "LegBR", parent="Body2")

# ---- tail (rule 1): same pivots, ball joints at every pivot, smooth taper, last segment curls up to a domed tip
PIV = [Vector((0, -0.62, 0.40)), Vector((0, -0.97, 0.36)), Vector((0, -1.32, 0.30)), Vector((0, -1.67, 0.22)), Vector((0, -2.02, 0.14))]
TR = [0.055, 0.043, 0.032, 0.023, 0.015]
for k in range(4):
    name = "Tail%d" % (k + 1)
    a, b = PIV[k], PIV[k + 1]
    d = (b - a).normalized()
    p = K.part(name, tuple(a), "Body2" if k == 0 else "Tail%d" % k)
    r0, r1 = TR[k], TR[k + 1]
    if k == 0:   # root deep in the rump
        rings = [(a - d * 0.10, d, r0 * 0.9, 1, 1), (a - d * 0.03, d, r0 * 1.05, 1, 1), (a + d * 0.03, d, r0, 1, 1)]
    else:        # root half-ball inside the parent's end ball (same centre, slightly smaller), front ring = parent radius
        rb = 0.96 * r0
        rings = [(a - d * (0.55 * rb), d, 0.80 * rb, 1, 1), (a - d * (0.25 * rb), d, 0.97 * rb, 1, 1), (a, d, r0, 1, 1)]
    for f in (0.25, 0.5, 0.75):
        rings.append((a + (b - a) * f, d, r0 + (r1 - r0) * f, 1, 1))
    rings.append((b, d, r1, 1, 1))
    if k < 3:    # end half-ball centred on the next pivot (hidden in the child's tube at rest, rounds the bend when posed)
        rings += dome(b, d, r1, 1, 1, r1, ts=(0.55, 0.85, 0.98))   # hidden in the child at rest
    else:        # curl: the tip bends up 80 degrees over 0.26 studs, then a domed tip
        phi0 = math.atan2(d.z, -d.y)
        pos, steps = b.copy(), 4
        for i in range(1, steps + 1):
            phi = phi0 + math.radians(80) * i / steps
            dd = Vector((0, -math.cos(phi), math.sin(phi)))
            pos = pos + dd * (0.26 / steps)
            rings.append((pos.copy(), dd, r1 * (1 - 0.45 * i / steps), 1, 1))
        rings += dome(pos, dd, r1 * 0.55, 1, 1, r1 * 0.55)
    rs = lathe2(K, p, rings, N_TAIL, "Tail")
    p.sink = rs[0]

ORDER = ["Body1", "Body2", "Head", "LegFL", "LegFR", "LegBL", "LegBR", "Tail1", "Tail2", "Tail3", "Tail4"]
POSES = {
    "rest": {},
    "poseA": {"LegFL": (35, 0, 0), "LegFR": (-35, 0, 0), "LegBL": (-35, 0, 0), "LegBR": (35, 0, 0),
              "Head": (-15, 0, 25), "Body2": (0, 0, -15),
              "Tail1": (0, 0, 30), "Tail2": (0, 0, 30), "Tail3": (0, 0, 30), "Tail4": (0, 0, 30)},
    "poseB": {"LegFL": (-35, 0, 0), "LegFR": (35, 0, 0), "LegBL": (35, 0, 0), "LegBR": (-35, 0, 0),
              "Head": (25, 0, -25), "Body2": (20, 0, 0),
              "Tail1": (25, 0, -20), "Tail2": (25, 0, -20), "Tail3": (25, 0, -20), "Tail4": (25, 0, -20)},
}


def same_rig(k):
    import json
    src = os.path.join(HERE, "..", "..", "Mouse", "mouse_rig.json")
    if not os.path.exists(src): src = os.path.join(HERE, "original_rig.json")  # repo copy of the rig Rook animates on
    old = json.load(open(src))
    om = {q["name"]: q for q in old["parts"]}
    bad = [n for n in ORDER if n not in om or om[n]["parent"] != (k.parts[n].parent or "MouseRig")
           or max(abs(a - b) for a, b in zip(om[n]["pivot"], k.parts[n].pivot)) > 1e-4]
    if {a: {q: list(v) for q, v in b.items()} for a, b in POSES.items()} != old["posesTested"]:
        bad.append("posesTested differ")
    return not bad and len(om) == len(ORDER), "same names/parents/pivots/poses as the original mouse_rig.json" + (": " + ", ".join(bad) if bad else "")


def on_ground(k):
    z = min(v.z for n in ORDER for v in k.world_verts(n))
    return -0.01 <= z <= 0.01, "rest: lowest point z %.3f (feet on the ground)" % z


def no_sharp(k):
    """rules 2+4: count sharp (> 30 degree, flat-shaded) edges on the visible shells; ears' rim and whiskers excluded"""
    import bmesh
    worst = {}
    for n in ORDER:
        bm = bmesh.new(); bm.from_mesh(k.obj[n].data)
        s = sum(1 for e in bm.edges if not e.smooth)
        if s: worst[n] = s
        bm.free()
    total = sum(worst.values())
    return total == 0, "flat-shaded (sharp) edges: %s" % (worst or "none")


VIEWS = {"side": ((5.2, -0.4, 0.6), (0, -0.4, 0.45), 3.6),
         "front": ((0, 5.0, 0.5), (0, 0, 0.45), 1.6),
         "three_quarter": ((3.2, 2.6, 2.0), (0, -0.3, 0.35), None)}
CLOSEUPS = [("poseA_closeup_legs.png", "poseA", (1.6, 0.9, 0.55), (0.05, 0.05, 0.25)),
            ("poseB_closeup_tail.png", "poseB", (1.3, -1.6, 0.9), (0, -1.0, 0.33))]
K.finish(ORDER, POSES, VIEWS, CLOSEUPS, ref_block_at=(0.0, 1.9, 0.5),
         checks=[("same rig", same_rig), ("on ground", on_ground), ("sharp edges", no_sharp)])
