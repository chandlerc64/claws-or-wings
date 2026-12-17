"""Paint the remodelled Sparrow: 1024 colour map + matte roughness map, Rook's lightkit painter + the shared feather hook.
Run after build_sparrow.py:  blender -b --factory-startup --python-exit-code 1 -P paint_sparrow.py
Same palette as models/Sparrow/paint_sparrow.py (streaked back, grey crown, buff cheek, black bib, pale wing bar), plus
feather bands across the inner wing (dark shafts with pale edges so the trailing edge reads as layered feathers),
pale-edged primaries and tail feathers, and a darker centre line on each tail feather. All marks are functions of
world position, so they run across the end-cap seams (review rule 2).
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from furpaint import run, L

TONES = {
    "BRN": [(0.20, 0.11, 0.07), (0.52, 0.34, 0.19), (0.80, 0.60, 0.38)],
    "DRK": [(0.08, 0.05, 0.05), (0.26, 0.17, 0.10), (0.46, 0.33, 0.21)],
    "BEK": [(0.32, 0.22, 0.10), (0.70, 0.54, 0.28), (0.92, 0.80, 0.52)],
    "EYE": [(0.05, 0.04, 0.05), (0.10, 0.08, 0.10), (0.26, 0.23, 0.28)],
}
EDGE_HL = {"BRN": 0.0, "DRK": 0.0, "BEK": 0.35, "EYE": 0.0}
EDGE_DK = {"BRN": 0.7, "DRK": 0.6, "BEK": 0.5, "EYE": 0.0}
BUFF = np.array((0.82, 0.76, 0.64))
GREY = np.array((0.46, 0.46, 0.48))
BLACK = np.array((0.07, 0.06, 0.06))
STREAK = np.array((0.16, 0.10, 0.07))
RUST = np.array((0.55, 0.30, 0.14))


def region_of(part, mat, centre):
    return {"Brown": "BRN", "Pale": "BRN", "Dark": "DRK", "Beak": "BEK", "Eye": "EYE"}[mat.split("_")[-1]]


def wy(x):
    return 0.08 - 0.16 * (x - 0.14)


def marks(x):
    P, N, nz, col = x["P"], x["N"], x["nz"], x["col"]
    brn, drk = x["masks"]["BRN"], x["masks"]["DRK"]
    amp = (1 + 0.6 * x["amp"])[:, None]
    ax = np.abs(P[:, 0])
    # back: dark streaks
    body = x["part"]("Body1") & brn
    streak = L.smooth(0.3, 0.7, nz) * L.smooth(0.25, 0.75, np.sin(P[:, 0] * 75 + np.sin(P[:, 1] * 11) * 2.5) * 0.5 + 0.5)
    col = np.where(body[:, None], col + (STREAK - col) * (0.25 * streak)[:, None], col)
    # head: grey crown, rusty eye stripe, buff cheek, black bib
    head = x["part"]("Head") & brn
    crown = L.smooth(0.45, 0.75, nz) * L.smooth(0.30, 0.38, P[:, 1])
    stripe = L.smooth(0.55, 0.85, np.abs(N[:, 0])) * L.smooth(0.80, 0.86, P[:, 2]) * L.smooth(0.92, 0.88, P[:, 2]) * L.smooth(0.30, 0.38, P[:, 1])
    cheek = L.smooth(0.55, 0.85, np.abs(N[:, 0])) * L.smooth(0.82, 0.76, P[:, 2]) * L.smooth(0.36, 0.42, P[:, 1])
    bib = L.smooth(-0.15, -0.5, nz) * L.smooth(0.34, 0.42, P[:, 1]) * L.smooth(0.79, 0.74, P[:, 2])
    h = col + (GREY * amp - col) * crown[:, None]
    h = h + (RUST * amp - h) * (0.8 * stripe)[:, None]
    h = h + (BUFF * amp - h) * cheek[:, None]
    h = h + (BLACK - h) * bib[:, None]
    col = np.where(head[:, None], h, col)
    # inner wing: trailing half darker, feather bands across the span with pale edges, one pale wing bar running along the span
    wing = np.zeros(len(P), bool)
    for n in ("WingL1", "WingL2", "WingR1", "WingR2"): wing |= x["part"](n)
    wing &= brn
    rel = P[:, 1] - wy(ax)                                    # + = leading edge, - = trailing edge
    trail = L.smooth(0.02, -0.10, rel)
    ph = (ax * 12.5 + 0.35 * np.sin(rel * 9)) % 1.0           # one band per ~0.08 studs of span
    shaft = L.smooth(0.30, 0.42, ph) * L.smooth(0.70, 0.58, ph)
    edge = L.smooth(0.84, 0.96, ph)
    bar = L.smooth(0.03, 0.008, np.abs(rel - 0.03)) * L.smooth(0.18, 0.30, ax) * L.smooth(0.80, 0.70, ax) * L.smooth(-0.1, 0.3, nz)  # spanwise, crosses no join
    w = col + (STREAK - col) * (0.35 * trail + 0.45 * trail * shaft)[:, None]
    w = w + (BUFF * amp - w) * (0.45 * trail * edge)[:, None]
    w = w + (BUFF * amp - w) * (0.85 * bar)[:, None]
    col = np.where(wing[:, None], w, col)
    # primaries and tail feathers (DRK): pale rims on the outer edge of each feather, darker shaft line
    tipw = (x["part"]("WingL3") | x["part"]("WingR3")) & drk
    rim = L.smooth(0.55, 0.9, 1 - np.abs(nz))                 # feather edges (side walls), not the flat faces
    col = np.where(tipw[:, None], col + (BUFF * amp - col) * (0.35 * rim)[:, None], col)
    tail = x["part"]("Tail1") & drk
    ang = np.arctan2(P[:, 0], -(P[:, 1] + 0.36))
    fan = (ang / np.radians(10) + 0.5) % 1.0
    shaft_t = L.smooth(0.38, 0.48, fan) * L.smooth(0.62, 0.52, fan)
    t = col + (BLACK - col) * (0.45 * shaft_t)[:, None]
    t = t + (BUFF * amp - t) * (0.35 * L.smooth(0.55, 0.9, 1 - np.abs(nz)))[:, None]
    return np.where(tail[:, None], t, col)


CFG = dict(fur=["BRN", "DRK"], ztop=0.99, legs=[], cream=BUFF, belly=0.7, strokes=(40.0, 80.0, 0.30, 0.12, 0.07),
           ramps=["BEK"], eyes={"EYE": [(0.165, 0.44, 0.85)]}, marks=marks, roughness=0.95)
SHOTS = [("rest_three_quarter.png", "rest", (3.4, 3.0, 2.2), (0, -0.1, 0.6), 50),
         ("rest_top.png", "rest", (0.01, -0.6, 7.0), (0, -0.1, 0.3), 45),
         ("fold_side.png", "fold", (5.0, -0.1, 0.75), (0, -0.1, 0.6), 40),
         ("fold_three_quarter.png", "fold", (3.4, 3.0, 2.2), (0, -0.1, 0.6), 50),
         ("closeup_head.png", "fold", (1.2, 1.5, 1.1), (0, 0.4, 0.78), 50),
         ("closeup_back.png", "fold", (-1.6, -2.2, 2.0), (0, -0.4, 0.6), 50),
         ("upstroke_front.png", "upstroke", (0.0, 6.0, 0.9), (0, 0.0, 0.8), 35),
         ("downstroke_tail.png", "downstroke", (1.8, -2.6, 1.6), (0, -0.5, 0.6), 50),
         ("player_distance.png", "fold", (10.0, 9.0, 6.0), (0, -0.1, 0.6), 50)]
KW = dict(ao_dist=0.3, freq=0.45, edge_w=0.03, edge_s=0.6, ao_s=0.5, seed=17, ss=2, bleed=12)
run(HERE, "Sparrow", 1024, TONES, EDGE_HL, EDGE_DK, region_of, CFG, SHOTS, KW)
