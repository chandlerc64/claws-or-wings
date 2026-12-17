"""make_textures_gothic.py - the texture sets the gothic dressing kit adds on top of the town kit's (plain Python 3 +
numpy + Pillow).  Reuses the town kit's pipeline and its CC0 Poly Haven scans (art/town/textures/src, fetched by
art/town/textures/fetch_scans.py) - every set is a levelled scan or a procedural map whose roughness is never flat.
Writes <Name>_Color/Normal/Roughness.png next to this file + texture_report.json.

  Limestone  tiling cold blue-grey limestone for curved / carved stone (pillar drums, piers, pots) - rock_face_03 scan
  Sacking    coarse burlap weave (sacks)
  Hay        straw bale / loose straw
  Banner     tattered heavy wool banner, faded deep oxblood with a dull border and a worn gold-thread raven; RGBA: torn, frayed hem and moth holes
  WaxOld     old tallow wax, yellowed and grimy (candles, drips, pools)
  SootStain  RGBA soot plume decal for the wall behind a brazier / lantern
  Moss       damp teal-green cushion moss (tufts in shaded joints, wall feet, rubble) - mossy_rock scan
"""
import os, sys, json
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TOWN_TEX = os.path.join(HERE, "..", "..", "town", "textures")
sys.path.insert(0, TOWN_TEX)
import make_textures as MT          # noqa: E402  (town pipeline; its scans live in TOWN_TEX/src)

MT.HERE = HERE                      # write into art/gothic/textures
N = MT.N


def sacking(rep):
    yy, xx = np.mgrid[0:N, 0:N] / N
    f = 64
    wx = np.sin(2 * np.pi * xx * f + MT.pnoise(N, 12, 11) * 1.5)
    wy = np.sin(2 * np.pi * yy * f + MT.pnoise(N, 12, 12) * 1.5)
    weave = np.where((np.floor(xx * f) + np.floor(yy * f)) % 2 == 0, np.abs(wx), np.abs(wy))
    slub = MT.pnoise(N, 90, 13, aniso=(1.0, 8.0)) * 0.5 + MT.pnoise(N, 90, 14, aniso=(8.0, 1.0)) * 0.5
    dirt = MT.smooth(-0.1, 0.6, MT.fbm(N, 4, 15, 4))
    base = MT.hexc("#6d604b")
    col = base[None, None] * (0.72 + 0.35 * weave[..., None] + 0.12 * slub[..., None])
    col = col * (1 - 0.45 * dirt[..., None]) + MT.hexc("#2a2620")[None, None] * 0.45 * dirt[..., None]
    h = weave * 0.6 + slub * 0.25
    MT.save("Sacking", col, h, 0.80 + 0.22 * slub + 0.14 * dirt - 0.10 * weave, 4.0, report=rep)


def hay(rep):
    acc = np.zeros((N, N)); colv = np.zeros((N, N))
    for k in range(6):
        st = MT.pnoise(N, 40 + 30 * k, 30 + k, aniso=(1.0, 22.0 + 6 * k))
        acc = np.maximum(acc, st); colv += st * (0.5 + 0.1 * k)
    tone = MT.fbm(N, 6, 40, 3)
    col = MT.mix(MT.hexc("#5a5236")[None, None], MT.hexc("#a08e5a")[None, None], np.clip(acc * 0.8 + 0.4, 0, 1)[..., None])
    col = col * (0.75 + 0.25 * tone[..., None])
    col = col * (1 - 0.35 * MT.smooth(0.2, 0.9, MT.fbm(N, 3, 41, 3))[..., None])          # grey, rained-on patches
    MT.save("Hay", col, acc, 0.82 + 0.16 * tone + 0.10 * acc, 3.0, report=rep)


