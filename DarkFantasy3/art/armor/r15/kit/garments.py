# garments.py - cloth and leather shapes for the DF3 class sets on the locked R15 Man body (rigid: every piece rides ONE
# body part, so a robe is a set of panels that part when the legs swing, like a split robe).
#   hood(S, ...)        a hood around the (hidden) head: a lofted shell whose front is pushed deep into a shadowed cavity
#   panel(S, ...)       a hanging cloth / leather panel on a limb or the hips (front, side or back), fitted off the body
#   leg_panels(S, ...)  the robe skirt below the hips: panels per thigh and per shin, overlapping like shingles
# Frame: Blender x = -Roblox X (LEFT is +x), y = Roblox Z (FRONT = -y), z = up, 1 unit = 1 stud. Head centre z 5.76.
import math
from mathutils import Vector as V
from qkit import ring_pt, wrap, leaf, thin, slice_of, CLOTH, HID

PI = math.pi


def hood_ring(z, rx, ry, cx, cy, depth, open_w, N, sq):
    """one ring of a hood: a rounded ellipse whose front sector (|angle| < open_w) is pushed back by depth (the face cavity)"""
    pts = []
    for i in range(N):
        a = 2 * PI * (i + 0.5) / N; p = ring_pt((cx, cy), rx, ry, a, sq, 1.0, z)
        f = max(0.0, 1 - abs(wrap(a)) / open_w) if open_w > 0 else 0.0
        p.y += depth * (f ** 0.55)
        pts.append(p)
    return pts


def hood(S, rings, open_w=0.95, N=32, sq=2.1, reg=CLOTH, label="hood", soft=60.0):
    """rings = [(z, rx, ry, cy, depth)] bottom (the drape) to top (the tip). Returns the loft"""
    L = [hood_ring(z, rx, ry, 0.0, cy, d, open_w, N, sq) for z, rx, ry, cy, d in rings]
    return S.loft(L, reg=reg, cap0=HID, cap1=reg, label=label, soft=soft)


def panel(S, part, a, z0, L, W, pad=0.06, flare=0.18, curl=6, bow=0.22, reg=CLOTH, th=0.04, wprof=None, label="panel", lean=0.0, R=8):
    """a hanging panel on body part `part`, at angle a round it (0 front, pi/2 the +x side, pi back), from z0 down L studs.
    flare = how far it swings out per stud of fall; bow wraps its sides round the limb; lean tips the panel sideways"""
    cx, cy, rx, ry = slice_of(part, z0 - 0.05)
    out = V((math.sin(a), -math.cos(a), 0.0)); side = V((math.cos(a), math.sin(a), 0.0))
    root = V((cx, cy, z0)) + V((math.sin(a) * (rx + pad), -math.cos(a) * (ry + pad), 0.0))
    fwd = (V((0, 0, -1)) + out * flare + side * lean).normalized()
    wp = wprof or (lambda f: 1.0)
    return S.plate(leaf(root, fwd, out, L=L, W=W, R=R, C=7, wprof=wp, curl=curl, bow=bow, keel=0.02, power=1.4), thin(th, W, wp, R),
                   reg=reg, rim=reg, root_rim=reg, under=reg, label=label, away=V((cx, cy, z0 - L * 0.5)), soft=70)


def ragged(seed, teeth=3, depth=0.22, start=0.80):
    """a width profile with a torn hem: full width to `start`, then `teeth` ragged tongues"""
    def prof(f):
        if f < start: return 1.0
        g = (f - start) / (1 - start)
        return max(0.10, 1.0 - depth * abs(((g * teeth + seed) % 1.0) * 2 - 1) - 0.55 * g ** 2)
    return prof
