"""make_textures.py - painterly PBR texture library for the Hollowmere town kit (Dark Fantasy 3).

All textures are generated here from noise (no downloaded or third-party images).
Two kinds:
  * tiling sets (1024, seamless): Mortar, Timber, Wood, Plaster, Iron, Dirt, Felt, Cloth, Soot, Thatch
  * cell atlases (1024 = 4x4 cells of 256): StoneAtlas, CobbleAtlas, TerracottaAtlas, SlateAtlas.
    Every stone / cobble / shingle in the meshes is UV'd into ONE cell, so each gets its own tone,
    lighter worn edges, darker pits and (stone, cobble) moss on its upper rim - the painterly MMO look.
Each set writes <Name>_Color.png (sRGB), <Name>_Normal.png (OpenGL, +Y up, as Roblox expects),
<Name>_Roughness.png and, for metals, <Name>_Metalness.png.  Plus Sign_Color.png (tavern sign board).

usage: python make_textures.py            (writes next to this file)
"""
import os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
N = 1024
rng_global = np.random.default_rng(1)


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


# ---------------------------------------------------------------- noise (periodic -> seamless)
def pnoise(n, freq, seed, aniso=(1.0, 1.0)):
    """Band-limited periodic noise in [-1, 1]-ish; freq = features per tile."""
    r = np.random.default_rng(seed)
    white = r.standard_normal((n, n))
    # aniso = stretch: a bigger value makes features longer along that axis
    fy = np.fft.fftfreq(n)[:, None] * n * aniso[1]
    fx = np.fft.fftfreq(n)[None, :] * n * aniso[0]
    f = np.sqrt(fx ** 2 + fy ** 2)
    filt = np.exp(-(f / max(freq, 1e-3)) ** 2)
    out = np.real(np.fft.ifft2(np.fft.fft2(white) * filt))
    out /= (np.abs(out).max() + 1e-9)
    return out


def fbm(n, freq, seed, octaves=5, gain=0.5, aniso=(1.0, 1.0)):
    acc = np.zeros((n, n)); amp = 1.0; tot = 0
    for o in range(octaves):
        acc += amp * pnoise(n, freq * (2 ** o), seed + o * 17, aniso)
        tot += amp; amp *= gain
    return acc / tot


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength
    # image rows go down; OpenGL normal map: green = +Y (up in texture space) -> flip dy
    nx, ny, nz = -dx, dy, np.ones_like(h)
    l = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    return np.stack([nx / l, ny / l, nz / l], -1) * 0.5 + 0.5


def save(name, col, height, rough, nstr, metal=None, report=None):
    col = np.clip(col, 0, 1)
    Image.fromarray((col * 255 + 0.5).astype(np.uint8)).save(os.path.join(HERE, f"{name}_Color.png"))
    nm = normal_from_height(height, nstr)
    Image.fromarray((nm * 255 + 0.5).astype(np.uint8)).save(os.path.join(HERE, f"{name}_Normal.png"))
    r = np.clip(rough, 0.04, 1)
    Image.fromarray((r * 255 + 0.5).astype(np.uint8), "L").save(os.path.join(HERE, f"{name}_Roughness.png"))
    if metal is not None:
        Image.fromarray((np.clip(metal, 0, 1) * 255 + 0.5).astype(np.uint8), "L").save(
            os.path.join(HERE, f"{name}_Metalness.png"))
    lum = (col * [0.2126, 0.7152, 0.0722]).sum(-1)
    info = dict(lum_mean=round(float(lum.mean()), 3), lum_min=round(float(lum.min()), 3),
                lum_max=round(float(lum.max()), 3), rough_mean=round(float(r.mean()), 3),
                rough_sd=round(float(r.std()), 3), nan=bool(np.isnan(col).any()))
    if report is not None:
        report[name] = info
    print(name, info)


def mix(a, b, t):
    t = t[..., None] if np.ndim(t) == 2 else t
    return a * (1 - t) + b * t


def tint(base_hex, var):
    return hexc(base_hex)[None, None, :] * (1 + var[..., None])


