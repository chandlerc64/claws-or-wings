"""Paint the remodelled Crow: 1024 colour map + matte roughness map, Rook's lightkit painter + the shared feather hook.
Run after build_crow.py:  blender -b --factory-startup --python-exit-code 1 -P paint_crow.py
Rook's Crow review 2: blue-black body (~0.08-0.10 luminance mid-tone, not a black blob), lighter blue-purple sheen on the
wing tops and back, a dark eye bead with a white catchlight, and the folded wing reading as a darker wedge along the
flank with a lighter feather-edge line. The folded wing sits wholly inside the body (no specks), so the wedge is painted
on the flank exactly over its measured fold-pose footprint.
Marks are positional, so they run across segment seams and tip caps.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from furpaint import run, L

TONES = {
    "BLK": [(0.044, 0.044, 0.060), (0.094, 0.097, 0.130), (0.23, 0.23, 0.31)],
    "SHN": [(0.044, 0.044, 0.064), (0.094, 0.096, 0.138), (0.24, 0.24, 0.34)],
    "BEK": [(0.035, 0.035, 0.040), (0.10, 0.10, 0.11), (0.30, 0.30, 0.32)],
    "EYE": [(0.030, 0.025, 0.024), (0.050, 0.040, 0.034), (0.12, 0.09, 0.07)],
}
EDGE_HL = {"BLK": 0.0, "SHN": 0.0, "BEK": 0.4, "EYE": 0.0}
EDGE_DK = {"BLK": 0.5, "SHN": 0.5, "BEK": 0.5, "EYE": 0.0}
SHEEN = np.array((0.25, 0.23, 0.44))     # lighter blue-purple gloss
EDGE = np.array((0.20, 0.20, 0.27))      # feather-edge line
WINGS = ("WingL1", "WingL2", "WingL3", "WingR1", "WingR2", "WingR3")


def region_of(part, mat, centre):
    return {"Black": "BLK", "Sheen": "SHN", "Beak": "BEK", "Eye": "EYE"}[mat.split("_")[-1]]


def lerp(xs, ys, x):
    return np.interp(x, xs, ys)


def marks(x):
    P, N, nz, col = x["P"], x["N"], x["nz"], x["col"]
    feather = x["masks"]["BLK"] | x["masks"]["SHN"]
    ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    wing = np.zeros(len(P), bool)
    for n in WINGS: wing |= x["part"](n)
    body = x["part"]("Body1") & feather
    head = x["part"]("Head") & feather
    # 1) wings: base a touch darker, feather rows across the span, light trailing-edge line
    rows = L.smooth(0.55, 0.95, np.sin(ax * 26.0 + y * 4.0) * 0.5 + 0.5)
    chord_mid = 0.12 - 0.21 * (ax / 1.5 - 0.14)
    trail = L.smooth(-0.10, -0.20, y - chord_mid)
    w = col * (0.82 - 0.14 * rows)[:, None]
    w = w + (EDGE - w) * (0.55 * trail * L.smooth(-0.2, 0.3, nz))[:, None]
    col = np.where((wing & feather)[:, None], w, col)
    # 2) lighter blue-purple sheen on the wing tops, the back and the crown, broken up by the big noise
    top = L.smooth(0.30, 0.90, nz) * (0.55 + 0.9 * x["c"]["big"])
    amt = np.where(wing, 0.42, np.where(body | head, 0.34, 0.0)) * top
    col = np.where(feather[:, None], col + (SHEEN - col) * np.clip(amt, 0, 0.6)[:, None], col)
    # 3) tail: feather shafts fanning from the root
    tail = x["part"]("Tail1") & feather
    ang = np.arctan2(P[:, 0], -(y + 0.55))
    shafts = 1 - 0.20 * L.smooth(0.75, 0.97, np.cos(ang * 34) * 0.5 + 0.5) * L.smooth(-0.75, -1.0, y)
    col = np.where(tail[:, None], col * shafts[:, None], col)
    # 4) folded-wing wedge on the flank (footprint measured from the fold pose): darker, light lower feather edge,
    #    tapering to the wing tip at the rear
    zl = lerp([-0.66, -0.55, -0.40, -0.05, 0.12, 0.24], [0.83, 0.72, 0.61, 0.60, 0.66, 0.80], y)   # lower edge (crisp)
    zu = lerp([-0.66, -0.50, -0.30, -0.05, 0.12, 0.24], [0.85, 1.00, 1.09, 1.10, 1.02, 0.82], y)   # upper edge (soft)
    rear = L.smooth(-0.70, -0.60, y)
    inside = L.smooth(0.0, 0.035, z - zl) * L.smooth(-0.04, 0.16, zu - z) * rear * L.smooth(0.24, 0.02, y)
    side = L.smooth(0.12, 0.24, ax)
    wedge = inside * side
    # light feather edge only along the lower (trailing) edge, fading out toward the shoulder
    edge_line = L.smooth(0.032, 0.010, np.abs(z - zl - 0.014)) * side * rear * L.smooth(0.10, -0.12, y)
    prim = L.smooth(0.85, 0.97, np.cos((z - zl) * 70.0) * 0.5 + 0.5) * L.smooth(-0.30, -0.55, y) * wedge * 0.45
    b = col * (1 - 0.42 * wedge)[:, None]
    b = b + (EDGE - b) * np.clip(0.80 * edge_line + prim, 0, 0.8)[:, None]
    return np.where(body[:, None], b, col)


CFG = dict(fur=["BLK", "SHN"], ztop=1.45, legs=[], cream=None, back=0.0, strokes=(26.0, 54.0, 0.30, 0.10, 0.06),
           ramps=["BEK"], eyes={"EYE": [(0.1875, 0.675, 1.2)]}, marks=marks, roughness=0.95)
SHOTS = [("rest_three_quarter.png", "rest", (5.0, 4.4, 3.3), (0, -0.15, 0.9), 50),
         ("fold_three_quarter.png", "fold", (4.2, 3.6, 2.6), (0, -0.15, 0.85), 50),
         ("fold_side.png", "fold", (7.5, -0.15, 1.1), (0, -0.15, 0.9), 40),
         ("closeup_head.png", "fold", (1.8, 2.3, 1.7), (0, 0.6, 1.17), 50),
         ("closeup_back.png", "fold", (-2.0, -3.0, 2.4), (0, -0.5, 0.9), 50),
         ("upstroke_closeup_back.png", "upstroke", (-2.6, -4.0, 2.8), (0.3, -0.6, 1.1), 40),
         ("downstroke_front.png", "downstroke", (0.0, 9.0, 1.2), (0, 0.0, 1.0), 35),
         ("rest_closeup_wingtip.png", "rest", (2.2, -1.0, 3.0), (1.75, -0.1, 1.0), 50),
         ("player_distance.png", "fold", (15.0, 13.0, 9.0), (0, -0.15, 0.9), 50),
         ("rest_side.png", "rest", (7.5, -0.15, 1.1), (0, -0.15, 0.9), 40)]
KW = dict(ao_dist=0.45, freq=0.3, edge_w=0.03, edge_s=0.6, ao_s=0.4, seed=19, ss=2, bleed=14)
run(HERE, "Crow", 1024, TONES, EDGE_HL, EDGE_DK, region_of, CFG, SHOTS, KW)
