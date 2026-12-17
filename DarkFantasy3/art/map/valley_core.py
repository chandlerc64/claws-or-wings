# valley_core.py - Hollowmere valley shape + masks (numpy), shared by build / bake / export.
# Roblox coords (x east, y up, z south). Blender: X = x, Y = -z, Z = y. 1 Blender unit = 1 stud.
# Layout follows docs/WORLD.md section 3: river Mire W->E, falls at x=-650 (80-stud drop), town terrace on the
# south bank (market square ~ (0, 8, 60)), north slope -> cliffs -> peaks, Ravencrest crag far NE (950, -1050).
import numpy as np

FALLS_X = -650.0
UPPER = 80.0

# main lanes (Roblox x, z) - cobble paths; the market square is a rectangle
LANES = [
    [(-600, 35), (-470, 25), (-290, 15), (-160, 20), (-60, 30), (60, 30), (200, 15), (320, 20), (410, 45)],
    [(-150, 20), (-150, -150)],
    [(250, 15), (250, -130)],
    [(0, 95), (0, 125)],
    [(-150, -150), (-320, -185), (-420, -255), (-470, -360)],
]
SQUARE = (-45.0, 25.0, 45.0, 95.0)  # x0, z0, x1, z1
HAMLET = (280.0, -400.0, 172.0, 66.0)  # x, z, top height, radius: the cliff promontory with the mushroom towers
import os as _os
PEAKS = _os.environ.get("DF3_PEAKS", "1") == "1"


def _smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Noise:
    """Smooth value noise (quintic-interpolated lattice), deterministic per seed, ~[-1, 1]."""

    def __init__(self, seed, size=1024):
        rng = np.random.default_rng(seed)
        self.t = rng.uniform(-1, 1, (size, size)).astype(np.float64)
        self.n = size

    def __call__(self, x, z):
        x = np.asarray(x, np.float64)
        z = np.asarray(z, np.float64)
        xi = np.floor(x).astype(np.int64)
        zi = np.floor(z).astype(np.int64)
        fx = x - xi
        fz = z - zi
        ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
        uz = fz * fz * fz * (fz * (fz * 6 - 15) + 10)
        m = self.n - 1
        a = self.t[xi & m, zi & m]
        b = self.t[(xi + 1) & m, zi & m]
        c = self.t[xi & m, (zi + 1) & m]
        d = self.t[(xi + 1) & m, (zi + 1) & m]
        return (a + (b - a) * ux) * (1 - uz) + (c + (d - c) * ux) * uz


N = [Noise(s) for s in range(12)]


def fbm(x, z, base, octaves, seed, gain=0.5):
    tot = 0.0
    amp = 1.0
    f = 1.0 / base
    norm = 0.0
    for o in range(octaves):
        tot = tot + N[(seed + o) % len(N)](x * f + 17.3 * o, z * f - 9.1 * o) * amp
        norm += amp
        amp *= gain
        f *= 2.03
    return tot / norm


def river_z(x):
    return -90 + 28 * np.sin(x / 170) + 12 * np.sin(x / 61 + 1.3)


def river_w(x):
    return 20 + 6 * np.sin(x / 97)


def falls_x(z, zr):
    """The falls cliff line: a horseshoe set back at the river, curving downstream on both sides, broken by noise."""
    dd = z - zr
    return FALLS_X + np.minimum(0.02 * dd * dd, 120.0) + fbm(z, zr * 0 + 3.0, 25, 3, 5) * 9


def falls_lip_x():
    zr = river_z(np.array(FALLS_X))
    return float(falls_x(zr, zr))


def water_top(x):
    return _smooth(0.0, -14.0, x - falls_lip_x()) * UPPER - 0.5


def lane_distance(x, z):
    """Distance (studs) from each point to the nearest lane segment or the market square."""
    best = np.full(np.shape(x), 1e9)
    for lane in LANES:
        for (ax, az), (bx, bz) in zip(lane[:-1], lane[1:]):
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            t = np.clip(((x - ax) * dx + (z - az) * dz) / L2, 0, 1)
            px, pz = ax + t * dx, az + t * dz
            best = np.minimum(best, np.hypot(x - px, z - pz))
    x0, z0, x1, z1 = SQUARE
    ddx = np.maximum(np.maximum(x0 - x, x - x1), 0)
    ddz = np.maximum(np.maximum(z0 - z, z - z1), 0)
    return np.minimum(best, np.hypot(ddx, ddz))