# ---------------------------------------------------------------- cell atlases
def cell_atlas(name, tones, seed, kind, report):
    """4x4 cells of 256.  kind: stone | cobble | terracotta | slate."""
    C = 256
    col = np.zeros((N, N, 3)); hgt = np.zeros((N, N)); rgh = np.zeros((N, N))
    yy, xx = np.mgrid[0:C, 0:C] / (C - 1.0)
    edge = np.minimum.reduce([xx, 1 - xx, yy, 1 - yy])           # 0 at cell border, 0.5 centre
    r = np.random.default_rng(seed)
    moss_a, moss_b = hexc("#2F8F6A"), hexc("#4FB38A")
    for i in range(16):
        cy, cx = divmod(i, 4)
        s = seed + i * 101
        base = hexc(tones[i % len(tones)]) * r.uniform(0.86, 1.14)
        n1 = fbm(C, 6, s, 4); n2 = fbm(C, 24, s + 5, 3); n3 = pnoise(C, 60, s + 9)
        if kind in ("stone", "cobble"):
            dome = smooth(0.0, 0.32 if kind == "stone" else 0.45, edge)            # pillowed face
            h = dome * 0.8 + n1 * 0.25 + n2 * 0.12 + n3 * 0.04
            pits = smooth(0.35, 0.65, -n2 + n3 * 0.3)                          # dark pits
            rim = 1 - smooth(0.0, 0.12, edge)                                  # worn light edges
            v = 1 + n1 * 0.16 + n2 * 0.10 + rim * 0.38 - pits * 0.30
            c = base[None, None, :] * v[..., None]
            # warm/cool painterly hue drift across the face
            c = c * (1 + np.stack([n1 * 0.06, -n1 * 0.02, -n1 * 0.06], -1))
            # moss creeping over the upper rim and down the joints (image row 0 = top of the stone)
            mreach = 0.22 if kind == "stone" else 0.3
            mm = smooth(mreach, 0.0, yy + n1 * 0.10 - 0.02) * smooth(-0.1, 0.35, n2 + 0.2)
            mm = np.maximum(mm, (1 - smooth(0.0, 0.07, edge)) * smooth(0.1, 0.5, n1 + 0.25) * 0.8)
            if r.random() < 0.35:
                mm = np.maximum(mm, smooth(0.25, 0.6, n1) * 0.7)                # mossy stone
            mosscol = mix(moss_a[None, None, :], moss_b[None, None, :], smooth(-0.3, 0.5, n3))
            c = mix(c, mosscol * (0.8 + 0.3 * n2[..., None]), mm * 0.85)
            h = h + mm * 0.08
            ro = 0.82 + n2 * 0.06 - rim * 0.10 + mm * 0.12
            if kind == "cobble":
                ro = ro - dome * 0.18                                          # polished by feet / moonlight
        else:  # shingles: image row 0 = top (under the course above), bottom row = exposed butt edge
            grain = pnoise(C, 40, s + 3, aniso=(1.0, 5.0))
            h = n1 * 0.2 + grain * 0.15 - smooth(0.80, 1.0, yy) * 0.3
            rim = 1 - smooth(0.0, 0.08, edge)
            v = 1 + n1 * 0.14 + grain * 0.08 + rim * 0.25 - smooth(0.85, 1.0, yy) * 0.25
            c = base[None, None, :] * v[..., None]
            lichen = smooth(0.45, 0.7, n2 + n1 * 0.3)
            lc = hexc("#8C9A5A") if kind == "terracotta" else hexc("#5E7F72")
            c = mix(c, lc[None, None, :] * (0.8 + 0.3 * n3[..., None]), lichen * (0.55 if r.random() < 0.5 else 0.25))
            if r.random() < 0.3:
                mm = smooth(0.2, 0.6, n1) * smooth(0.4, 0.0, yy)
                c = mix(c, moss_a[None, None, :], mm * 0.6)
            ro = 0.78 + n2 * 0.07 - rim * 0.05 + lichen * 0.1
            if kind == "slate":
                ro = ro - 0.12
        sl = (slice(cy * C, (cy + 1) * C), slice(cx * C, (cx + 1) * C))
        col[sl] = c; hgt[sl] = h; rgh[sl] = ro
    save(name, col, hgt, rgh, 6.0 if kind in ("stone", "cobble") else 4.0, report=report)


