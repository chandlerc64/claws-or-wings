"""props.py - Gilded Raven tavern interior props (Dark Fantasy 3), built on hm.Asset.

Every prop is name(A, ...) in LOCAL coords: origin = floor centre of its footprint, z=0 floor, front faces -Y.
Exceptions noted per function (chandelier hangs from z=0 down; wall_sconce / notice_board origin on the wall).
Rules: chamfered edges, parts sink into each other (no flush faces), seeded jitter so nothing repeats exactly,
real content on every surface, a light marker on every flame, coarse colliders for walk/block volumes.
"""
import math, random
from mathutils import Vector, Matrix, Euler


def _r(seed):
    return random.Random(seed)


def J(rnd, s):
    return rnd.uniform(-s, s)


# ------------------------------------------------------------------ small dressing
def tankard(A, x, y, z, rnd, r=0.32, h=0.75):
    mat = rnd.choice(["Wood", "Iron"])
    A.lathe(mat, [(r * 0.95, 0), (r, 0.06), (r * 0.92, h * 0.5), (r * 1.0, h), (r * 0.86, h)], segs=10,
            center=(x, y, z - 0.02), cap_top=False)
    A.disc("Ale", (x, y, z + h * 0.82), r * 0.86, segs=10)
    if mat == "Wood":
        for zz in (0.18, h - 0.18):
            A.lathe("Iron", [(r * 1.02, 0), (r * 1.02, 0.07)], segs=10, center=(x, y, z + zz), cap_top=False, cap_bot=False)
    # handle
    a = rnd.uniform(0, 2 * math.pi)
    c, s = math.cos(a), math.sin(a)
    pts = []
    for k in range(7):
        t = k / 6
        rr = r + 0.05 + 0.22 * math.sin(math.pi * t)
        pts.append((x + c * rr, y + s * rr, z + 0.15 + t * (h - 0.3)))
    A.tube(mat, pts, 0.05, segs=5)


def plate(A, x, y, z, rnd, food=True):
    A.lathe("Wood", [(0.55, 0), (0.62, 0.06), (0.6, 0.1), (0.45, 0.07)], segs=12, center=(x, y, z - 0.02), cap_bot=True, cap_top=True)
    if not food:
        return
    # bread loaf + a meat lump
    A.lathe("Wood", [(0.18, 0), (0.24, 0.08), (0.2, 0.2), (0.0, 0.25)], segs=8,
            center=(x - 0.18, y + J(rnd, 0.05), z + 0.05), rot=(0, math.pi / 2, rnd.uniform(0, 3)))
    A.lathe("Ale", [(0.2, 0), (0.24, 0.1), (0.15, 0.22), (0.0, 0.26)], segs=8, center=(x + 0.2, y, z + 0.05))


def candle(A, x, y, z, rnd, h=None, holder=True, light=True, power=45):
    h = h or rnd.uniform(0.45, 0.8)
    if holder:
        A.lathe("Iron", [(0.32, 0), (0.34, 0.05), (0.12, 0.1), (0.08, 0.3), (0.18, 0.36), (0.18, 0.42)], segs=10,
                center=(x, y, z - 0.02), cap_top=True)
        z = z + 0.38
    A.lathe("Wax", [(0.11, 0), (0.12, h * 0.4), (0.105, h), (0.07, h + 0.02)], segs=8, center=(x, y, z - 0.02), cap_top=True)
    # a drip
    A.lathe("Wax", [(0.04, 0), (0.05, 0.15), (0.0, 0.2)], segs=5, center=(x + 0.1, y, z + h * 0.55), rot=(math.pi, 0, 0))
    A.lathe("Flame", [(0.0, 0), (0.06, 0.06), (0.05, 0.16), (0.0, 0.26)], segs=6, center=(x, y, z + h + 0.03))
    if light:
        A.light((x, y, z + h + 0.25), power=power, roblox_range=10, brightness=0.8, radius=0.08)


# ------------------------------------------------------------------ seating
def bench(A, L=8.0, seed=1):
    rnd = _r(seed)
    h, w = 1.7, 1.2
    A.box("Wood", (0, 0, h - 0.15), (L, w, 0.34), rot=(0, 0, J(rnd, 0.01)), bev=0.07, grain=(1, 0, 0))
    for sx in (-1, 1):
        x = sx * (L / 2 - 0.7)
        # splayed slab legs
        A.box("Wood", (x, 0, (h - 0.3) / 2), (0.3, w - 0.1, h - 0.2), rot=(0, sx * 0.06, 0), bev=0.05, grain=(0, 0, 1))
        A.box("Wood", (x, 0, 0.12), (0.5, w + 0.05, 0.25), bev=0.05, grain=(0, 1, 0))
    A.box("Timber", (0, 0, 0.55), (L - 1.2, 0.3, 0.3), bev=0.05, grain=(1, 0, 0))
    A.collider((0, 0, h / 2), (L, w, h))


def stool(A, seed=1):
    rnd = _r(seed)
    h = 1.75
    A.lathe("Wood", [(0.55, 0), (0.62, 0.08), (0.62, 0.22), (0.5, 0.26)], segs=12, center=(0, 0, h - 0.24), cap_bot=True, cap_top=True)
    for k in range(3):
        a = 2 * math.pi * k / 3 + rnd.uniform(-0.1, 0.1)
        p0 = Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, h - 0.15))
        p1 = Vector((math.cos(a) * 0.62, math.sin(a) * 0.62, 0.0))
        A.tube("Wood", [tuple(p0), tuple(p1)], 0.08, segs=6)
    A.collider((0, 0, h / 2), (1.2, 1.2, h))


def long_table(A, L=10.0, seed=1):
    rnd = _r(seed)
    top, W = 3.0, 3.2
    # top: 3 thick boards with small gaps and heights
    for i, yb in enumerate((-W / 3, 0, W / 3)):
        A.box("Wood", (J(rnd, 0.05), yb, top - 0.18 + J(rnd, 0.015)), (L + J(rnd, 0.1), W / 3 - 0.06, 0.36), bev=0.06, grain=(1, 0, 0))
    for sx in (-1, 1):
        x = sx * (L / 2 - 1.1)
        # trestle: two crossed legs + foot + cap rail
        for a in (-0.32, 0.32):
            A.box("Timber", (x, 0, (top - 0.35) / 2 + 0.05), (0.38, 0.38, top - 0.2), rot=(a, 0, 0), bev=0.05, grain=(0, 0, 1))
        A.box("Timber", (x, 0, 0.18), (0.5, W - 0.2, 0.36), bev=0.06, grain=(0, 1, 0))
        A.box("Timber", (x, 0, top - 0.48), (0.5, W - 0.4, 0.3), bev=0.05, grain=(0, 1, 0))
    A.box("Timber", (0, 0, 1.0), (L - 2.0, 0.34, 0.34), bev=0.05, grain=(1, 0, 0))
    A.collider((0, 0, top / 2), (L, W, top))
    # benches both sides
    for sy in (-1, 1):
        A.push(Matrix.Translation((J(rnd, 0.2), sy * (W / 2 + 1.25), 0)) @ Matrix.Rotation(J(rnd, 0.025), 4, "Z"))
        bench(A, L - 0.6, seed + (3 if sy > 0 else 7))
        A.pop()
    # dressing on top
    nt = rnd.randint(3, 5)
    for i in range(nt):
        x = -L / 2 + 1.0 + (L - 2.0) * (i + rnd.uniform(0.2, 0.8)) / nt
        tankard(A, x, rnd.choice((-0.95, 0.95)) + J(rnd, 0.2), top, rnd)
    for sx in (-1, 1):
        plate(A, sx * L * 0.22 + J(rnd, 0.4), rnd.choice((-0.8, 0.8)), top, rnd)
    candle(A, J(rnd, 0.5), J(rnd, 0.2), top, rnd)


