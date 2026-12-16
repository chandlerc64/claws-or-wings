"""Paint the Wolf: 1024 colour map + matte roughness map, Rook's lightkit painter + the shared fur hook.
Run after build_wolf.py:  blender -b --factory-startup --python-exit-code 1 -P paint_wolf.py
Tawny-grey flanks under a strong charcoal saddle (back, shoulders, tail top), a darker cap between the ears, a pale
mask (muzzle sides, chin, eyebrow spots, cheeks), cream throat/belly, ears pale inside with dark backs, dark tail tip
blended over the cap, amber eyes with a dark pupil. Legs: one lengthwise tone so no seam line shows on the shins.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kit"))
from furpaint import run, L

S = 1.45
TONES = {
    "FUR": [(0.20, 0.18, 0.16), (0.55, 0.51, 0.45), (0.79, 0.76, 0.70)],   # tawny grey
    "WHT": [(0.48, 0.44, 0.38), (0.86, 0.82, 0.72), (0.97, 0.95, 0.88)],
    "DRK": [(0.05, 0.045, 0.045), (0.14, 0.13, 0.13), (0.30, 0.28, 0.27)],
    "EYE": [(0.30, 0.16, 0.02), (0.72, 0.48, 0.10), (0.95, 0.75, 0.30)],
}
EDGE_HL = {"FUR": 0.0, "WHT": 0.0, "DRK": 0.35, "EYE": 0.0}
EDGE_DK = {"FUR": 0.7, "WHT": 0.6, "DRK": 0.5, "EYE": 0.0}
CREAM = np.array((0.88, 0.84, 0.74))
CHAR = np.array((0.11, 0.105, 0.10))
DARK = np.array((0.085, 0.08, 0.08))
EYE_C = np.array((0.215, 1.05, 1.49)) * S
TAIL_P0 = np.array((0.0, -0.86, 1.06)) * S
TAIL_D = np.array((0.0, -1.0, -0.95)) / np.linalg.norm((0.0, -1.0, -0.95))


def region_of(part, mat, centre):
    return {"Fur": "FUR", "Pale": "WHT", "Dark": "DRK", "Eye": "EYE"}[mat.split("_")[-1]]


def mix(col, target, w, m):
    w = np.broadcast_to(np.clip(w, 0, 1), (len(col),))
    return np.where(m[:, None], col + (target - col) * w[:, None], col)


def blob(P, c, r):
    return L.smooth(r, 0.45 * r, np.linalg.norm(P - np.asarray(c), axis=1))


def marks(x):
    P, N, nz, col = x["P"], x["N"], x["nz"], x["col"]
    fur = x["masks"]["FUR"]
    amp = (1 + 0.6 * x["amp"])[:, None]
    part = x["part"]
    body = (part("Body1") | part("Body2")) & fur
    tail = (part("Tail1") | part("Tail2") | part("Tail3")) & fur
    head = part("Head") & fur
    legs = (part("LegFL") | part("LegFR") | part("LegBL") | part("LegBR")) & fur
    # legs: one lengthwise ramp (paler low, a touch darker at the top) painted straight over any UV seam
    col = mix(col, x["fur_col"]("FUR", 0.10), 0.85, legs)
    col = mix(col, CREAM * amp, 0.35 * L.smooth(0.55 * S, 0.25 * S, P[:, 2]) * L.smooth(-0.2, 0.5, N[:, 1]), legs)
    # leg tops take the pale underside colour over ~0.15 studs so the leg/body line carries no colour step
    fl = part("LegFL") | part("LegFR")
    col = mix(col, CREAM * amp, 0.75 * L.smooth(0.54 * S, 0.66 * S, P[:, 2]), legs & fl)
    col = mix(col, CREAM * amp, 0.55 * L.smooth(0.74 * S, 0.86 * S, P[:, 2]) * L.smooth(0.2, -0.4, N[:, 0] * np.sign(P[:, 0])), legs & ~fl)
    # strong charcoal saddle: back, shoulders and the top of the ruff, fading down into the tawny flanks
    saddle = L.smooth(0.05, 0.60, nz) * L.smooth(-1.05 * S, -0.75 * S, P[:, 1])
    # the head's ruff (y < ~0.8 S) crosses Body1, so it takes the BODY's rules (saddle by normal, pale front by
    # position) with a 0.14 S ramp: where the two shells intersect they carry the same colour, no torn edge
    ruff = head & (P[:, 1] < 0.95 * S)
    wr = np.where(body, 1.0, np.where(ruff, L.smooth(0.88 * S, 0.74 * S, P[:, 1]), 0.0))
    col = mix(col, CHAR * amp, 0.92 * saddle * wr, body | ruff)
    ruff_top = L.smooth(0.10, 0.65, nz) * L.smooth(0.45 * S, 0.70 * S, P[:, 1]) * L.smooth(0.92 * S, 0.80 * S, P[:, 1])
    col = mix(col, CHAR * amp, 0.85 * ruff_top * L.smooth(1.20 * S, 1.45 * S, P[:, 2]), head)
    # tail top: by height above the tail axis (not by normal, which flips at each ball joint and painted bands)
    up = np.array((0.0, -TAIL_D[2], TAIL_D[1])); up = up if up[2] > 0 else -up
    off = ((P - TAIL_P0) * up).sum(1)
    col = mix(col, CHAR * amp, 0.85 * L.smooth(-0.05 * S, 0.20 * S, off), tail)
    # cream throat and chest
    # by position (not normal) so it meets the head's bib with no edge; every ramp spans >= 0.15 studs
    pale_front = L.smooth(0.25 * S, 0.50 * S, P[:, 1]) * L.smooth(1.26 * S, 1.04 * S, P[:, 2]) * L.smooth(0.40 * S, 0.22 * S, np.abs(P[:, 0]))
    col = mix(col, CREAM * amp, pale_front * wr, body | ruff)
    # darker cap between the ears and down the forehead to the stop
    cap = L.smooth(0.55, 0.90, nz) * L.smooth(0.80 * S, 0.90 * S, P[:, 1]) * L.smooth(1.16 * S, 1.06 * S, P[:, 1]) * L.smooth(0.20 * S, 0.08 * S, np.abs(P[:, 0]))
    col = mix(col, CHAR * amp, 0.80 * cap, head)
    # pale mask: muzzle sides, chin, cheeks under the eyes and an eyebrow spot over each eye
    muzzle = L.smooth(1.10 * S, 1.22 * S, P[:, 1]) * L.smooth(0.60, 0.05, nz)
    cheek = L.smooth(1.34 * S, 1.22 * S, P[:, 2]) * L.smooth(0.74 * S, 0.88 * S, P[:, 1])   # in front of the ruff only
    bib = np.zeros(len(P))   # the bib now comes from pale_front, shared with the chest
    chin = L.smooth(-0.2, -0.6, nz) * L.smooth(0.85 * S, 1.00 * S, P[:, 1])
    brows = np.maximum(blob(P, (0.14 * S, 1.03 * S, 1.60 * S), 0.05 * S), blob(P, (-0.14 * S, 1.03 * S, 1.60 * S), 0.05 * S))
    col = mix(col, CREAM * amp, np.maximum.reduce([muzzle, cheek, bib, chin, 0.55 * brows]), head)
    # ears: pale inside, dark backs and rims
    ears = (part("EarL") | part("EarR")) & fur
    inner = L.smooth(0.10, 0.50, N[:, 1]) * L.smooth(2.62, 2.42, P[:, 2])
    col = mix(col, CREAM * amp, 0.85 * inner, ears)
    col = mix(col, DARK, np.maximum(L.smooth(0.0, -0.45, N[:, 1]) * 0.75, L.smooth(2.52, 2.66, P[:, 2])), ears)
    # dark tail tip: by distance along the tail line, so it blends across the end cap
    s = ((P - TAIL_P0) * TAIL_D).sum(1) / S
    col = mix(col, DARK * amp, L.smooth(0.77, 1.10, s), tail)   # fades in over the last 30% of the tail
    # amber eyes: dark pupil facing front-out
    eye = x["masks"]["EYE"]
    sx = np.where(P[:, 0] >= 0, 1.0, -1.0)
    C = np.stack([sx * EYE_C[0], np.full_like(sx, EYE_C[1]), np.full_like(sx, EYE_C[2])], 1)
    ax = np.stack([sx, np.full_like(sx, 0.75), np.full_like(sx, 0.12)], 1)
    ax /= np.linalg.norm(ax, axis=1, keepdims=True)
    d = P - C; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    col = mix(col, np.array((0.06, 0.045, 0.04)), L.smooth(0.80, 0.90, (d * ax).sum(1)), eye)
    return col


CFG = dict(fur=["FUR", "WHT"], ztop=2.70, legs=["LegFL", "LegFR", "LegBL", "LegBR"], cream=CREAM, belly=0.60,
           ramps=["DRK"], eyes={"EYE": [tuple(EYE_C)]}, marks=marks, roughness=0.95)
k = S
SHOTS = [("rest_three_quarter.png", "rest", (6.5 * k, 5.6 * k, 4.0 * k), (0, -0.3 * k, 1.0 * k), 50),
         ("rest_side.png", "rest", (10.0 * k, -0.3 * k, 1.3 * k), (0, -0.3 * k, 1.0 * k), 40),
         ("closeup_head.png", "rest", (2.4 * k, 3.3 * k, 2.0 * k), (0, 1.0 * k, 1.40 * k), 50),
         ("closeup_back.png", "rest", (-2.6 * k, -3.0 * k, 2.8 * k), (0, -0.6 * k, 1.0 * k), 50),
         ("tailUpSwish_back.png", "tailUpSwish", (-3.2 * k, -4.2 * k, 2.6 * k), (0, -1.3 * k, 0.9 * k), 50),
         ("poseB_closeup_tail.png", "poseB", (2.6 * k, -3.0 * k, 2.0 * k), (0, -1.4 * k, 0.8 * k), 50),
         ("poseB_closeup_joints.png", "poseB", (2.6 * k, 0.3 * k, 1.3 * k), (0.1 * k, 0.0, 0.9 * k), 50),
         ("eat_side.png", "eat", (10.0 * k, -0.3 * k, 1.3 * k), (0, -0.3 * k, 1.0 * k), 40),
         ("player_distance.png", "rest", (20.0 * k, 17.0 * k, 12.0 * k), (0, -0.3 * k, 1.0 * k), 50)]
KW = dict(ao_dist=0.7, freq=0.3, edge_w=0.03, edge_s=0.6, ao_s=0.5, seed=17, ss=2, bleed=14)
run(HERE, "Wolf", 1024, TONES, EDGE_HL, EDGE_DK, region_of, CFG, SHOTS, KW)
