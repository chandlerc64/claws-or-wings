"""Paint the Boar: 1024 colour map + matte roughness map, Rook's lightkit painter + the shared fur hook.
Run after build_boar.py:  blender -b --factory-startup --python-exit-code 1 -P paint_boar.py
Dark brown-grey bristly coat (coarse strokes), near-black crest, darker socks, pinkish-grey snout disc with nostrils,
pale tusks.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from furpaint import run, L

TONES = {
    "FUR": [(0.09, 0.07, 0.06), (0.30, 0.24, 0.20), (0.54, 0.46, 0.39)],
    "CRS": [(0.05, 0.04, 0.035), (0.15, 0.12, 0.10), (0.32, 0.27, 0.23)],
    "DRK": [(0.045, 0.04, 0.04), (0.13, 0.11, 0.10), (0.30, 0.26, 0.23)],
    "SNT": [(0.27, 0.22, 0.22), (0.53, 0.45, 0.44), (0.72, 0.64, 0.62)],   # greyer pink
    "TSK": [(0.50, 0.46, 0.40), (0.86, 0.82, 0.72), (0.98, 0.96, 0.90)],
    "EYE": [(0.05, 0.04, 0.05), (0.12, 0.08, 0.06), (0.30, 0.22, 0.14)],
}
EDGE_HL = {"FUR": 0.0, "CRS": 0.0, "DRK": 0.35, "SNT": 0.2, "TSK": 0.3, "EYE": 0.0}
EDGE_DK = {"FUR": 0.7, "CRS": 0.7, "DRK": 0.5, "SNT": 0.5, "TSK": 0.3, "EYE": 0.0}
BELLY = np.array((0.40, 0.35, 0.30))
SOCK = np.array((0.11, 0.09, 0.08))
NOSTRIL = np.array((0.16, 0.11, 0.11))
RIM = np.array((0.62, 0.55, 0.47))
EYE_C = np.array((0.285, 1.48, 1.22))


def region_of(part, mat, centre):
    return {"Fur": "FUR", "Crest": "CRS", "Dark": "DRK", "Snout": "SNT", "Tusk": "TSK", "Eye": "EYE"}[mat.split("_")[-1]]


def marks(x):
    P, N, col, M = x["P"], x["N"], x["col"], x["masks"]
    amp = (1 + 0.6 * x["amp"])[:, None]
    # darker socks on all four legs
    legs = (x["part"]("LegFL") | x["part"]("LegFR") | x["part"]("LegBL") | x["part"]("LegBR")) & M["FUR"]
    # leg tops (limb_root fillet) blend into the body coat with NO upward-facing lighten, so the fillet's top edge
    # doesn't read as a pale lip in poseB. Body-exit heights from build_boar.py: front 0.709, hind 0.783.
    front = x["part"]("LegFL") | x["part"]("LegFR")
    ex = np.where(front, 0.709, 0.783)
    k = L.smooth(ex - 0.26, ex - 0.10, P[:, 2])
    body_tone = x["fur_col"]("FUR", -0.30 * x["nz"] - 0.12)     # cancel the +0.30*nz lighten, sit at underside tone
    col = np.where(legs[:, None], col + (body_tone - col) * k[:, None], col)
    col = np.where(legs[:, None], col + (SOCK * amp - col) * L.smooth(0.46, 0.24, P[:, 2])[:, None], col)
    # darker face/muzzle top, lighter cheeks below the eye line
    head = x["part"]("Head") & M["FUR"]
    face = L.smooth(1.45, 1.85, P[:, 1]) * 0.35
    col = np.where(head[:, None], col * (1 - face)[:, None], col)
    # light rim round each eye so the small eyes read at distance
    for sx in (1, -1):
        dd = np.linalg.norm(P - EYE_C * np.array((sx, 1, 1)), axis=1)
        ring = L.smooth(0.030, 0.045, dd) * L.smooth(0.075, 0.055, dd)
        col = np.where(head[:, None], col + (RIM - col) * (0.85 * ring)[:, None], col)
    # dark bristle strokes along the spine: coat and mane darken toward the midline, in streaks following the grain
    spine = (M["FUR"] | M["CRS"]) & (x["part"]("Body1") | x["part"]("Body2"))
    mid = L.smooth(0.30, 0.04, np.abs(P[:, 0])) * L.smooth(0.15, 0.6, N[:, 2])
    streak = np.clip(0.5 + 3.0 * x["amp"], 0, 1)
    k = mid * (0.35 + 0.45 * streak)
    col = np.where(spine[:, None], col * (1 - k)[:, None], col)
    # nostrils: two dark ovals on the flat disc front
    snt = M["SNT"]
    front = L.smooth(0.6, 0.9, N[:, 1])
    for sx in (0.065, -0.065):
        d = np.sqrt(((P[:, 0] - sx) / 0.035) ** 2 + ((P[:, 2] - 0.79) / 0.05) ** 2)
        k = front * L.smooth(1.0, 0.6, d)
        col = np.where(snt[:, None], col + (NOSTRIL - col) * k[:, None], col)
    return col


CFG = dict(fur=["FUR", "CRS"], ztop=2.0, legs=["LegFL", "LegFR", "LegBL", "LegBR"], cream=BELLY, belly=0.40,
           strokes=(26.0, 58.0, 0.24, 0.22, 0.12), ramps=["DRK", "SNT", "TSK"],
           eyes={"EYE": [(0.285, 1.48, 1.22)]}, marks=marks, roughness=0.95)
SHOTS = [("rest_three_quarter.png", "rest", (8.0, 7.0, 4.8), (0, 0.0, 1.0), 50),
         ("rest_side.png", "rest", (12.5, 0.0, 1.4), (0, -0.15, 1.0), 40),
         ("rest_front.png", "rest", (0.0, 11.5, 1.5), (0, 0.0, 1.0), 40),
         ("closeup_head.png", "rest", (2.6, 4.2, 2.0), (0, 1.6, 1.1), 50),
         ("closeup_back.png", "rest", (-3.2, -4.0, 3.2), (0, -0.8, 1.1), 50),
         ("player_distance.png", "rest", (24.0, 20.0, 14.0), (0, 0.0, 1.0), 50),
         ("eat_side.png", "eat", (12.5, 0.0, 1.4), (0, -0.15, 1.0), 40),
         ("tailUpSwish_back.png", "tailUpSwish", (-3.4, -4.8, 2.4), (0, -1.9, 1.0), 50),
         ("poseB_closeup_joints.png", "poseB", (3.2, 0.4, 1.4), (0.1, 0.2, 0.9), 50)]
KW = dict(ao_dist=0.6, freq=0.3, edge_w=0.03, edge_s=0.6, ao_s=0.5, seed=17, ss=2, bleed=14)
run(HERE, "Boar", 1024, TONES, EDGE_HL, EDGE_DK, region_of, CFG, SHOTS, KW)