def card_table(A, seed=1):
    rnd = _r(seed)
    top, R = 3.0, 2.75
    A.lathe("Wood", [(R, 0), (R + 0.12, 0.1), (R + 0.12, 0.32), (R - 0.05, 0.38), (R - 0.3, 0.3), (0.0, 0.3)], segs=32,
            center=(0, 0, top - 0.36), cap_bot=True, cap_top=False)
    A.lathe("Felt", [(R - 0.28, 0), (0.0, 0)], segs=32, center=(0, 0, top - 0.04), cap_bot=False, cap_top=False)
    A.disc("Felt", (0, 0, top - 0.035), R - 0.27, segs=32)
    # pedestal + feet
    A.lathe("Timber", [(0.5, 0.2), (0.35, 0.5), (0.3, 1.6), (0.4, 2.2), (0.7, top - 0.4)], segs=12, center=(0, 0, 0), cap_top=True, cap_bot=True)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        A.box("Timber", (math.cos(a) * 0.9, math.sin(a) * 0.9, 0.2), (1.9, 0.42, 0.4), rot=(0, 0, a), bev=0.06)
    A.collider((0, 0, top / 2), (R * 2, R * 2, top))
    for k in range(4):
        a = k * math.pi / 2 + rnd.uniform(-0.15, 0.15)
        A.push(Matrix.Translation((math.cos(a) * (R + 1.0), math.sin(a) * (R + 1.0), 0)))
        stool(A, seed + k)
        A.pop()
        # a fanned hand of cards in front of each seat + a coin stack
        cx, cy = math.cos(a) * (R - 0.9), math.sin(a) * (R - 0.9)
        face = a + math.pi / 2
        for c in range(5):
            ang = face + (c - 2) * 0.22
            ox = cx + math.cos(a) * 0.05 * c
            A.box("Plaster", (ox, cy + math.sin(a) * 0.05 * c, top + 0.015 + c * 0.012), (0.5, 0.72, 0.018),
                  rot=(0, 0, ang), bev=0.0)
        px, py = math.cos(a + 0.6) * (R - 1.0), math.sin(a + 0.6) * (R - 1.0)
        for n in range(rnd.randint(3, 7)):
            A.lathe("Gold", [(0.2, 0), (0.2, 0.06)], segs=10, center=(px + J(rnd, 0.03), py + J(rnd, 0.03), top - 0.01 + n * 0.065))
    # the pot in the middle: loose coins + a deck
    for n in range(9):
        A.lathe("Gold", [(0.2, 0), (0.2, 0.06)], segs=10, center=(J(rnd, 0.6), J(rnd, 0.6), top - 0.01 + rnd.uniform(0, 0.05)),
                rot=(J(rnd, 0.15), J(rnd, 0.15), 0))
    A.box("Plaster", (0.9, -0.5, top + 0.12), (0.5, 0.72, 0.28), rot=(0, 0, 0.4), bev=0.03)
    candle(A, -0.6, 0.6, top, rnd)


# ------------------------------------------------------------------ bar
def _panelled_run(A, L, h, rnd, depth=1.6):
    """a counter run along X centred at origin: DoorPlanks panels between Timber posts, front at y=-depth/2."""
    yf = -depth / 2
    n = max(2, int(round(L / 3.2)))
    for i in range(n + 1):
        x = -L / 2 + L * i / n
        A.box("Timber", (x, yf + 0.05, (h - 0.3) / 2), (0.5, 0.5, h - 0.3), bev=0.06, grain=(0, 0, 1))
    for i in range(n):
        x0 = -L / 2 + L * i / n + 0.2; x1 = -L / 2 + L * (i + 1) / n - 0.2
        A.box("DoorPlanks", ((x0 + x1) / 2, yf + 0.25, (h - 0.3) / 2), (x1 - x0, 0.3, h - 0.5), bev=0.04, grain=(0, 0, 1))
        # raised field moulding
        A.box("Wood", ((x0 + x1) / 2, yf + 0.08, (h - 0.3) / 2), (x1 - x0 - 0.6, 0.12, h - 1.3), bev=0.05, grain=(0, 0, 1))
    A.box("Timber", (0, yf + 0.0, 0.2), (L + 0.2, 0.55, 0.42), bev=0.06, grain=(1, 0, 0))       # kick plinth
    A.box("Planks", (0, 0.1, (h - 0.3) / 2), (L - 0.2, depth - 0.6, h - 0.4), bev=0.0, grain=(1, 0, 0))   # body core
    # thick top with overhang
    A.box("Wood", (J(rnd, 0.03), -0.15, h - 0.2), (L + 0.6, depth + 0.7, 0.42), bev=0.08, grain=(1, 0, 0))
    # foot rail on brackets
    A.tube("Iron", [(-L / 2 + 0.3, yf - 0.55, 0.65), (L / 2 - 0.3, yf - 0.55, 0.65)], 0.09, segs=8)
    for i in range(n + 1):
        x = -L / 2 + 0.4 + (L - 0.8) * i / n
        A.box("Iron", (x, yf - 0.3, 0.65), (0.1, 0.6, 0.1), bev=0.0)
    A.collider((0, -0.1, h / 2), (L + 0.4, depth + 0.4, h))


