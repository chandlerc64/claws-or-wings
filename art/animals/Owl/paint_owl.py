"""Paint the Owl: 1024 colour map + matte roughness map, Rook's lightkit painter + the shared fur/feather hook.
Run after build_owl.py:  blender -b --factory-startup --python-exit-code 1 -P paint_owl.py
Tawny back with dark bars and pale speckles, pale buff facial disc with a dark rim, streaked pale chest, barred wings and
tail, dark-tipped ear tufts, amber eyes with a dark pupil and one highlight. All marks are in world space, so they run
straight across part joins and end caps (Rook's rule 2).
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from furpaint import run, L

S = 1.95
TONES = {
    "FUR": [(0.22, 0.13, 0.07), (0.58, 0.40, 0.22), (0.86, 0.69, 0.46)],
    "WHT": [(0.45, 0.38, 0.30), (0.86, 0.78, 0.64), (0.97, 0.92, 0.82)],
    "DRK": [(0.045, 0.04, 0.035), (0.13, 0.11, 0.10), (0.32, 0.29, 0.26)],
    "BEK": [(0.13, 0.12, 0.11), (0.36, 0.33, 0.29), (0.64, 0.60, 0.54)],
    "EYE": [(0.45, 0.24, 0.03), (0.90, 0.58, 0.10), (1.00, 0.80, 0.30)],
}
EDGE_HL = {"FUR": 0.0, "WHT": 0.0, "DRK": 0.35, "BEK": 0.35, "EYE": 0.0}
EDGE_DK = {"FUR": 0.6, "WHT": 0.5, "DRK": 0.5, "BEK": 0.5, "EYE": 0.0}
BUFF = np.array((0.90, 0.82, 0.68))
RIM = np.array((0.30, 0.18, 0.09))
BAR = np.array((0.26, 0.15, 0.08))
PUPIL = np.array((0.055, 0.045, 0.04))
CREAM = np.array((0.94, 0.89, 0.78))
BROWN = np.array((0.50, 0.33, 0.17))


def region_of(part, mat, centre):
    return {"Fur": "FUR", "Pale": "WHT", "Dark": "DRK", "Beak": "BEK", "Eye": "EYE"}[mat.split("_")[-1]]


def mix(col, target, w, mask):
    return np.where(mask[:, None], col + (target - col) * np.clip(w, 0, 1)[:, None], col)


def marks(x):
    P, N, nz, col, c = x["P"], x["N"], x["nz"], x["col"], x["c"]
    fur = x["masks"]["FUR"]
    amp = (1 + 0.6 * x["amp"])[:, None]
    head, body, tail = x["part"]("Head") & fur, x["part"]("Body1") & fur, x["part"]("Tail1") & fur
    wing = np.zeros(len(P), bool)
    for n in ("WingL1", "WingL2", "WingL3", "WingR1", "WingR2", "WingR3"): wing |= x["part"](n)
    wing &= fur
    # back: soft dark bars + pale speckles (upper surfaces of body, head and wings)
    up = L.smooth(0.0, 0.6, nz)
    bars = L.smooth(0.55, 0.9, np.sin(P[:, 1] * 9.0 + 4.0 * c["big"] + np.abs(P[:, 0]) * 2.0) * 0.5 + 0.5)
    col = mix(col, BAR * amp, 0.35 * bars * up, body | head | wing)
    speck = L.smooth(0.70, 0.78, c["med"]) * up
    col = mix(col, BUFF * amp, 0.55 * speck, body | head | wing | tail)
    # chest: pale, with short vertical dark streaks
    chest = L.smooth(0.05, 0.55, N[:, 1]) * L.smooth(0.3, 0.1, nz + 0.0)
    col = mix(col, BUFF * amp, 0.85 * chest, body)
    streak = L.smooth(0.55, 0.85, np.sin(P[:, 0] * 26 + 2 * np.sin(P[:, 2] * 5)) * 0.5 + 0.5) * \
        L.smooth(0.25, 0.65, np.sin(P[:, 2] * 9 + P[:, 0] * 3) * 0.5 + 0.5)
    col = mix(col, BAR * amp, 0.55 * streak * L.smooth(0.15, 0.5, chest), body)
    # folded-wing hint on the body sides: darker, barred
    side = L.smooth(0.55, 0.85, np.abs(N[:, 0])) * L.smooth(0.40 * S, 0.55 * S, P[:, 2]) * L.smooth(0.25 * S, 0.05 * S, P[:, 1])
    sb = L.smooth(0.5, 0.9, np.sin(P[:, 1] * 12 - P[:, 2] * 4) * 0.5 + 0.5)
    col = mix(col, BAR * amp, side * (0.25 + 0.35 * sb), body)
    # facial disc, PAINTED on the round head (heart shape = two eye discs + a chin lobe): pale cream, a soft darker rim line,
    # fine radial streaks around each eye, tawny-brown wedge between the eyes above the beak
    front = L.smooth(-0.05, 0.35, N[:, 1])
    ex, ez = 0.11 * S, 1.075 * S
    dl = np.hypot(P[:, 0] - ex, (P[:, 2] - ez) * 1.05)
    dr = np.hypot(P[:, 0] + ex, (P[:, 2] - ez) * 1.05)
    dc = np.hypot(P[:, 0] * 1.4, (P[:, 2] - 0.97 * S) * 1.1)
    D = np.minimum(np.minimum(dl, dr), dc + 0.035 * S)            # signed-ish distance to the heart outline
    R0 = 0.165 * S
    disc = L.smooth(R0 + 0.02 * S, R0 - 0.02 * S, D) * front
    col = mix(col, CREAM * amp, disc, head)
    ang = np.where(dl < dr, np.arctan2(P[:, 2] - ez, P[:, 0] - ex), np.arctan2(P[:, 2] - ez, P[:, 0] + ex))
    rad_st = L.smooth(0.55, 0.9, np.sin(ang * 22) * 0.5 + 0.5) * L.smooth(0.07 * S, 0.12 * S, np.minimum(dl, dr))
    col = mix(col, RIM * amp, 0.18 * rad_st * disc, head)
    rimline = np.clip(1 - np.abs(D - R0) / (0.028 * S), 0, 1) ** 1.3 * front
    col = mix(col, RIM * amp, 0.6 * rimline, head)
    wedge = L.smooth(0.05 * S, 0.025 * S, np.abs(P[:, 0])) * L.smooth(1.00 * S, 1.06 * S, P[:, 2]) * L.smooth(1.22 * S, 1.16 * S, P[:, 2]) * front
    col = mix(col, BROWN * amp, 0.8 * wedge, head)
    # ear tufts: dark tips
    col = mix(col, RIM * amp, L.smooth(2.56, 2.68, P[:, 2]) * L.smooth(0.15 * S, 0.22 * S, np.abs(P[:, 0])), head)
    # wings: dark bars across the span (primaries strongest), pale undersides
    span = np.abs(P[:, 0])
    wb = L.smooth(0.55, 0.85, np.sin(span * 9.5 + 0.8 * np.sin(P[:, 1] * 3)) * 0.5 + 0.5)
    col = mix(col, BAR * amp, wb * (0.25 + 0.35 * L.smooth(1.0 * S, 1.3 * S, span)), wing)
    col = mix(col, BUFF * amp, 0.45 * L.smooth(-0.2, -0.8, nz), wing)
    # tail bars
    col = mix(col, BAR * amp, 0.6 * L.smooth(0.5, 0.85, np.sin(P[:, 1] * 16) * 0.5 + 0.5), tail)
    # eyes: amber iris, big dark pupil, one highlight
    eye = x["masks"]["EYE"]
    for sx in (1, -1):
        C = np.array((sx * 0.11, 0.505, 1.08)) * S
        a = np.array((sx * 0.30, 1, 0.05)); a /= np.linalg.norm(a)
        d = P - C
        along = d @ a
        perp = np.linalg.norm(d - along[:, None] * a, axis=1)
        m = eye & (np.sign(P[:, 0]) == sx)
        R = 0.060 * S
        col = mix(col, PUPIL, L.smooth(0.50 * R, 0.42 * R, perp) * L.smooth(0.0, 0.02 * S, along), m)
        col = mix(col, PUPIL, L.smooth(0.0, -0.01 * S, along) * 0.8, m)          # dark back of the eyeball
        out = np.array((sx, 0, 0.0))
        H = C + a * 0.055 * S + np.array((0, 0, 1)) * 0.022 * S + out * 0.012 * S
        col = mix(col, np.array((0.95, 0.95, 0.92)), L.smooth(0.013 * S, 0.008 * S, np.linalg.norm(P - H, axis=1)), m)
    return col


CFG = dict(fur=["FUR", "WHT"], ztop=2.68, legs=["LegL", "LegR"], cream=BUFF, belly=0.55, back=0.10,
           strokes=(26.0, 54.0, 0.30, 0.10, 0.06), ramps=["DRK", "BEK"], eyes={}, marks=marks, roughness=0.95)
SHOTS = [("rest_three_quarter.png", "rest", (7.0, 6.2, 4.6), (0, -0.1, 1.2), 50),
         ("rest_front.png", "rest", (0.0, 11.0, 1.6), (0, 0.0, 1.3), 40),
         ("fold_three_quarter.png", "fold", (5.2, 4.6, 3.4), (0, -0.1, 1.25), 50),
         ("fold_side.png", "fold", (7.5, -0.1, 1.5), (0, -0.1, 1.25), 40),
         ("closeup_head.png", "fold", (1.7, 3.6, 2.4), (0, 0.9, 2.05), 50),
         ("closeup_back.png", "fold", (-3.0, -4.0, 3.2), (0, -0.5, 1.2), 50),
         ("upstroke_three_quarter.png", "upstroke", (7.0, 6.2, 4.6), (0, -0.1, 1.3), 50),
         ("downstroke_front.png", "downstroke", (0.0, 11.0, 1.6), (0, 0.0, 1.2), 40),
         ("player_distance.png", "fold", (18.0, 16.0, 11.0), (0, -0.1, 1.2), 50)]
KW = dict(ao_dist=0.5, freq=0.3, edge_w=0.03, edge_s=0.6, ao_s=0.45, seed=29, ss=2, bleed=14)
run(HERE, "Owl", 1024, TONES, EDGE_HL, EDGE_DK, region_of, CFG, SHOTS, KW)