def banner(rep):
    W, H = N, N
    yy, xx = np.mgrid[0:H, 0:W]
    y = yy / (H - 1.0); x = xx / (W - 1.0)
    wool = MT.pnoise(N, 160, 51, aniso=(1.0, 1.4)) * 0.5 + MT.fbm(N, 10, 52, 4) * 0.5
    fade = MT.smooth(0.0, 1.0, MT.fbm(N, 2, 53, 3) * 0.6 + 0.5)
    base = MT.mix(MT.hexc("#3c1614")[None, None], MT.hexc("#5c2a22")[None, None], fade[..., None])       # faded oxblood
    border = ((x < 0.07) | (x > 0.93)).astype(float) * (y < 0.86)
    col = MT.mix(base, MT.hexc("#5a5040")[None, None] * 0.8, border[..., None] * 0.85)                 # dull tarnished braid
    # the house device: a perched raven in tarnished gold thread, half worn away (ours: the Gilded Raven)
    from PIL import ImageDraw, ImageFilter
    m = Image.new("L", (W, H), 0); dr = ImageDraw.Draw(m)
    S = lambda pts: [(px * W, py * H) for px, py in pts]
    dr.ellipse(S([(0.33, 0.33), (0.66, 0.53)]), fill=255)                                            # body
    dr.ellipse(S([(0.56, 0.24), (0.69, 0.36)]), fill=255)                                            # head
    dr.polygon(S([(0.68, 0.28), (0.79, 0.315), (0.68, 0.335)]), fill=255)                             # beak
    dr.polygon(S([(0.38, 0.45), (0.20, 0.63), (0.29, 0.645), (0.45, 0.52)]), fill=255)                # tail
    dr.polygon(S([(0.40, 0.36), (0.30, 0.50), (0.56, 0.47)]), fill=200)                               # folded wing
    for lx in (0.48, 0.55):
        dr.line(S([(lx, 0.52), (lx - 0.01, 0.6)]), fill=255, width=max(2, W // 160))
    dr.line(S([(0.36, 0.605), (0.66, 0.605)]), fill=255, width=max(3, W // 110))                     # the branch
    dr.ellipse(S([(0.625, 0.275), (0.64, 0.29)]), fill=0)                                            # eye
    dev = np.asarray(m.filter(ImageFilter.GaussianBlur(W / 900))).astype(float) / 255.0
    worn = np.clip(0.55 + 0.6 * MT.fbm(N, 7, 60, 4), 0, 1) * (0.6 + 0.4 * (MT.pnoise(N, 220, 61, aniso=(1.0, 1.3)) > -0.2))
    col = MT.mix(col, MT.hexc("#7d6a42")[None, None] * (0.75 + 0.3 * wool[..., None]), (dev * worn * 0.85)[..., None])
    grime = MT.smooth(0.55, 1.0, y) * 0.55 + MT.smooth(0.3, 0.9, MT.fbm(N, 5, 54, 4)) * 0.25
    col = col * (1 - grime[..., None] * 0.6) * (0.8 + 0.3 * wool[..., None])
    # alpha: ragged torn hem (deep tears), frayed threads, moth holes and one rip
    edge = 0.80 + 0.07 * MT.pnoise(N, 7, 55)[0][None, :] + 0.06 * MT.pnoise(N, 23, 56)[0][None, :]
    tears = np.clip(MT.pnoise(N, 5, 57)[0], 0, 1)[None, :] * 0.16
    hem = edge - tears
    fray = (MT.pnoise(N, 300, 58, aniso=(1.0, 30.0)) > 0.25) & (y < hem + 0.06)
    a = ((y < hem) | fray).astype(float)
    holes = MT.smooth(0.62, 0.7, MT.fbm(N, 9, 59, 3)) * MT.smooth(0.3, 0.7, y)
    a = a * (1 - holes)
    rip = (np.abs(x - 0.34 - 0.03 * np.sin(y * 30)) < 0.006) & (y > 0.55)
    a[rip] = 0
    a[y < 0.015] = 1                                                                     # sleeve over the pole
    rgba = np.concatenate([np.clip(col, 0, 1), a[..., None]], -1)
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(HERE, "Banner_Color.png"))
    nm = MT.normal_from_height(wool * 0.5, 2.0)
    Image.fromarray((np.clip(nm, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(HERE, "Banner_Normal.png"))
    r = 0.80 + 0.2 * wool + 0.14 * grime
    Image.fromarray((np.clip(r, 0, 1) * 255).astype(np.uint8), "L").save(os.path.join(HERE, "Banner_Roughness.png"))
    rep["Banner"] = dict(alpha_mean=round(float(a.mean()), 3), rough_sd=round(float(r.std()), 3))
    print("Banner", rep["Banner"])


def soot_stain(rep):
    """SootStain: RGBA decal of the soot a brazier / lantern leaves on the wall behind it (image bottom = the flame,
    dense there, rising and spreading as a ragged plume)."""
    W, H = N, N
    yy, xx = np.mgrid[0:H, 0:W]
    y = 1 - yy / (H - 1.0); x = xx / (W - 1.0) - 0.5                       # y: 0 at the flame, 1 at the top
    wob = 0.06 * MT.pnoise(N, 4, 71)[:, :1] + 0.03 * MT.pnoise(N, 9, 72)[:, :1]
    width = 0.12 + 0.30 * y ** 0.8
    a = np.clip(1 - np.abs(x - wob) / width, 0, 1) ** 1.3 * (1 - y) ** 0.9
    a = a * (0.65 + 0.5 * MT.fbm(N, 6, 73, 4)) * (0.8 + 0.3 * MT.pnoise(N, 40, 74, aniso=(1.0, 5.0)))
    a = np.clip(a * 1.25, 0, 0.92)
    col = np.broadcast_to(MT.hexc("#0b0a0a")[None, None], (H, W, 3))
    Image.fromarray((np.concatenate([col, a[..., None]], -1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(HERE, "SootStain_Color.png"))
    Image.fromarray((np.clip(0.95 - 0.1 * a, 0, 1) * 255).astype(np.uint8), "L").save(os.path.join(HERE, "SootStain_Roughness.png"))
    rep["SootStain"] = dict(alpha_mean=round(float(a.mean()), 3))
    print("SootStain", rep["SootStain"])


def wax_old(rep):
    n1 = MT.fbm(N, 8, 61, 4); n2 = MT.pnoise(N, 40, 62)
    col = MT.mix(MT.hexc("#8c7c5e")[None, None], MT.hexc("#5e5240")[None, None], MT.smooth(-0.3, 0.6, n1)[..., None])
    col = col * (1 - 0.35 * MT.smooth(0.3, 0.9, MT.fbm(N, 4, 63, 3))[..., None])          # soot and dust
    MT.save("WaxOld", col, n1 * 0.4 + n2 * 0.1, 0.30 + 0.45 * MT.smooth(-0.2, 0.8, n1) + 0.12 * n2, 1.5, report=rep)


if __name__ == "__main__":
    rep = {}
    MT.tiling_from_scan("Limestone", "rock_face_03", "#5e646b", 0.19, 0.82, rep, sat=0.6, rough_widen=1.6)
    MT.tiling_from_scan("Moss", "mossy_rock", "#405e38", 0.24, 0.88, rep, sat=1.0, rough_widen=1.5)    # polish round: dark muted olive-green, only in joints / wall feet (7b: never neon)
    soot_stain(rep)
    sacking(rep); hay(rep); banner(rep); wax_old(rep)
    json.dump(rep, open(os.path.join(HERE, "texture_report.json"), "w"), indent=1)
