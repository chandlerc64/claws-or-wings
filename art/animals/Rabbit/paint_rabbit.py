"""Paint the remodelled Rabbit: 1024 colour map + matte roughness map, Rook's lightkit painter + the shared fur hook.
Run after build_rabbit.py:  blender -b --factory-startup --python-exit-code 1 -P paint_rabbit.py
Same tones as models/Rabbit/paint_rabbit.py; adds a cream belly/chest, pale muzzle pads, a pale eye ring and a pale tail.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from furpaint import run, L

TONES = {
    "FUR": [(0.20, 0.13, 0.13), (0.50, 0.38, 0.29), (0.80, 0.68, 0.54)],
    "PAL": [(0.42, 0.37, 0.38), (0.80, 0.75, 0.68), (0.97, 0.94, 0.88)],
    "EAR": [(0.46, 0.19, 0.25), (0.82, 0.50, 0.52), (0.98, 0.76, 0.72)],
    "PNK": [(0.46, 0.19, 0.25), (0.84, 0.48, 0.50), (0.99, 0.76, 0.72)],
    "EYE": [(0.06, 0.045, 0.07), (0.10, 0.08, 0.12), (0.26, 0.23, 0.31)],
}
EDGE_HL = {"FUR": 0.0, "PAL": 0.0, "EAR": 0.3, "PNK": 0.45, "EYE": 0.0}
EDGE_DK = {"FUR": 0.7, "PAL": 0.45, "EAR": 0.5, "PNK": 0.6, "EYE": 0.0}
CREAM = np.array((0.90, 0.85, 0.76))
EAR_FRONT = np.array((0.0, 0.96, 0.28))
DARK_TIP = np.array((0.26, 0.19, 0.16))


def region_of(part, mat, centre):
    m = mat.split("_")[-1]
    if part.startswith("Ear"): return "EAR"
    return {"Fur": "FUR", "Pale": "PAL", "Pink": "PNK", "Eye": "EYE"}[m]


def marks(x):
    P, N, nz, col = x["P"], x["N"], x["nz"], x["col"]
    amp = (1 + 0.5 * x["amp"])[:, None]
    head = x["part"]("Head") & x["masks"]["FUR"]
    # cream muzzle and chin
    muzzle = np.clip(L.smooth(0.98, 1.10, P[:, 1]) * L.smooth(1.08, 0.96, P[:, 2]) + L.smooth(-0.1, -0.5, nz) * L.smooth(0.7, 0.9, P[:, 1]), 0, 1)
    col = np.where(head[:, None], col + (CREAM * amp - col) * (0.85 * muzzle)[:, None], col)
    # pale ring round each eye (reads at distance)
    for sx in (1, -1):
        d = np.linalg.norm(P - np.array((sx * 0.255, 0.86, 1.14)), axis=1)
        ring = L.smooth(0.13, 0.085, d) * 0.7
        col = np.where(head[:, None], col + (CREAM * amp - col) * ring[:, None], col)
    # cream throat/chest
    body = x["part"]("Body1") & x["masks"]["FUR"]
    chest = L.smooth(0.25, 0.55, P[:, 1]) * L.smooth(0.85, 0.55, P[:, 2]) * L.smooth(-0.2, 0.4, N[:, 1])
    col = np.where(body[:, None], col + (CREAM * amp - col) * (0.8 * chest)[:, None], col)
    # ears: fur on the back and rim, pink inside, dark rim at the tip (crosses the cap)
    ear = x["masks"]["EAR"]
    facing = N @ EAR_FRONT
    inner = L.smooth(0.15, 0.55, facing) * L.smooth(2.02, 1.80, P[:, 2])
    pk = np.array((0.66, 0.30, 0.34)) + (np.array((0.86, 0.52, 0.54)) - np.array((0.66, 0.30, 0.34))) * L.smooth(1.4, 1.8, P[:, 2])[:, None]
    e = x["fur_col"]("FUR") + (pk - x["fur_col"]("FUR")) * inner[:, None]
    e = e + (DARK_TIP * amp - e) * (0.75 * L.smooth(2.00, 2.14, P[:, 2]))[:, None]
    return np.where(ear[:, None], e, col)


CFG = dict(fur=["FUR", "PAL"], ztop=1.35, legs=["LegFL", "LegFR", "LegBL", "LegBR"], cream=CREAM, belly=0.62,
           ramps=["PNK"], eyes={"EYE": [(0.255, 0.86, 1.14)]}, marks=marks, roughness=0.95)
SHOTS = [("rest_three_quarter.png", "rest", (5.0, 4.2, 3.0), (0, 0.0, 0.95), 50),
         ("rest_side.png", "rest", (7.5, 0.0, 1.1), (0, 0.05, 1.0), 40),
         ("rest_front.png", "rest", (0.0, 7.5, 1.2), (0, 0.0, 1.05), 40),
         ("closeup_head.png", "rest", (2.0, 2.6, 1.9), (0, 0.85, 1.3), 50),
         ("closeup_back.png", "rest", (-2.0, -2.4, 2.2), (0, -0.4, 0.8), 50),
         ("player_distance.png", "rest", (16.0, 13.0, 9.0), (0, 0.0, 0.8), 50),
         ("poseA_three_quarter.png", "poseA", (5.0, 4.2, 3.0), (0, 0.0, 0.95), 50),
         ("poseA_tail_swing_back.png", "poseA", (-1.6, -2.6, 1.6), (0, -0.6, 0.75), 50),
         ("poseB_closeup_joints.png", "poseB", (2.2, 0.6, 1.0), (0.1, 0.0, 0.65), 50)]
KW = dict(ao_dist=0.45, freq=0.35, edge_w=0.03, edge_s=0.6, ao_s=0.5, seed=11, ss=2, bleed=14)
run(HERE, "Rabbit", 1024, TONES, EDGE_HL, EDGE_DK, region_of, CFG, SHOTS, KW)