def bar_counter(A, L=22.0, ret=8.0, seed=1):
    """L-shaped counter: front run along X (centre at origin, front faces -Y), return along +Y at the +X end."""
    rnd = _r(seed)
    h, dep = 3.6, 1.8
    _panelled_run(A, L, h, rnd, dep)
    A.push(Matrix.Translation((L / 2 - dep / 2 + 0.05, ret / 2 + dep / 2 - 0.3, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"))
    _panelled_run(A, ret, h, rnd, dep)
    A.pop()
    top = h + 0.01
    # dressing: tankards, bottles, a rag, a candle, 2 taps on a keg at the corner
    for i in range(6):
        tankard(A, -L / 2 + 1.5 + i * (L - 4) / 5 + J(rnd, 0.4), -0.6 + J(rnd, 0.2), top, rnd)
    for i in range(3):
        x = -L / 2 + 3.5 + i * 5.5 + J(rnd, 0.5)
        hgt = rnd.uniform(0.9, 1.3)
        A.lathe("BottleGlass", [(0.24, 0), (0.26, hgt * 0.6), (0.1, hgt * 0.8), (0.08, hgt), (0.1, hgt + 0.05)], segs=10, center=(x, -0.1, top - 0.01))
        A.lathe("Wood", [(0.08, 0), (0.08, 0.15)], segs=6, center=(x, -0.1, top + hgt + 0.02))
    candle(A, -L / 2 + 0.9, -0.2, top, rnd)
    candle(A, L / 2 - 1.0, 1.5, top, rnd)
    # keg on the counter end. Its one iron tap is on the BACK head (+Y, the barkeep's side): the head facing the
    # room is plain wood in an iron rim. Two bright brass taps + upright handles on the room-side head read as a
    # glowing jack-o'-lantern face in Studio (run 828 shot 9) - dark fantasy, not Halloween.
    A.push(Matrix.Translation((L / 2 - 3.6, 0.35, top - 0.01)))
    A.lathe("Wood", [(0.62, -0.55), (0.7, 0.0), (0.62, 0.55)], segs=16, center=(0, 0, 0.72), rot=(math.pi / 2, 0, 0))
    for yy in (-0.38, 0.32):
        A.lathe("Iron", [(0.68, 0), (0.68, 0.08)], segs=16, center=(0, yy, 0.72), rot=(math.pi / 2, 0, 0), cap_top=False, cap_bot=False)
    for xx in (-0.45, 0.45):
        A.box("Timber", (xx, 0, 0.1), (0.24, 1.2, 0.26), bev=0.04)
    A.tube("Iron", [(0, 0.5, 0.55), (0, 0.74, 0.55), (0, 0.76, 0.38)], 0.05, segs=6)
    A.box("Iron", (0, 0.62, 0.66), (0.06, 0.06, 0.18), bev=0.0)
    A.pop()


def barrel(A, r=1.3, h=3.2, seed=1, lying=False):
    rnd = _r(seed)
    prof = [(r * 0.86, 0), (r * 0.97, h * 0.25), (r, h * 0.5), (r * 0.97, h * 0.75), (r * 0.86, h)]
    rot = (math.pi / 2, 0, 0) if lying else None
    c = (0, h / 2, r) if lying else (0, 0, 0)
    if lying:
        prof2 = [(rr, z - h / 2) for rr, z in prof]
        A.lathe("Wood", prof2, segs=18, center=(0, 0, r), rot=(math.pi / 2, 0, 0))
        for t in (0.08, 0.3, 0.7, 0.92):
            rr = r * (0.88 + 0.12 * math.sin(math.pi * t)) + 0.03
            A.lathe("Iron", [(rr, 0), (rr, 0.14)], segs=18, center=(0, h * (t - 0.5), r), rot=(math.pi / 2, 0, 0), cap_top=False, cap_bot=False)
    else:
        A.lathe("Wood", prof, segs=18, center=(0, 0, 0))
        for t in (0.08, 0.3, 0.7, 0.92):
            rr = r * (0.88 + 0.12 * math.sin(math.pi * t)) + 0.03
            A.lathe("Iron", [(rr, 0), (rr, 0.14)], segs=18, center=(0, 0, h * t - 0.07), cap_top=False, cap_bot=False)
        A.disc("DoorPlanks", (0, 0, h + 0.005), r * 0.8, segs=18)
    A.collider((0, 0, (r if lying else h / 2)), (2 * r, h if lying else 2 * r, 2 * r if lying else h))


def keg_rack(A, n=3, seed=1, r=1.1, h=2.6):
    rnd = _r(seed)
    W = n * (2 * r + 0.3)
    for sy in (-1, 1):
        A.box("Timber", (0, sy * h * 0.32, 0.35), (W + 0.4, 0.4, 0.7), bev=0.06, grain=(1, 0, 0))
    for i in range(n):
        x = -W / 2 + (i + 0.5) * W / n
        A.push(Matrix.Translation((x, 0, 0.45)))
        barrel(A, r, h, seed + i, lying=True)
        A.pop()
        # tap on the front head
        A.tube("Iron", [(x, -h / 2 - 0.02, 0.45 + r * 0.55), (x, -h / 2 - 0.35, 0.45 + r * 0.55), (x, -h / 2 - 0.37, 0.45 + r * 0.3)], 0.06, segs=6)
    A.collider((0, 0, r + 0.4), (W + 0.4, h, 2 * r + 0.8))


def back_bar(A, L=20.0, seed=1):
    """shelving against a wall: back at y=0, front toward -Y (so the origin sits on the wall line)."""
    rnd = _r(seed)
    D, H = 1.6, 10.0
    yc = -D / 2
    A.box("Planks", (0, -0.12, H / 2), (L, 0.24, H), bev=0.0, grain=(1, 0, 0))     # backboard (sinks into the wall)
    n = max(2, int(round(L / 4.0)))
    for i in range(n + 1):
        x = -L / 2 + L * i / n
        A.box("Timber", (x, yc, H / 2), (0.45, D, H), bev=0.06, grain=(0, 0, 1))
    shelves = [4.2, 6.2, 8.2]
    for z in shelves + [H - 0.2]:
        A.box("Wood", (0, yc, z), (L + 0.2, D + 0.1, 0.25), bev=0.05, grain=(1, 0, 0))
    for z in shelves:
        x = -L / 2 + 0.6
        while x < L / 2 - 0.6:
            hgt = rnd.uniform(0.8, 1.5)
            r = rnd.uniform(0.18, 0.3)
            if rnd.random() < 0.2:
                # squat jug
                A.lathe("Wood", [(r * 1.4, 0), (r * 1.7, hgt * 0.4), (r * 0.7, hgt * 0.75), (r * 0.6, hgt * 0.85)], segs=10,
                        center=(x, yc + J(rnd, 0.25), z + 0.1))
            else:
                mat = rnd.choice(["BottleGlass", "BottleGlass", "Ale"])
                A.lathe(mat, [(r, 0), (r * 1.05, hgt * 0.6), (r * 0.4, hgt * 0.78), (r * 0.35, hgt), (r * 0.42, hgt + 0.05)],
                        segs=8, center=(x, yc + J(rnd, 0.25), z + 0.09))   # sunk 0.01: base not coplanar with the shelf
                A.lathe("Wood", [(r * 0.3, 0), (r * 0.3, 0.12)], segs=6, center=(x, yc + 0.0, z + 0.1 + hgt + 0.03)) if False else None
            x += r * 2 + rnd.uniform(0.08, 0.35)
    # barrels on a rack at the base
    A.push(Matrix.Translation((0, yc - 0.1, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Rotation(0, 4, "Z"))
    A.pop()
    nb = max(2, int(L / 3.0))
    for i in range(nb):
        x = -L / 2 + (i + 0.5) * L / nb
        A.push(Matrix.Translation((x, yc, 0.4)))
        barrel(A, 1.05, 1.5, seed + 10 + i, lying=True)
        A.pop()
    A.box("Timber", (0, yc - 0.5, 0.25), (L, 0.4, 0.5), bev=0.05, grain=(1, 0, 0))
    A.box("Timber", (0, yc + 0.5, 0.25), (L, 0.4, 0.5), bev=0.05, grain=(1, 0, 0))
    A.collider((0, yc, H / 2), (L, D, H))


# ------------------------------------------------------------------ lights
def chandelier(A, r=3.2, drop=9.0, candles=12, seed=1):
    """origin = ceiling hook (z=0); hangs down to z=-drop."""
    rnd = _r(seed)
    zr = -drop + 1.0
    # chain links (alternating planes)
    z = 0.0; k = 0
    while z > zr + 2.6:
        a = (k % 2) * math.pi / 2
        pts = [(0.16 * math.cos(2 * math.pi * q / 8) * math.cos(a), 0.16 * math.cos(2 * math.pi * q / 8) * math.sin(a),
                z - 0.25 + 0.25 * math.sin(2 * math.pi * q / 8)) for q in range(8)]
        A.tube("Iron", pts, 0.045, segs=4, closed=True)
        z -= 0.42; k += 1
    # 3 hanging chains to the ring from a hub
    hub = zr + 2.6
    A.lathe("Iron", [(0.05, 0), (0.3, 0.15), (0.35, 0.3), (0.1, 0.5)], segs=8, center=(0, 0, hub - 0.3))
    for q in range(4):
        a = q * math.pi / 2 + math.pi / 4
        A.tube("Iron", [(0, 0, hub - 0.2), (math.cos(a) * r * 0.97, math.sin(a) * r * 0.97, zr + 0.15)], 0.035, segs=4)
    # two rings (wagon wheel) + spokes + central boss
    for rr, zz in ((r, zr), (r * 0.55, zr - 0.6)):
        ring = [(rr * math.cos(2 * math.pi * q / 32), rr * math.sin(2 * math.pi * q / 32), zz) for q in range(32)]
        A.tube("Iron", ring, 0.13, segs=6, closed=True)
    A.lathe("Iron", [(0.05, 0), (0.45, 0.2), (0.4, 0.7), (0.1, 1.0), (0.18, 1.2), (0.0, 1.4)], segs=10, center=(0, 0, zr - 1.4))
    for q in range(8):
        a = q * math.pi / 4
        A.tube("Iron", [(0, 0, zr - 0.5), (math.cos(a) * r * 0.55, math.sin(a) * r * 0.55, zr - 0.6), (math.cos(a) * r, math.sin(a) * r, zr)],
               0.06, segs=5)
    # candles on cup holders around the outer ring, a few on the inner ring
    for q in range(candles):
        a = 2 * math.pi * q / candles + rnd.uniform(-0.05, 0.05)
        x, y = math.cos(a) * r, math.sin(a) * r
        A.lathe("Iron", [(0.25, 0), (0.28, 0.06), (0.16, 0.14), (0.22, 0.22)], segs=8, center=(x, y, zr + 0.06), cap_top=True)
        candle(A, x, y, zr + 0.26, rnd, h=rnd.uniform(0.6, 1.1), holder=False, light=False)
    for q in range(5):
        a = 2 * math.pi * q / 5 + 0.3
        x, y = math.cos(a) * r * 0.55, math.sin(a) * r * 0.55
        candle(A, x, y, zr - 0.5, rnd, h=rnd.uniform(0.5, 0.8), holder=False, light=False)
    A.light((0, 0, zr + 0.9), power=260, roblox_range=30, brightness=2.0, radius=r * 0.8)


def wall_sconce(A, seed=1):
    """origin on the wall surface; sticks out toward -Y."""
    rnd = _r(seed)
    A.box("Iron", (0, -0.05, 0), (0.6, 0.2, 1.2), bev=0.04)
    A.tube("Iron", [(0, -0.1, -0.3), (0, -0.6, -0.15), (0, -0.85, 0.15), (0, -0.85, 0.3)], 0.06, segs=6)
    A.lathe("Iron", [(0.28, 0), (0.3, 0.06), (0.12, 0.14)], segs=8, center=(0, -0.85, 0.28), cap_top=True)
    candle(A, 0, -0.85, 0.4, rnd, holder=False, power=70)


# ------------------------------------------------------------------ hearth
def hearth(A, w=16.0, d=5.0, h_room=16.0, seed=1):
    """big fieldstone fireplace, back against the wall at y=0, protruding toward -Y."""
    rnd = _r(seed)
    fw, fh, fd = 8.0, 6.5, 3.5
    yf = -d
    # mortar core of the breast, built around the firebox (back, two sides, the breast above) - sinks into the wall
    yc0 = yf + 0.2                     # core front: stones (front yf-dz .. back yf+0.3) sink 0.1 into it
    A.box("Mortar", (0, (yf + fd + 0.3 + 0.3) / 2, h_room / 2), (w - 0.6, 0.3 - (yf + fd + 0.3), h_room), bev=0.0)
    for sx in (-1, 1):
        xa, xb = sx * (fw / 2 + 0.2), sx * (w / 2 - 0.3)
        A.box("Mortar", ((xa + xb) / 2, (yc0 + 0.3) / 2, (fh + 1.5) / 2), (abs(xb - xa), 0.3 - yc0, fh + 1.5), bev=0.0)
    A.box("Mortar", (0, (yc0 + 0.3) / 2, (fh + h_room) / 2), (w - 0.6, 0.3 - yc0, h_room - fh), bev=0.0)
    # stone courses on the front + sides, leaving the firebox
    def course_stones(x0, x1, z0, z1, y, facing="front"):
        x = x0
        while x < x1 - 0.05:
            sl = min(rnd.uniform(1.2, 2.4), x1 - x)
            if x1 - (x + sl) < 0.6:
                sl = x1 - x
            dz = rnd.uniform(0.15, 0.28)
            if facing == "front":
                A.box("StoneAtlas", ((x + x + sl) / 2, y - dz / 2 + 0.15, (z0 + z1) / 2), (sl - 0.09, dz + 0.3, z1 - z0 - 0.09),
                      rot=(0, J(rnd, 0.02), 0), bev=0.09, cell=rnd.randrange(16))
            x += sl
    z = 0.0
    while z < h_room - 0.2:
        ch = min(rnd.uniform(0.9, 1.4), h_room - z)
        z0, z1 = z, z + ch
        taper = 0.0
        xl, xr = -w / 2 + taper, w / 2 - taper
        if z1 <= fh + 0.05:
            course_stones(xl, -fw / 2 - 0.0, z0, z1, yf)
            course_stones(fw / 2, xr, z0, z1, yf)
        elif z0 >= fh + 1.4:
            course_stones(xl, xr, z0, z1, yf + taper * 0.4)
        z += ch
    # sides of the breast (stone)
    for sx in (-1, 1):
        A.push(Matrix.Translation((sx * w / 2, 0, 0)) @ Matrix.Rotation(sx * math.pi / 2, 4, "Z"))
        zz = 0.0
        while zz < fh + 1.5:
            ch = rnd.uniform(0.9, 1.3)
            x = -d / 2 if sx > 0 else -d / 2
            xx = -d + 0.2 if False else 0
            # along the side: from wall (0) to front (-d) -> local x from 0..d after rotation
            pos = 0.2
            while pos < d - 0.1:
                sl = min(rnd.uniform(1.1, 2.0), d - pos)
                A.box("StoneAtlas", ((pos + sl / 2) * (-1 if sx > 0 else 1), -0.05, zz + ch / 2), (sl - 0.09, 0.4, ch - 0.09), bev=0.08,
                      cell=rnd.randrange(16))
                pos += sl
            zz += ch
        A.pop()
    # firebox: soot-lined back, sides, floor
    A.box("Soot", (0, yf + fd + 0.1, fh / 2), (fw + 0.4, 0.4, fh + 0.2), bev=0.0)
    for sx in (-1, 1):
        A.box("Soot", (sx * (fw / 2 + 0.05), yf + fd / 2, fh / 2), (0.4, fd + 0.4, fh), rot=(0, 0, -sx * 0.12), bev=0.0)
    A.box("Soot", (0, yf + fd / 2, fh + 0.1), (fw + 0.6, fd + 0.2, 0.5), bev=0.0)
    # jambs: big dressed stones
    z = 0.0; k = 0
    while z < fh - 0.1:
        ch = min(rnd.uniform(1.1, 1.6), fh - z)
        for sx in (-1, 1):
            ww = 1.4 if k % 2 == 0 else 1.0
            A.box("StoneAtlas", (sx * (fw / 2 + ww / 2), yf - 0.05, z + ch / 2), (ww - 0.08, 1.2, ch - 0.08), bev=0.1, cell=rnd.randrange(16))
        z += ch; k += 1
    # mantel: huge timber beam + a stone shelf course over it
    A.box("Timber", (0, yf - 0.15, fh + 0.7), (fw + 4.2, 1.5, 1.4), rot=(0, J(rnd, 0.008), 0), bev=0.1, grain=(1, 0, 0))
    for k in range(8):                 # stone shelf over the beam, cut into blocks (an atlas cell per block)
        xa = -(w + 0.4) / 2 + k * (w + 0.4) / 8
        A.box("StoneAtlas", (xa + (w + 0.4) / 16, yf - 0.45, fh + 1.55), ((w + 0.4) / 8 - 0.07, 1.4, 0.4), bev=0.07,
              cell=rnd.randrange(16), front_axis="z")
    # mantel dressing: candles, a skull-ish jug, a tankard
    for x in (-5.5, -2.6, 3.4, 5.6):
        candle(A, x, yf - 0.45, fh + 1.75, rnd, holder=True, power=35)
    tankard(A, 1.2, yf - 0.4, fh + 1.75, rnd)
    # hearth slab on the floor
    for k in range(7):                 # hearth flagstones
        xa = -(w + 1.5) / 2 + k * (w + 1.5) / 7
        A.box("StoneAtlas", (xa + (w + 1.5) / 14, yf - 1.1 + J(rnd, 0.05), 0.12 + J(rnd, 0.02)), ((w + 1.5) / 7 - 0.08, 2.4, 0.3),
              bev=0.07, cell=rnd.randrange(16), front_axis="z")
    for k in range(3):
        A.box("StoneAtlas", (-fw / 2 + 0.1 + (k + 0.5) * (fw - 0.2) / 3, yf + fd / 2, 0.15), ((fw - 0.2) / 3 - 0.06, fd, 0.3), bev=0.05,
              cell=rnd.randrange(16), front_axis="z")
    # andirons + log pile + fire
    for sx in (-1, 1):
        x = sx * 1.8
        A.box("Iron", (x, yf + 1.7, 0.6), (0.18, 2.6, 0.18), bev=0.02)
        A.lathe("Iron", [(0.12, 0), (0.14, 0.9), (0.24, 1.0), (0.0, 1.25)], segs=8, center=(x, yf + 0.5, 0.3))
    # fire (photoreal pass): bark logs with charred ends on an ember bed, crossed flame cards (FlameCard: a real
    # flame texture, emissive + alpha), sparks of ember, a low flicker light under the main one
    logs = [(-0.3, 0.72, 0.05), (0.45, 0.92, -0.12), (0.05, 1.32, 0.08), (-0.9, 0.6, 0.35)]
    for i, (ox, oz, a) in enumerate(logs):
        ln = rnd.uniform(3.0, 3.6)
        cx, cy = ox - ln / 2, yf + 1.6 + i * 0.22
        A.lathe("Bark", [(0.33, 0), (0.37, ln * 0.3), (0.35, ln * 0.7), (0.31, ln)], segs=12, center=(cx, cy, oz),
                rot=(0, math.pi / 2, a), cap_top=False, cap_bot=False)
        for end in (0.0, ln):                        # charred, glowing-rimmed end grain
            ex = cx + math.cos(a) * end
            ey = cy + math.sin(a) * end
            A.disc("Soot", (ex, ey, oz), 0.34, normal=(math.cos(a) * (1 if end else -1), math.sin(a) * (1 if end else -1), 0), segs=12)
    # ember bed: a heap of small charcoal lumps, the ones in the middle glowing
    for k in range(70):
        ex, ey = J(rnd, 1.9), yf + 1.7 + J(rnd, 0.9)
        glow = (abs(ex) < 1.3 and rnd.random() < 0.55)
        sz = rnd.uniform(0.12, 0.3)
        A.box("Ember" if glow else "Soot", (ex, ey, 0.32 + sz * 0.3 + rnd.uniform(0, 0.12)), (sz, sz * rnd.uniform(0.6, 1.2), sz * 0.6),
              rot=(J(rnd, 0.6), J(rnd, 0.6), rnd.uniform(0, 3)), bev=0.03)

    def flame_card(x, y, z, w, hh, yaw, cell, lean=0.0):
        c, s_ = math.cos(yaw), math.sin(yaw)
        for k, (dx, dy) in enumerate(((c, s_), (-s_, c))):          # two crossed cards, the top leaning
            pa = (x - dx * w / 2, y - dy * w / 2, z); pb = (x + dx * w / 2, y + dy * w / 2, z)
            u0, u1 = cell / 4.0 + 0.01, (cell + 1) / 4.0 - 0.01
            lx, ly = lean * 0.8, lean * 0.3
            A.P("FlameCard").add_face([A.T(pa), A.T(pb), A.T((pb[0] + lx, pb[1] + ly, z + hh)), A.T((pa[0] + lx, pa[1] + ly, z + hh))],
                                      [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)])
    for i in range(9):                                              # main body: tallest in the middle, scattered in depth
        ox = J(rnd, 1.7)
        hh = rnd.uniform(1.4, 2.4) + 1.8 * math.exp(-(ox / 1.1) ** 2) * rnd.uniform(0.6, 1.0)
        flame_card(ox, yf + 1.7 + J(rnd, 0.6), 0.45 + J(rnd, 0.15), rnd.uniform(0.9, 2.2), hh, rnd.uniform(0, math.pi),
                   rnd.randrange(4), lean=J(rnd, 0.5))
    for i in range(8):                                              # small licks on the logs and ember bed
        flame_card(J(rnd, 1.9), yf + 1.5 + J(rnd, 0.8), rnd.uniform(0.3, 1.1), rnd.uniform(0.4, 0.9), rnd.uniform(0.5, 1.2),
                   rnd.uniform(0, math.pi), rnd.randrange(4), lean=J(rnd, 0.3))
    A.light((0, yf - 0.3, 2.0), colour=(1.0, 0.5, 0.18), power=420, roblox_range=40, brightness=3.0, radius=1.0)
    A.light((0, yf + 1.0, 0.8), colour=(1.0, 0.36, 0.1), power=90, roblox_range=16, brightness=1.2, radius=0.8)
    # crane + cauldron
    A.box("Iron", (-fw / 2 + 0.5, yf + fd - 0.6, fh / 2), (0.18, 0.18, fh - 0.6), bev=0.0)
    A.box("Iron", (-fw / 2 + 2.0, yf + fd - 0.6, fh - 1.0), (3.1, 0.16, 0.16), bev=0.0)
    A.tube("Iron", [(-fw / 2 + 0.5, yf + fd - 0.6, fh - 2.6), (-fw / 2 + 3.4, yf + fd - 0.6, fh - 1.05)], 0.06, segs=5)
    A.tube("Iron", [(-fw / 2 + 3.3, yf + fd - 0.6, fh - 1.05), (-fw / 2 + 3.3, yf + fd - 0.6, 3.3)], 0.04, segs=4)
    A.lathe("Iron", [(0.9, 0), (1.25, 0.5), (1.3, 1.0), (1.1, 1.4), (1.15, 1.5), (0.0, 1.5)], segs=16,
            center=(-fw / 2 + 3.3, yf + fd - 0.6, 1.8), rot=(math.pi, 0, 0), cap_top=False)
    A.disc("Ale", (-fw / 2 + 3.3, yf + fd - 0.6, 1.72), 1.05, segs=16)
    # firewood stack beside it
    for row in range(4):
        for i in range(4 - row):
            A.lathe("Timber", [(0.3, 0), (0.33, 1.3), (0.3, 2.6)], segs=8,
                    center=(w / 2 + 1.3, yf + 0.6 + J(rnd, 0.2), 0.32 + row * 0.55),
                    rot=(math.pi / 2, 0, 0)) if False else A.lathe("Timber", [(0.3, 0), (0.33, 1.3), (0.3, 2.6)], segs=8,
                    center=(w / 2 + 0.7 + i * 0.62 + row * 0.31, yf - 0.4 + J(rnd, 0.15), 0.32 + row * 0.55), rot=(math.pi / 2, 0, J(rnd, 0.1)))
    A.collider((0, -d / 2, h_room / 2), (w, d, h_room))


# ------------------------------------------------------------------ stage
def stage(A, w=14.0, d=10.0, h=1.5, seed=1):
    rnd = _r(seed)
    # platform: planks top + timber edge
    A.box("Planks", (0, 0, h - 0.2), (w, d, 0.4), bev=0.04, grain=(1, 0, 0), front_axis="z")
    A.box("Timber", (0, -d / 2 + 0.25, (h - 0.3) / 2), (w, 0.5, h - 0.3), bev=0.06, grain=(1, 0, 0))
    A.box("Timber", (-w / 2 + 0.25, 0, (h - 0.3) / 2), (0.5, d, h - 0.3), bev=0.06, grain=(0, 1, 0))
    A.box("Timber", (w / 2 - 0.25, 0, (h - 0.3) / 2), (0.5, d, h - 0.3), bev=0.06, grain=(0, 1, 0))
    A.box("Timber", (0, -d / 2 - 0.05, h + 0.02), (w + 0.3, 0.6, 0.25), bev=0.05, grain=(1, 0, 0))
    # 2 steps at the front centre
    for k in range(2):
        zz = h * (k + 1) / 3
        A.box("Planks", (0, -d / 2 - 1.1 + k * 0.6 - 0.6 + 1.1, zz - 0.15), (4.5, 1.2 + (1 - k) * 0.6, 0.35), bev=0.05, grain=(1, 0, 0))
        A.box("Timber", (0, -d / 2 - 0.9 + k * 0.6, zz / 2), (4.6, 0.4, zz), bev=0.04, grain=(1, 0, 0)) if k == 0 else None
    A.collider((0, 0, h / 2), (w, d, h))
    A.collider((0, -d / 2 - 0.6, h / 6), (4.5, 1.2, h / 3))
    A.collider((0, -d / 2 - 0.3, h / 3), (4.5, 0.6, h * 2 / 3))
    # stool + drum + lute
    A.push(Matrix.Translation((-1.5, 0.5, h)))
    stool(A, seed + 1)
    A.pop()
    A.push(Matrix.Translation((2.4, 1.2, h)))
    A.lathe("Wood", [(0.9, 0), (0.95, 0.6), (0.9, 1.3)], segs=14, cap_top=True)
    A.disc("Plaster", (0, 0, 1.31), 0.88, segs=14)
    for k in range(6):
        a = 2 * math.pi * k / 6
        A.tube("Cloth", [(0.93 * math.cos(a), 0.93 * math.sin(a), 0.05), (0.93 * math.cos(a + 0.5), 0.93 * math.sin(a + 0.5), 1.28)], 0.03, segs=4)
    A.pop()
    # lute: pear body lying against the stool, neck up
    A.push(Matrix.Translation((-1.5, -0.35, h + 0.05)) @ Matrix.Rotation(0.35, 4, "X"))
    A.lathe("Wood", [(0.05, 0), (0.55, 0.25), (0.62, 0.7), (0.45, 1.25), (0.18, 1.5), (0.0, 1.55)], segs=12, center=(0, 0, 0))
    A.box("Timber", (0, -0.1, 2.3), (0.22, 0.12, 1.7), bev=0.03, grain=(0, 0, 1))
    A.box("Timber", (0, 0.0, 3.25), (0.28, 0.2, 0.4), rot=(0.5, 0, 0), bev=0.03)
    A.disc("Soot", (0, -0.6, 0.75), 0.14, normal=(0, -1, 0.15), segs=10)
    A.pop()
    # candle stands
    for sx in (-1, 1):
        x = sx * (w / 2 - 1.2)
        A.lathe("Iron", [(0.6, 0), (0.55, 0.12), (0.12, 0.3), (0.08, 4.2), (0.3, 4.4), (0.3, 4.5)], segs=10, center=(x, -d / 2 + 1.5, h - 0.02))
        candle(A, x, -d / 2 + 1.5, h + 4.48, rnd, holder=False, h=1.0, power=80)
    # banner on the back wall
    bw, bh = 5.0, 7.0
    by = d / 2 - 0.15
    A.tube("Iron", [(-bw / 2 - 0.4, by, h + bh + 1.4), (bw / 2 + 0.4, by, h + bh + 1.4)], 0.09, segs=6)
    pts = []
    A.box("Cloth", (0, by + 0.02, h + 1.4 + bh / 2 + 0.6), (bw, 0.08, bh), bev=0.0, grain=(0, 0, 1))
    A.slab("Cloth", [(-bw / 2, by - 0.02, h + 2.0), (bw / 2, by - 0.02, h + 2.0), (bw / 2, by - 0.02, h + 2.6), (-bw / 2, by - 0.02, h + 2.6)],
           [(-bw / 2, by + 0.06, h + 2.0), (bw / 2, by + 0.06, h + 2.0), (bw / 2, by + 0.06, h + 2.6), (-bw / 2, by + 0.06, h + 2.6)])
    A.slab("Cloth", [(-bw / 2, by - 0.02, h + 2.0), (0, by - 0.02, h + 0.9), (0, by - 0.02, h + 0.95), (-bw / 2, by - 0.02, h + 2.05)],
           [(-bw / 2, by + 0.06, h + 2.0), (0, by + 0.06, h + 0.9), (0, by + 0.06, h + 0.95), (-bw / 2, by + 0.06, h + 2.05)])
    A.slab("Cloth", [(0, by - 0.02, h + 0.9), (bw / 2, by - 0.02, h + 2.0), (bw / 2, by - 0.02, h + 2.05), (0, by - 0.02, h + 0.95)],
           [(0, by + 0.06, h + 0.9), (bw / 2, by + 0.06, h + 2.0), (bw / 2, by + 0.06, h + 2.05), (0, by + 0.06, h + 0.95)])
    # gold raven emblem on the banner (diamond + wings)
    ez = h + 1.4 + bh / 2 + 0.8
    A.slab("Gold", [(0, by - 0.08, ez - 1.2), (0.9, by - 0.08, ez), (0, by - 0.08, ez + 1.2), (-0.9, by - 0.08, ez)],
           [(0, by + 0.0, ez - 1.2), (0.9, by + 0.0, ez), (0, by + 0.0, ez + 1.2), (-0.9, by + 0.0, ez)])
    for sx in (-1, 1):
        A.slab("Gold", [(0, by - 0.07, ez), (sx * 2.0, by - 0.07, ez + 1.0), (sx * 1.8, by - 0.07, ez + 1.3), (0, by - 0.07, ez + 0.4)][::sx],
               [(0, by + 0.0, ez), (sx * 2.0, by + 0.0, ez + 1.0), (sx * 1.8, by + 0.0, ez + 1.3), (0, by + 0.0, ez + 0.4)][::sx])


# ------------------------------------------------------------------ stairs + railing
def railing(A, L, h=3.6, seed=1, posts=True):
    """gallery railing along +X from x=0 to x=L, centred on y=0."""
    rnd = _r(seed)
    n = max(1, int(round(L / 4.0)))
    for i in range(n + 1):
        x = L * i / n
        A.box("Timber", (x, 0, h / 2), (0.6, 0.6, h + 0.3), bev=0.06, grain=(0, 0, 1))
        A.lathe("Timber", [(0.36, 0), (0.42, 0.15), (0.2, 0.45), (0.0, 0.6)], segs=8, center=(x, 0, h + 0.15))
    A.box("Wood", (L / 2, 0, h - 0.05), (L + 0.2, 0.55, 0.32), bev=0.07, grain=(1, 0, 0))
    A.box("Timber", (L / 2, 0, 0.3), (L, 0.45, 0.32), bev=0.05, grain=(1, 0, 0))
    x = 0.55
    while x < L - 0.4:
        if any(abs(x - L * i / n) < 0.55 for i in range(n + 1)):
            x += 0.65; continue
        A.lathe("Wood", [(0.12, 0.4), (0.16, 0.7), (0.09, 1.2), (0.16, 1.8), (0.09, 2.5), (0.12, h - 0.2)], segs=6, center=(x, 0, 0.0),
                cap_top=False, cap_bot=False)
        x += 0.65
    A.collider((L / 2, 0, h / 2), (L, 0.6, h))


def stairs(A, width=6.0, rise=16.0, run=25.0, seed=1, rail_side=-1):
    """straight stair rising along +Y from y=0 (bottom, z=0) to y=run at z=rise.  The open side gets the rail:
    rail_side -1 = local -X, +1 = local +X (pick the side facing the room, not the wall)."""
    rnd = _r(seed)
    n = int(round(rise))
    tr = run / n
    for i in range(n):
        y0 = i * tr
        z = (i + 1) * rise / n
        A.box("Planks", (J(rnd, 0.02), y0 + tr / 2 + 0.05, z - 0.14), (width - 0.1, tr + 0.25, 0.32), bev=0.05, grain=(1, 0, 0), front_axis="z")
        A.box("Wood", (0, y0 + 0.1, z - rise / n / 2 - 0.1), (width - 0.4, 0.18, rise / n - 0.2), bev=0.02, grain=(1, 0, 0))
        A.collider((0, y0 + tr / 2, z / 2), (width, tr, z))
    # stringers
    L = math.hypot(run, rise)
    ang = math.atan2(rise, run)
    for sx in (-1, 1):
        A.box("Timber", (sx * (width / 2 + 0.15), run / 2, rise / 2 - 0.6), (0.5, L + 0.6, 1.6), rot=(ang, 0, 0), bev=0.07, grain=(0, 1, 0))
    # newel posts + handrail + balusters on the open -X side
    xr = rail_side * (width / 2 + 0.15)
    hr = 3.4
    A.box("Timber", (xr, 0.3, (hr + 1.2) / 2), (0.75, 0.75, hr + 1.2), bev=0.07, grain=(0, 0, 1))
    A.lathe("Timber", [(0.45, 0), (0.5, 0.2), (0.25, 0.55), (0.0, 0.75)], segs=8, center=(xr, 0.3, hr + 1.2))
    A.box("Timber", (xr, run - 0.3, rise + hr / 2), (0.7, 0.7, hr + 0.6), bev=0.07, grain=(0, 0, 1))
    A.box("Wood", (xr, run / 2, rise / 2 + hr), (0.5, L, 0.34), rot=(ang, 0, 0), bev=0.07, grain=(0, 1, 0))
    for i in range(n):
        y = (i + 0.5) * tr
        z = (i + 1) * rise / n
        A.lathe("Wood", [(0.12, 0.0), (0.16, 0.4), (0.09, 1.0), (0.15, 1.6), (0.1, hr - 0.2), (0.12, hr + 0.3)], segs=6,
                center=(xr, y, z - 0.05), cap_top=False, cap_bot=False)
    A.collider((xr, run / 2, rise / 2 + hr / 2), (0.6, run, rise + hr))


# ------------------------------------------------------------------ inn room furniture
def bed(A, seed=1):
    rnd = _r(seed)
    L, W = 7.0, 4.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            hh = 4.2 if sy > 0 else 2.6
            A.box("Timber", (sx * W / 2, sy * L / 2, hh / 2), (0.5, 0.5, hh), bev=0.06, grain=(0, 0, 1))
    for sx in (-1, 1):
        A.box("Wood", (sx * W / 2, 0, 1.2), (0.35, L, 0.7), bev=0.05, grain=(0, 1, 0))
    A.box("DoorPlanks", (0, L / 2, 2.6), (W, 0.3, 2.4), bev=0.05, grain=(0, 0, 1))
    A.box("DoorPlanks", (0, -L / 2, 1.6), (W, 0.3, 1.2), bev=0.05, grain=(0, 0, 1))
    # straw mattress, wool blanket, pillow
    A.box("Plaster", (0, 0, 1.75), (W - 0.4, L - 0.5, 0.7), bev=0.25)
    A.box("Cloth", (0, -0.8, 2.05), (W - 0.2, L * 0.62, 0.3), rot=(J(rnd, 0.02), 0, J(rnd, 0.03)), bev=0.12)
    A.box("Plaster", (0, L / 2 - 1.1, 2.25), (2.4, 1.1, 0.5), rot=(0.15, 0, J(rnd, 0.1)), bev=0.22)
    A.collider((0, 0, 1.2), (W, L, 2.4))


def chest(A, seed=1):
    rnd = _r(seed)
    w, d, h = 3.2, 1.9, 1.7
    A.box("DoorPlanks", (0, 0, h / 2), (w, d, h), bev=0.06, grain=(1, 0, 0))
    A.lathe("DoorPlanks", [(d / 2, 0), (d / 2, w)], segs=10, center=(-w / 2, 0, h), rot=(0, math.pi / 2, 0)) if False else \
        A.box("DoorPlanks", (0, 0, h + 0.25), (w + 0.08, d + 0.08, 0.5), bev=0.15, grain=(1, 0, 0))
    for x in (-w / 2 + 0.4, w / 2 - 0.4):
        A.box("Iron", (x, 0, h / 2 + 0.2), (0.22, d + 0.12, h + 0.5), bev=0.03)
    A.box("Iron", (0, -d / 2 - 0.08, h - 0.1), (0.5, 0.12, 0.6), bev=0.03)
    A.collider((0, 0, (h + 0.5) / 2), (w, d, h + 0.5))


def side_table(A, seed=1):
    rnd = _r(seed)
    A.box("Wood", (0, 0, 2.6), (2.4, 2.0, 0.25), bev=0.06, grain=(1, 0, 0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            A.box("Wood", (sx * 0.95, sy * 0.75, 1.25), (0.25, 0.25, 2.5), bev=0.04, grain=(0, 0, 1))
    A.box("Wood", (0, 0, 0.6), (2.0, 1.6, 0.15), bev=0.03, grain=(1, 0, 0))
    candle(A, 0.4, 0.2, 2.72, rnd, power=35)
    tankard(A, -0.5, -0.2, 2.72, rnd)
    A.collider((0, 0, 1.4), (2.4, 2.0, 2.8))


def notice_board(A, seed=1):
    """origin on the wall surface (board centre height 5.5), sticks out toward -Y."""
    rnd = _r(seed)
    W, H, zc = 5.0, 3.6, 5.5
    A.box("DoorPlanks", (0, -0.1, zc), (W, 0.25, H), bev=0.04, grain=(1, 0, 0))
    for sx in (-1, 1):
        A.box("Timber", (sx * W / 2, -0.2, zc), (0.35, 0.35, H + 0.4), bev=0.05, grain=(0, 0, 1))
    for sz in (-1, 1):
        A.box("Timber", (0, -0.2, zc + sz * H / 2), (W + 0.4, 0.35, 0.35), bev=0.05, grain=(1, 0, 0))
    for i in range(7):
        x = -W / 2 + 0.7 + rnd.uniform(0, W - 1.4)
        z = zc + rnd.uniform(-H / 2 + 0.7, H / 2 - 0.7)
        w, h = rnd.uniform(0.8, 1.3), rnd.uniform(1.0, 1.5)
        A.box("Plaster", (x, -0.26 - i * 0.004, z), (w, 0.02, h), rot=(0, J(rnd, 0.18), 0), bev=0.0)
        A.lathe("Iron", [(0.06, 0), (0.06, 0.06)], segs=6, center=(x, -0.3 - i * 0.004, z + h / 2 - 0.12), rot=(math.pi / 2, 0, 0))
        nl = rnd.randint(3, 6)                           # inked lines of text (content, not blank sheets)
        rot_y = J(rnd, 0.0)
        for li in range(nl):
            lz = z + h / 2 - 0.32 - li * (h - 0.5) / nl
            lw = (w - 0.3) * rnd.uniform(0.5, 0.95) if li else (w - 0.3) * 0.6
            A.box("Soot", (x - (w - 0.3 - lw) / 2 + 0.0, -0.275 - i * 0.004, lz), (lw, 0.012, 0.06 if li else 0.11), bev=0.0)


# ------------------------------------------------------------------ street clutter (photoreal pass, 2026-12-17)
def crate(A, s=2.6, seed=1, x=0.0, y=0.0, z=0.0, yaw=0.0):
    """plank crate: a boarded core with proud edge battens and a diagonal brace on each side.  Origin at its base."""
    rnd = _r(seed)
    A.push(Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z"))
    h = s * rnd.uniform(0.8, 1.0)
    A.box("DoorPlanks", (0, 0, h / 2), (s - 0.1, s - 0.1, h - 0.1), bev=0.04, grain=(1, 0, 0))
    b = 0.24
    for sx in (-1, 1):                       # vertical corner battens
        for sy in (-1, 1):
            A.box("Wood", (sx * (s / 2 - b / 2), sy * (s / 2 - b / 2), h / 2), (b, b, h), bev=0.035, grain=(0, 0, 1))
    for z_ in (b / 2, h - b / 2):            # top and bottom battens
        for sx in (-1, 1):
            A.box("Wood", (sx * (s / 2 - b / 2), 0, z_), (b, s - 2 * b, b), bev=0.035, grain=(0, 1, 0))
            A.box("Wood", (0, sx * (s / 2 - b / 2), z_), (s - 2 * b, b, b), bev=0.035, grain=(1, 0, 0))
    for k, (nx, ny) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):   # a diagonal brace per side
        L = math.hypot(s - 2 * b, h - 2 * b)
        ang = math.atan2(h - 2 * b, s - 2 * b) * (1 if k % 2 else -1)
        A.push(Matrix.Rotation(math.atan2(ny, nx) + math.pi / 2, 4, "Z"))
        A.box("Wood", (0, -s / 2 - 0.04, h / 2), (L, 0.12, 0.22), rot=(0, ang, 0), bev=0.03)
        A.pop()
    A.collider((0, 0, h / 2), (s, s, h))
    A.pop()
    return h


def crate_stack(A, seed=1):
    rnd = _r(seed)
    h0 = crate(A, 2.8, seed, 0.0, 0.0, 0.0, J(rnd, 0.1))
    crate(A, 2.6, seed + 1, 3.0, 0.3, 0.0, J(rnd, 0.25))
    crate(A, 2.4, seed + 2, 0.4, 0.1, h0 + 0.02, J(rnd, 0.3))
    A.push(Matrix.Translation((-2.6, 1.0, 0.0)))
    barrel(A, r=1.05, h=2.8, seed=seed + 4)
    A.pop()
    A.push(Matrix.Translation((1.4, 3.4, 0.0)) @ Matrix.Rotation(1.2, 4, "Z"))
    barrel(A, r=1.05, h=2.8, seed=seed + 5, lying=True)
    A.pop()


def cart(A, seed=1):
    """two-wheeled hand cart, shafts resting on the ground: plank bed with side boards, spoked wheels with iron
    tyres, axle.  Origin under the axle centre on the ground; the shafts point toward -X."""
    rnd = _r(seed)
    R = 2.3                                   # wheel radius (about 0.7 m)
    bed_l, bed_w = 8.0, 4.6
    tilt = math.atan2(R + 0.4, 6.5)           # bed tips forward so the shaft ends touch the ground
    A.push(Matrix.Translation((0, 0, R)) @ Matrix.Rotation(-tilt, 4, "Y"))
    # bed: planks along X on two bearers
    for k in range(6):
        y = -bed_w / 2 + (k + 0.5) * bed_w / 6
        A.box("DoorPlanks", (0.6, y, 0.55), (bed_l, bed_w / 6 - 0.06, 0.22), rot=(J(rnd, 0.01), 0, 0), bev=0.03, grain=(1, 0, 0))
    for sy in (-1, 1):
        A.box("Wood", (0.6, sy * (bed_w / 2 - 0.4), 0.3), (bed_l + 0.4, 0.4, 0.34), bev=0.04, grain=(1, 0, 0))
        A.box("DoorPlanks", (0.6, sy * (bed_w / 2 + 0.05), 1.1), (bed_l, 0.18, 1.0), bev=0.03, grain=(1, 0, 0))
        for x in (-3.0, 0.6, 4.2):
            A.box("Wood", (x, sy * (bed_w / 2 + 0.16), 1.0), (0.26, 0.2, 1.3), bev=0.03, grain=(0, 0, 1))
        # shafts run out the front (-X)
        A.box("Wood", (-6.2, sy * (bed_w / 2 - 0.4), 0.3), (6.0, 0.3, 0.3), bev=0.05, grain=(1, 0, 0))
    A.box("DoorPlanks", (4.65, 0, 1.1), (0.18, bed_w + 0.1, 1.0), bev=0.03, grain=(0, 1, 0))
    A.box("Iron", (0, 0, 0.0), (0.3, bed_w + 1.6, 0.3), bev=0.03, grain=(0, 1, 0))     # axle
    A.pop()
    for sy in (-1, 1):                        # wheels (stay upright)
        y = sy * (bed_w / 2 + 0.75)
        A.push(Matrix.Translation((0, y, R)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        ring_o = [(R * math.cos(2 * math.pi * k / 28), R * math.sin(2 * math.pi * k / 28), 0) for k in range(28)]
        A.tube("Iron", ring_o, 0.13, segs=6, closed=True)
        A.tube("Wood", [(p[0] * 0.9, p[1] * 0.9, p[2]) for p in ring_o], 0.2, segs=6, closed=True)
        A.lathe("Wood", [(0.45, -0.35), (0.5, 0.0), (0.45, 0.35)], segs=12, center=(0, 0, -0.35))
        for k in range(10):
            a = 2 * math.pi * (k + 0.5) / 10
            A.tube("Wood", [(math.cos(a) * 0.45, math.sin(a) * 0.45, 0), (math.cos(a) * R * 0.86, math.sin(a) * R * 0.86, 0)], 0.09, segs=5)
        A.pop()
    # load: a crate and a lying barrel in the bed
    crate(A, 2.2, seed + 7, 1.6, -0.6, R + 0.62, 0.3)
    A.collider((0, 0, R), (bed_l + 6, bed_w + 2, R * 2))
