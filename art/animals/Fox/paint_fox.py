"""Paint the remodelled Fox: 1024 colour map + matte roughness map, Rook's lightkit painter + the shared fur hook.
Run after build_fox.py:  blender -b --factory-startup --python-exit-code 1 -P paint_fox.py
Same tones as models/Fox/paint_fox.py; marks moved to the new head/ears, plus a white tail tip.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from furpaint import run, L

TONES = {
    "FUR": [(0.30, 0.09, 0.06), (0.78, 0.35, 0.11), (0.98, 0.64, 0.33)],
    "WHT": [(0.46, 0.42, 0.44), (0.86, 0.82, 0.76), (0.98, 0.96, 0.91)],
    "DRK": [(0.05, 0.035, 0.04), (0.15, 0.10, 0.09), (0.32, 0.24, 0.22)],
    "EYE": [(0.05, 0.04, 0.05), (0.12, 0.08, 0.06), (0.30, 0.22, 0.14)],
}
EDGE_HL = {"FUR": 0.0, "WHT": 0.0, "DRK": 0.35, "EYE": 0.0}
EDGE_DK = {"FUR": 0.7, "WHT": 0.6, "DRK": 0.5, "EYE": 0.0}
WHITE = np.array((0.93, 0.90, 0.84))
DARK = np.array((0.13, 0.09, 0.08))


def region_of(part, mat, centre):
    return {"Fur": "FUR", "Pale": "WHT", "Dark": "DRK", "Eye": "EYE"}[mat.split("_")[-1]]


def marks(x):
    P, N, nz, col = x["P"], x["N"], x["nz"], x["col"]
    fur = x["masks"]["FUR"]
    amp = (1 + 0.6 * x["amp"])[:, None]
    # white chest and throat
    body = (x["part"]("Body1") | x["part"]("Body2")) & fur
    chest = L.smooth(-0.05, -0.45, nz) * L.smooth(-0.5, 0.2, P[:, 1])
    throat = L.smooth(0.45, 0.70, P[:, 1]) * L.smooth(0.1, 0.5, N[:, 1]) * L.smooth(1.18, 0.98, P[:, 2])
    col = np.where(body[:, None], col + (WHITE * amp - col) * np.clip(np.maximum(chest, throat), 0, 1)[:, None], col)
    # white jaw and muzzle underside
    head = x["part"]("Head") & fur
    jaw = np.clip(L.smooth(-0.05, -0.45, nz) + L.smooth(1.32, 1.24, P[:, 2]) * L.smooth(0.98, 1.12, P[:, 1]), 0, 1)
    col = np.where(head[:, None], col + (WHITE * amp - col) * jaw[:, None], col)
    # hip: fade the belly white out over the rear of Body2 so the orange thigh meets orange fur (no hard hip line)
    hip = x["part"]("Body2") & fur
    fade = L.smooth(-0.30, -0.58, P[:, 1]) * L.smooth(0.15, -0.35, nz) * 0.85
    col = np.where(hip[:, None], col + (x["fur_col"]("FUR") - col) * fade[:, None], col)
    # dark socks
    legs = (x["part"]("LegFL") | x["part"]("LegFR") | x["part"]("LegBL") | x["part"]("LegBR")) & fur
    col = np.where(legs[:, None], col + (DARK * amp - col) * L.smooth(0.52, 0.32, P[:, 2])[:, None], col)
    # ears: pale inside, black tips
    ears = (x["part"]("EarL") | x["part"]("EarR")) & fur
    inner = L.smooth(0.15, 0.5, N[:, 1]) * L.smooth(1.90, 1.74, P[:, 2]) * 0.85
    e = col + (WHITE * amp - col) * inner[:, None]
    e = e + (DARK - e) * L.smooth(1.84, 1.95, P[:, 2])[:, None]
    col = np.where(ears[:, None], e, col)
    # white tail tip (last ~0.25 studs of Tail3)
    tip = x["part"]("Tail3") & fur
    return np.where(tip[:, None], col + (WHITE * amp - col) * L.smooth(-1.74, -1.86, P[:, 1])[:, None], col)


CFG = dict(fur=["FUR", "WHT"], ztop=1.95, legs=["LegFL", "LegFR", "LegBL", "LegBR"], cream=WHITE, belly=0.55,
           ramps=["DRK"], eyes={"EYE": [(0.19, 1.02, 1.52)]}, marks=marks, roughness=0.95)
SHOTS = [("rest_three_quarter.png", "rest", (6.5, 5.6, 4.0), (0, -0.3, 1.0), 50),
         ("rest_side.png", "rest", (10.0, -0.3, 1.3), (0, -0.3, 1.0), 40),
         ("rest_front.png", "rest", (0.0, 9.0, 1.4), (0, 0.0, 1.0), 40),
         ("closeup_head.png", "rest", (2.4, 3.3, 2.0), (0, 1.0, 1.45), 50),
         ("closeup_back.png", "rest", (-2.6, -3.0, 2.8), (0, -0.6, 1.0), 50),
         ("player_distance.png", "rest", (20.0, 17.0, 12.0), (0, -0.3, 1.0), 50),
         ("eat_side.png", "eat", (10.0, -0.3, 1.3), (0, -0.3, 1.0), 40),
         ("tailUp_side.png", "tailUp", (10.0, -0.3, 1.3), (0, -0.3, 1.0), 40),
         ("poseB_closeup_joints.png", "poseB", (2.6, 0.3, 1.3), (0.1, 0.0, 0.9), 50),
         ("tailUpSwish_back.png", "tailUpSwish", (-3.2, -4.2, 2.6), (0, -1.3, 1.0), 50),
         ("poseB_closeup_tail.png", "poseB", (2.4, -2.6, 2.0), (0, -1.3, 0.9), 50)]
KW = dict(ao_dist=0.5, freq=0.3, edge_w=0.03, edge_s=0.6, ao_s=0.5, seed=13, ss=2, bleed=14)
run(HERE, "Fox", 1024, TONES, EDGE_HL, EDGE_DK, region_of, CFG, SHOTS, KW)