# ---------------------------------------------------------------- tiling sets
def mortar(report):
    n1 = fbm(N, 5, 11); n2 = fbm(N, 30, 12, 4); n3 = pnoise(N, 120, 13)
    base = mix(hexc("#3a3833")[None, None], hexc("#2a2a26")[None, None], smooth(-0.4, 0.4, n2))
    moss = smooth(-0.15, 0.25, n1 + n2 * 0.4)
    mosscol = mix(hexc("#235f49")[None, None], hexc("#4FB38A")[None, None], smooth(0.0, 0.6, n2 + n3 * 0.3))
    col = mix(base * (1 + n3[..., None] * 0.1), mosscol, moss * 0.9)
    h = n2 * 0.5 + n3 * 0.2 + moss * 0.3
    save("Mortar", col, h, 0.9 + n2 * 0.05, 3.0, report=report)


def wood(name, dark, light, seed, report, planks=0):
    # grain runs along U (x).  planks>0 bakes board joints along V for flat panels.
    g1 = fbm(N, 6, seed, 4, aniso=(8.0, 1.0)); g2 = pnoise(N, 160, seed + 1, aniso=(12.0, 1.0))
    rings = np.sin((np.arange(N)[:, None] / N * 48 + g1 * 2.2) * np.pi) * 0.5 + 0.5
    knots = smooth(0.62, 0.9, fbm(N, 6, seed + 3, 3))
    v = rings * 0.55 + g2 * 0.25 + g1 * 0.3
    col = mix(hexc(dark)[None, None], hexc(light)[None, None], smooth(-0.3, 1.0, v))
    col = mix(col, hexc(dark)[None, None] * 0.6, knots * 0.7)
    cracks = smooth(0.86, 0.97, np.abs(pnoise(N, 90, seed + 7, aniso=(25.0, 1.0))))
    col = col * (1 - cracks[..., None] * 0.45)
    h = v * 0.3 - cracks * 0.6 - knots * 0.1
    if planks:
        y = (np.arange(N)[:, None] * planks / N) % 1.0
        joint = 1 - smooth(0.0, 0.025, np.minimum(y, 1 - y))
        joint = np.broadcast_to(joint, (N, N))
        col = col * (1 - joint[..., None] * 0.55); h = h - joint * 1.0
    save(name, col, h, 0.7 + g2 * 0.08 + cracks * 0.15, 3.5, report=report)


def plaster(report):
    n1 = fbm(N, 4, 31); n2 = fbm(N, 40, 32, 4); n3 = pnoise(N, 200, 33)
    col = mix(hexc("#9a8662")[None, None], hexc("#c2ad84")[None, None], smooth(-0.5, 0.6, n1 + n2 * 0.3))
    stain = smooth(0.2, 0.7, fbm(N, 3, 34, 3))
    col = mix(col, hexc("#5f5644")[None, None], stain * 0.45) * (1 + n3[..., None] * 0.05)
    save("Plaster", col, n2 * 0.4 + n3 * 0.15, 0.9 + n2 * 0.04, 2.2, report=report)


def iron(report):
    n1 = fbm(N, 6, 41); n2 = fbm(N, 40, 42, 4)
    rust = smooth(0.25, 0.65, n1 + n2 * 0.3)
    col = mix(hexc("#2b2c30")[None, None] * (1 + n2[..., None] * 0.15), hexc("#6b3a22")[None, None], rust * 0.7)
    metal = 1 - rust * 0.9
    save("Iron", col, n2 * 0.4 + rust * 0.3, 0.55 + rust * 0.35 + n2 * 0.05, 2.5, metal=metal, report=report)


def dirt(report):
    n1 = fbm(N, 6, 51); n2 = fbm(N, 50, 52, 4)
    col = mix(hexc("#2e2721")[None, None], hexc("#4a3f33")[None, None], smooth(-0.4, 0.5, n2))
    moss = smooth(0.0, 0.4, n1)
    col = mix(col, hexc("#2a6e52")[None, None] * (0.8 + 0.4 * n2[..., None]), moss * 0.6)
    save("Dirt", col, n2 * 0.6, 0.95 + n2 * 0.03, 3.0, report=report)


