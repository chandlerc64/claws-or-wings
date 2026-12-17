"""Paint the remodelled Mouse: 1024 colour map + matte roughness map, Rook's lightkit painter + the shared fur hook.
Run after build_mouse.py:  blender -b --factory-startup --python-exit-code 1 -P paint_mouse.py
Same tones as models/Mouse/paint_mouse.py; ears pink inside with fur backs and rims, bare ringed tail, pale muzzle with
whisker-pad dots, soft dark ring round the eyes, cream belly. Marks are computed in world space, so they run straight
across cap seams (rule 2).
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from furpaint import run, L

TONES = {
    "FUR": [(0.15, 0.10, 0.11), (0.42, 0.30, 0.23), (0.70, 0.55, 0.42)],
    "PNK": [(0.46, 0.19, 0.25), (0.84, 0.48, 0.50), (0.99, 0.76, 0.72)],
    "EAR": [(0.46, 0.19, 0.25), (0.84, 0.48, 0.50), (0.99, 0.76, 0.72)],
    "TAL": [(0.40, 0.21, 0.24), (0.72, 0.46, 0.45), (0.90, 0.70, 0.64)],
    "EYE": [(0.06, 0.045, 0.07), (0.10, 0.08, 0.12), (0.26, 0.23, 0.31)],
    "WSK": [(0.55, 0.53, 0.52), (0.82, 0.80, 0.78), (0.96, 0.95, 0.93)],
}
EDGE_HL = {"FUR": 0.0, "PNK": 0.45, "EAR": 0.3, "TAL": 0.3, "EYE": 0.0, "WSK": 0.0}
EDGE_DK = {"FUR": 0.7, "PNK": 0.6, "EAR": 0.5, "TAL": 0.6, "EYE": 0.0, "WSK": 0.0}
CREAM = np.array((0.86, 0.75, 0.61))
EYE_C = (0.168, 0.73, 0.565)          # build_mouse.py
EAR_C = np.array((0.165, 0.60, 0.78)); EAR_N = np.array((0.45, 0.85, 0.12)); EAR_R = 0.15


def region_of(part, mat, centre):
    return {"Fur": "FUR", "Pink": "PNK", "Ear": "EAR", "Tail": "TAL", "Eye": "EYE", "Whisk": "WSK"}[mat.split("_")[-1]]


def marks(x):
    P, N, nz, col, c = x["P"], x["N"], x["nz"], x["col"], x["c"]
    m = x["masks"]
    sx = np.where(P[:, 0] >= 0, 1.0, -1.0)
    fur_c = x["fur_col"]("FUR")
    # ears: pink inside (deeper in the middle), fur on the back and round the rolled rim
    en = np.stack([sx * EAR_N[0], np.full_like(sx, EAR_N[1]), np.full_like(sx, EAR_N[2])], 1)
    en /= np.linalg.norm(en, axis=1, keepdims=True)
    ec = np.stack([sx * EAR_C[0], np.full_like(sx, EAR_C[1]), np.full_like(sx, EAR_C[2])], 1)
    d = P - ec; along = (d * en).sum(1); rad = np.linalg.norm(d - along[:, None] * en, axis=1)
    facing = (c["FN"] * en).sum(1)
    inner = np.array((0.60, 0.27, 0.31)) + (np.array((0.84, 0.50, 0.50)) - np.array((0.60, 0.27, 0.31))) * L.smooth(0.03, 0.12, rad)[:, None]
    inner = inner * (0.9 + 0.2 * L.smooth(-0.2, 0.8, nz))[:, None]
    furness = np.maximum(L.smooth(0.05, -0.35, facing), L.smooth(EAR_R - 0.008, EAR_R + 0.012, rad))
    col = np.where(m["EAR"][:, None], inner + (fur_c - inner) * furness[:, None], col)
    # bare tail: faint scale rings, a touch darker on top
    along_t = -P[:, 1] * 30.0
    ring = 1 - 0.10 * (1 - L.smooth(0.0, 0.16, np.abs(along_t - np.floor(along_t) - 0.5)))
    top = 1 - 0.10 * L.smooth(0.2, 0.9, nz)
    col = np.where(m["TAL"][:, None], col * (ring * top)[:, None], col)
    head = x["part"]("Head") & m["FUR"]
    # pale muzzle and chin
    muz = L.smooth(0.80, 0.90, P[:, 1]) * L.smooth(0.50, 0.43, P[:, 2]) * 0.55
    col = np.where(head[:, None], col + (CREAM * (1 + 0.6 * x["amp"])[:, None] - col) * muz[:, None], col)
    # whisker-pad dots: three rows of small dark dots on each side of the muzzle
    dots = np.zeros(len(P))
    for zz in (0.438, 0.452, 0.466):
        for yy in (0.885, 0.905, 0.925):
            q = np.array((0.0, yy, zz))
            dd = np.sqrt((np.abs(P[:, 0]) - (0.075 - (yy - 0.885) * 0.6)) ** 2 + (P[:, 1] - yy) ** 2 + (P[:, 2] - zz) ** 2)
            dots = np.maximum(dots, L.smooth(0.0075, 0.004, dd))
    col = np.where(head[:, None], col * (1 - 0.45 * dots)[:, None], col)
    # soft darker ring round each eye (reads as a big eye at distance)
    ecen = np.stack([sx * EYE_C[0], np.full_like(sx, EYE_C[1]), np.full_like(sx, EYE_C[2])], 1)
    de = np.linalg.norm(P - ecen, axis=1)
    col = np.where(head[:, None], col * (1 - 0.30 * L.smooth(0.10, 0.06, de))[:, None], col)
    return col


CFG = dict(fur=["FUR"], ztop=0.95, legs=["LegFL", "LegFR", "LegBL", "LegBR"], cream=CREAM, belly=0.62,
           ramps=["PNK"], eyes={"EYE": [EYE_C]}, marks=marks, roughness=0.95)
SHOTS = [("rest_three_quarter.png", "rest", (3.2, 2.6, 2.0), (0, -0.3, 0.35), 50),
         ("rest_side.png", "rest", (5.2, -0.4, 0.6), (0, -0.5, 0.45), 40),
         ("rest_front.png", "rest", (0.0, 4.6, 0.6), (0, 0.0, 0.45), 50),
         ("closeup_head.png", "rest", (1.25, 1.85, 0.95), (0, 0.65, 0.50), 50),
         ("closeup_back.png", "rest", (-1.3, -1.6, 1.4), (0, -0.5, 0.40), 50),
         ("player_distance.png", "rest", (11.0, 9.0, 6.5), (0, -0.3, 0.35), 50),
         ("poseA_tail_swish.png", "poseA", (2.4, -2.6, 1.8), (0, -1.0, 0.33), 45),
         ("poseB_three_quarter.png", "poseB", (3.2, 2.6, 2.0), (0, -0.3, 0.35), 50),
         ("poseA_closeup_joints.png", "poseA", (1.6, 0.9, 0.55), (0.05, 0.05, 0.25), 50)]
KW = dict(ao_dist=0.35, freq=0.4, edge_w=0.03, edge_s=0.6, ao_s=0.5, seed=7, ss=2, bleed=14)
run(HERE, "Mouse", 1024, TONES, EDGE_HL, EDGE_DK, region_of, CFG, SHOTS, KW)