def height(x, z, detail=True):
    """Surface height (studs) for arrays x, z (Roblox coords)."""
    zr = river_z(x)
    w = river_w(x)
    d = z - zr
    ad = np.abs(d)
    n1 = fbm(x, z, 140, 3, 0)
    n2 = fbm(x, z, 45, 3, 3)
    # north slope -> cliffs -> peaks
    t = np.clip((ad - 40) / 420, 0, 1)
    hN = 4 + t ** 1.6 * 250 + (n1 * 30 + n2 * 10) * t
    far = np.maximum(0, ad - 460)
    ridge = 1 - np.abs(fbm(x, z, 260, 3, 6))
    hN = hN + far * 0.35 + far / 600 * ridge ** 3 * 240
    step = 26.0
    hj = hN + fbm(x, z, 60, 3, 4) * 10  # jitter the strata so the bands are not contour lines
    terr = np.floor(hj / step) * step + np.mod(hj, step) ** 1.8 / step ** 0.8
    band = np.clip((t - 0.25) * 6, 0, 1) * np.clip((0.95 - t) * 6, 0, 1)
    hN = hN + (terr - hj) * 0.32 * band
    # south bank: flat town terrace, then a rising meadow
    t2 = np.clip((d - 320) / 420, 0, 1)
    hS = 5 + d * 0.008 + n1 * (1.5 + 26 * t2) + n2 * (0.5 + 5 * t2) + t2 * t2 * 95
    # west of the town the south bank rises into a ridge, so the valley closes into a gorge at the falls
    gorge = _smooth(-430, -700, x) * _smooth(70, 260, d)
    hS = hS + gorge * (170 + n1 * 40)
    h = np.where(d < 0, hN, hS)
    # banks ease to the water
    bankW = w + 16
    k = _smooth(w, bankW, ad)
    h = np.where(ad < bankW, 1 + (h - 1) * k, h)
    # west: plateau above the falls, closed by cliffs
    width = 14.0 + np.maximum(0.0, ad - w - 25.0) * 1.6  # sheer at the river, a slope out on the flanks
    up = _smooth(0.0, -1.0, (x - falls_x(z, zr)) / width) * UPPER
    west = _smooth(-560, -900, x) * _smooth(50, 220, ad) * 240
    h = h + up + west
    # jagged peaks (session 4, refs: dolomite spires behind the valley): ridged multifractal spires far from the river,
    # biggest north, a lower serrated range south beyond the meadow
    if PEAKS:
        rid = 1 - np.abs(fbm(x, z, 210, 4, 7))
        rid2 = 1 - np.abs(fbm(x, z, 70, 3, 1))
        north_far = _smooth(520, 1000, ad) * (d < 0)
        south_far = _smooth(560, 900, d) * (d > 0)
        # session 5: broad eroded massifs with sharp ridgelines - the session-4 rid**4.5 needles read as cartoon fangs
        massif = np.maximum(fbm(x, z, 340, 3, 3) + 0.25, 0) * 390
        spires = massif + rid ** 2.4 * 260 + rid2 ** 2.2 * 45
        ccx, ccz = x - 950, z + 1050  # keep Ravencrest's crag standing alone (peaks behind it, not around it)
        spires = spires * (1 - np.exp(-(ccx * ccx + ccz * ccz) / (2 * 330 * 330)))
        rough = fbm(x, z, 24, 4, 9) * 16 + fbm(x, z, 9, 3, 2) * 5  # broken rock on the spires, not paper facets
        spires = spires + rough * np.clip(spires / 120, 0, 1)
        h = h + north_far * spires + south_far * (massif * 0.55 + rid ** 2.4 * 150 + rid2 ** 2.2 * 30)
    # Ravencrest crag
    cx, cz = x - 950, z + 1050
    h = h + np.exp(-(cx * cx + cz * cz) / (2 * 150 * 150)) * 200
    # Cliffside hamlet (mushroom-capped towers, ref 1): a flat promontory with a sheer south face
    hx, hz = x - HAMLET[0], (z - HAMLET[1]) * 1.35
    hr = np.hypot(hx, hz) + fbm(x, z, 18, 3, 2) * 9
    k = _smooth(HAMLET[3] + 16, HAMLET[3], hr)
    h = h + (np.maximum(h, HAMLET[2] + fbm(x, z, 30, 2, 5) * 1.5) - h) * k
    # broken rock on the cliff wall: ledges and fins instead of a smooth dome
    wall = k * (1 - k) * 4
    h = h + wall * (fbm(x, z, 9, 3, 7) * 7 + (1 - np.abs(fbm(x, z, 16, 2, 8))) ** 3 * 9)
    if detail:
        # small ground undulation on the flats, broken rock on the steeps
        h = h + fbm(x, z, 11, 3, 8) * 0.7
        rocky = np.clip((t - 0.2) * 3, 0, 1) * (d < 0)
        h = h + fbm(x, z, 7, 3, 9) * 2.2 * rocky
        # paths sit a touch lower and flatter (worn)
        ld = lane_distance(x, z)
        h = h - _smooth(10, 4, ld) * 0.35
    # river bed
    inside = ad < w
    bed = -10 * (1 - (d / w) ** 2) - 1 + up
    h = np.where(inside, np.minimum(h, bed), h)
    return h


def masks(x, z, h, spacing):
    """Per-point material masks: rock, bank, path, forest, bed, moss (0..1)."""
    gz, gx = np.gradient(h, spacing)
    slope = np.hypot(gx, gz)
    zr = river_z(x)
    w = river_w(x)
    ad = np.abs(z - zr)
    rock = _smooth(0.55, 1.05, slope)
    bank = _smooth(w + 22, w + 2, ad)
    bed = _smooth(w + 1, w - 2, ad)
    path = _smooth(11.0, 5.0, lane_distance(x, z) + fbm(x, z, 6, 2, 2) * 2.5) * (1 - bed)
    forest = _smooth(0.0, 0.45, fbm(x, z, 90, 3, 10) + (z < zr) * 0.25)
    moss = _smooth(-0.1, 0.4, fbm(x, z, 25, 3, 11))
    return dict(rock=rock, bank=bank, path=path, forest=forest, bed=bed, moss=moss, slope=slope)


def grid(x0, x1, z0, z1, spacing):
    xs = np.arange(x0, x1 + 1e-6, spacing)
    zs = np.arange(z0, z1 + 1e-6, spacing)
    X, Z = np.meshgrid(xs, zs)  # rows = z, cols = x
    return X, Z