def felt(report):
    n2 = pnoise(N, 300, 61); n1 = fbm(N, 4, 62, 3)
    col = hexc("#1f4a36")[None, None] * (1 + n2[..., None] * 0.08 + n1[..., None] * 0.1)
    save("Felt", np.broadcast_to(col, (N, N, 3)).copy(), n2 * 0.2, 0.97 + n2 * 0.02, 1.0, report=report)


def cloth(report):
    x = np.arange(N)[None, :]; y = np.arange(N)[:, None]
    weave = (np.sin(x / N * 2 * np.pi * 180) * np.sin(y / N * 2 * np.pi * 180)) * 0.5
    n1 = fbm(N, 4, 71, 3)
    col = hexc("#4a1f5c")[None, None] * (1 + weave[..., None] * 0.12 + n1[..., None] * 0.15)
    save("Cloth", np.broadcast_to(col, (N, N, 3)).copy(), weave * 0.3 + n1 * 0.2, 0.9 + n1 * 0.04, 1.5, report=report)


def soot(report):
    n1 = fbm(N, 5, 81); n2 = fbm(N, 40, 82, 4)
    col = hexc("#1a1716")[None, None] * (1 + n1[..., None] * 0.3 + n2[..., None] * 0.2)
    save("Soot", np.broadcast_to(col, (N, N, 3)).copy(), n2 * 0.4, 0.95 + n2 * 0.03, 2.5, report=report)


def wax(report):
    n1 = fbm(N, 4, 91, 3)
    col = hexc("#d9c9a3")[None, None] * (1 + n1[..., None] * 0.06)
    save("Wax", np.broadcast_to(col, (N, N, 3)).copy(), n1 * 0.2, 0.55 + n1 * 0.05, 1.0, report=report)


# ---------------------------------------------------------------- the tavern sign (real content, not a blank board)
def sign(report):
    W, H = 1024, 512
    n = fbm(1024, 6, 101, 4, aniso=(8.0, 1.0))[:H, :W]
    g = np.sin((np.arange(H)[:, None] / H * 18 + n * 5) * np.pi) * 0.5 + 0.5
    col = mix(hexc("#2a1c13")[None, None], hexc("#4d3524")[None, None], g * 0.7 + n * 0.3)
    im = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    gold, gold_d = (214, 168, 74), (120, 86, 30)
    d.rectangle([18, 18, W - 19, H - 19], outline=gold_d, width=10)
    d.rectangle([30, 30, W - 31, H - 31], outline=gold, width=4)
    # raven perched on a branch, wings raised (hand-placed polygons in board pixels)
    def P(pts, dx=0, dy=0): return [(x + dx, y + dy) for x, y in pts]
    branch = [(250, 360), (780, 350), (784, 362), (254, 372)]
    body = [(400, 262), (450, 240), (520, 238), (590, 255), (640, 285), (660, 310), (630, 330), (560, 340),
            (490, 336), (440, 318), (410, 292)]
    head = [(412, 268), (392, 244), (398, 218), (424, 204), (452, 208), (466, 230), (455, 252)]
    beak = [(400, 214), (322, 236), (330, 244), (398, 240)]
    tail = [(640, 300), (740, 336), (748, 316), (762, 344), (720, 346), (650, 330)]
    wingL = [(470, 245), (430, 200), (380, 165), (340, 150), (372, 175), (330, 172), (380, 200), (345, 205),
             (420, 232), (450, 255)]
    wingR = [(470, 245), (520, 190), (590, 150), (680, 125), (650, 150), (720, 140), (680, 170), (740, 172),
             (680, 200), (720, 210), (640, 230), (590, 262), (520, 262)]
    legs = [(505, 336), (500, 352), (508, 352), (515, 336), (540, 338), (538, 352), (546, 352), (550, 338)]
    for poly in (branch, wingR, tail, body, head, beak):
        d.polygon(P(poly, 7, 7), fill=(20, 14, 10))
    d.polygon(branch, fill=(92, 64, 40), outline=(40, 28, 18))
    for poly in (wingR, tail, body, head, beak):
        d.polygon(poly, fill=gold, outline=gold_d)
    d.line(legs[:4], fill=gold_d, width=4); d.line(legs[4:], fill=gold_d, width=4)
    for fx_ in ((650, 170, 580, 245), (700, 168, 600, 250)):
        d.line(fx_, fill=gold_d, width=3)                                          # feather lines
    d.ellipse([414, 220, 426, 232], fill=(30, 20, 12))                           # eye
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 70)
    except OSError:
        f = ImageFont.load_default()
    for txt, y in (("THE GILDED", 50), ("RAVEN", 395)):
        tw = d.textlength(txt, font=f)
        d.text(((W - tw) / 2 + 4, y + 4), txt, font=f, fill=(20, 14, 10))
        d.text(((W - tw) / 2, y), txt, font=f, fill=gold)
    im = im.filter(ImageFilter.SMOOTH)
    im.save(os.path.join(HERE, "Sign_Color.png"))
    report["Sign"] = dict(size=[W, H])
    print("Sign", report["Sign"])



# ================================================================ scan-based sets (photo-real lane, 2026-12-17)
SRC = os.path.join(HERE, "src")


def load_scan(sid, size=None):
    d = os.path.join(SRC, sid)
    def rd(k, mode):
        for ext in ("jpg", "png"):
            f = os.path.join(d, f"{k}.{ext}")
            if os.path.exists(f):
                im = Image.open(f).convert(mode)
                if size:
                    im = im.resize((size, size), Image.LANCZOS)
                return np.asarray(im).astype(np.float64) / 255.0
        return None
    return dict(col=rd("col", "RGB"), nrm=rd("nrm", "RGB"), rgh=rd("rgh", "L"), ao=rd("ao", "L"))


def lum(c):
    return (c * [0.2126, 0.7152, 0.0722]).sum(-1)


def level(col, target_hex, mean_lum, sat=1.0, keep=1.0):
    """recolour a scan toward a palette colour: keep its detail (luminance ratio), set mean luminance."""
    L = lum(col)
    detail = (L / (L.mean() + 1e-6)) ** keep
    hi = np.maximum(detail - 1, 0)
    detail = np.where(detail > 1, 1 + hi / (1 + hi * 1.5), detail)     # soft knee: no blown lichen spots
    tgt = hexc(target_hex)
    tgt = tgt / (lum(tgt[None, None])[0, 0] + 1e-6) * mean_lum
    chroma = col / (L[..., None] + 1e-6)                    # scan's own hue variation
    chroma = chroma / chroma.reshape(-1, 3).mean(0)
    out = tgt[None, None] * detail[..., None] * (1 + (chroma - 1) * sat)
    return np.clip(out, 0, 1)


def write_set(name, col, nrm, rgh, metal=None, report=None):
    col = np.clip(col, 0, 1)
    Image.fromarray((col * 255 + 0.5).astype(np.uint8)).save(os.path.join(HERE, f"{name}_Color.png"))
    Image.fromarray((np.clip(nrm, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(HERE, f"{name}_Normal.png"))
    r = np.clip(rgh, 0.04, 1)
    Image.fromarray((r * 255 + 0.5).astype(np.uint8), "L").save(os.path.join(HERE, f"{name}_Roughness.png"))
    if metal is not None:
        Image.fromarray((np.clip(metal, 0, 1) * 255 + 0.5).astype(np.uint8), "L").save(os.path.join(HERE, f"{name}_Metalness.png"))
    L = lum(col)
    info = dict(src="scan", lum_mean=round(float(L.mean()), 3), lum_min=round(float(L.min()), 3),
                lum_max=round(float(L.max()), 3), rough_mean=round(float(r.mean()), 3), rough_sd=round(float(r.std()), 3),
                nan=bool(np.isnan(col).any()))
    if report is not None:
        report[name] = info
    print(name, info)


def tiling_from_scan(name, sid, tint, mean_lum, rough_mean, report, sat=0.8, rot=0, ao_k=0.55, rough_widen=1.4, metal=None):
    s = load_scan(sid, N)
    col, nrm, rgh, ao = s["col"], s["nrm"], s["rgh"], s["ao"]
    if rot:
        col, nrm, rgh = np.rot90(col, rot), np.rot90(nrm, rot), np.rot90(rgh, rot)
        ao = np.rot90(ao, rot) if ao is not None else None
        # rotating a tangent-space normal map: swap/negate x,y to match
        n = nrm * 2 - 1
        for _ in range(rot % 4):
            n = np.stack([-n[..., 1], n[..., 0], n[..., 2]], -1)
        nrm = n * 0.5 + 0.5
    if ao is not None:
        col = col * (1 - ao_k * (1 - ao[..., None]))
    col = level(col, tint, mean_lum, sat)
    r = rgh if rgh is not None else np.full((N, N), rough_mean)
    r = rough_mean + (r - r.mean()) * rough_widen
    m = metal(col) if metal else None
    write_set(name, col, nrm, r, m, report)


def edge_mask(C):
    yy, xx = np.mgrid[0:C, 0:C] / (C - 1.0)
    return np.minimum.reduce([xx, 1 - xx, yy, 1 - yy]), yy


def atlas_from_scans(name, sids, tones, seed, kind, report, moss_sid="mossy_rock"):
    """4x4 cells of 256: each cell a different crop of a scan, recoloured to its own tone, with a pillowed
    bevel normal, a subtle worn rim, AO pits and (stone/cobble) moss on the top rim from the moss scan."""
    C = 256
    rr = np.random.default_rng(seed)
    scans = [load_scan(s) for s in sids]
    moss = load_scan(moss_sid)
    col = np.zeros((N, N, 3)); nrm = np.zeros((N, N, 3)); rgh = np.zeros((N, N))
    edge, yy = edge_mask(C)
    for i in range(16):
        cy, cx = divmod(i, 4)
        sc = scans[i % len(scans)]
        H = sc["col"].shape[0]
        crop = int(H * rr.uniform(0.18, 0.28))
        x0 = rr.integers(0, H - crop); y0 = rr.integers(0, H - crop)
        def cut(a, mode):
            if a is None:
                return None
            sub = a[y0:y0 + crop, x0:x0 + crop]
            im = Image.fromarray((sub * 255).astype(np.uint8), mode).resize((C, C), Image.LANCZOS)
            return np.asarray(im).astype(np.float64) / 255.0
        c = cut(sc["col"], "RGB"); n = cut(sc["nrm"], "RGB"); r = cut(sc["rgh"], "L"); ao = cut(sc["ao"], "L")
        if ao is not None:
            c = c * (1 - 0.6 * (1 - ao[..., None]))
        tone = tones[i % len(tones)]
        ml = rr.uniform(0.85, 1.15) * {"stone": 0.36, "cobble": 0.37, "terracotta": 0.31, "slate": 0.22}[kind]
        c = level(c, tone, ml, sat=0.45 if kind == "terracotta" else 0.6)
        # pillowed face: bevel height -> normal, blended with the scan normal
        if kind in ("stone", "cobble"):
            dome = 1 - (1 - np.clip(edge / (0.22 if kind == "stone" else 0.35), 0, 1)) ** 2
            rimw = 0.10
        else:
            dome = np.clip(edge / 0.06, 0, 1) * 0.5 + (1 - yy) * 0.0
            rimw = 0.06
        hn = normal_from_height(dome, 18.0 if kind in ("stone", "cobble") else 8.0)
        nn = (n * 2 - 1) + (hn * 2 - 1) * np.array([1, 1, 0])
        nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
        n = nn * 0.5 + 0.5
        rim = 1 - np.clip(edge / rimw, 0, 1)
        c = c * (1 + rim[..., None] * 0.18)                       # subtle worn edge
        if kind in ("stone", "cobble"):
            mc = cut(moss["col"], "RGB")
            mc = level(mc, "#3f8a62", 0.30, sat=1.0)
            nz = pnoise(C, 10, seed + i * 7)
            reach = 0.20 if kind == "stone" else 0.26
            mm = np.clip((reach - (yy + nz * 0.08)) / reach, 0, 1) ** 1.5
            mm = np.maximum(mm, np.clip((0.05 - edge) / 0.05, 0, 1) * np.clip(0.5 + nz, 0, 1) * 0.7)
            if rr.random() < 0.3:
                mm = np.maximum(mm, np.clip(pnoise(C, 4, seed + i) * 1.5, 0, 1) * 0.8)
            c = c * (1 - mm[..., None] * 0.85) + mc * mm[..., None] * 0.85
            r = r * (1 - mm) + 0.95 * mm
        else:
            # shingle butt edge (image bottom) darker, top tucked under the course above
            c = c * (1 - (np.clip((yy - 0.82) / 0.18, 0, 1) * 0.35)[..., None])
            if kind == "terracotta" and rr.random() < 0.4:
                mc = level(cut(moss["col"], "RGB"), "#6f7f48", 0.32, sat=1.0)
                lm = np.clip(pnoise(C, 5, seed + i * 3) * 1.6 - 0.3, 0, 1) * 0.6
                c = c * (1 - lm[..., None]) + mc * lm[..., None]
        r = 0.80 + (r - r.mean()) * 1.4 if kind != "slate" else 0.62 + (r - r.mean()) * 1.4
        sl = (slice(cy * C, (cy + 1) * C), slice(cx * C, (cx + 1) * C))
        col[sl] = c; nrm[sl] = n; rgh[sl] = r
    write_set(name, col, nrm, rgh, None, report)


def iron_metal(col):
    sat = col.max(-1) - col.min(-1)
    return np.clip(1 - sat * 4, 0, 1)


if __name__ == "__main__":
    rep = {}
    # photo-real scan-based sets
    atlas_from_scans("StoneAtlas", ["rock_pitted_mossy", "lichen_rock", "rock_pitted_mossy"],
                     ["#4A4A55", "#6B6658", "#555b52", "#4c5262", "#6f6252", "#5d5a63", "#5a6158", "#666059"], 200, "stone", rep)
    atlas_from_scans("CobbleAtlas", ["rock_pitted_mossy", "lichen_rock", "rock_pitted_mossy"], ["#4f4d5e", "#5b5866", "#46505a", "#625a5a", "#575f63", "#4a4658"], 300, "cobble", rep)
    atlas_from_scans("TerracottaAtlas", ["clay_floor_001"], ["#8A4A2E", "#7a4430", "#8e5a3e", "#6e3a26", "#7f4c36", "#93583a"], 400, "terracotta", rep)
    atlas_from_scans("SlateAtlas", ["slate_floor"], ["#2C2F3A", "#353849", "#2a2c35", "#3a3a4a", "#30343f", "#3b3550"], 500, "slate", rep)
    tiling_from_scan("Mortar", "mossy_rock", "#2f7a5a", 0.22, 0.93, rep, sat=0.9)
    tiling_from_scan("Timber", "fine_grained_wood", "#3a2a1e", 0.17, 0.72, rep, rot=1)
    tiling_from_scan("Wood", "fine_grained_wood", "#6b4a30", 0.30, 0.66, rep, rot=1)
    tiling_from_scan("Planks", "dark_wooden_planks", "#5a4030", 0.22, 0.74, rep)
    tiling_from_scan("DoorPlanks", "weathered_brown_planks", "#5a3c28", 0.24, 0.78, rep)
    tiling_from_scan("Plaster", "clay_plaster", "#a8946e", 0.52, 0.92, rep, sat=0.6)
    tiling_from_scan("Iron", "rusty_metal_02", "#3a3836", 0.17, 0.6, rep, sat=0.25, metal=iron_metal)
    tiling_from_scan("MushroomSkin", "rock_pitted_mossy", "#6b2e6e", 0.24, 0.55, rep, sat=0.35)
    tiling_from_scan("MushroomGill", "clay_plaster", "#c3aecb", 0.55, 0.85, rep, sat=0.3)
    tiling_from_scan("Dirt", "dirt_floor", "#3a3128", 0.22, 0.95, rep)
    # procedural (no scan needed)
    felt(rep); cloth(rep); soot(rep); wax(rep); sign(rep)
    json.dump(rep, open(os.path.join(HERE, "texture_report.json"), "w"), indent=1)
