"""make_guide_art.py - the tutorial GuidePointer's three images in DF3's palette (white/greyscale on alpha, so the
config tint is their colour), plus a preview of them tinted over a night-village colour.

  python make_guide_art.py          -> chevron.png, marker_down.png, marker_up.png, preview.png (this folder)

chevron.png  512x512  one carved chevron pointing DOWN the image. GuidePointer's Beam ("Chevrons") lays the image's
             height along the path (top = the avatar's end) in Wrap mode, TextureLength 3.4 studs, width 4.4 studs,
             so the image is squashed to 0.77 of its height on screen; the shape is drawn taller to make up for it.
             Rows 0 and 511 are fully transparent, so the wrap seam is invisible.
marker_*.png 256x256  a bodkin/broadhead arrowhead with a short socket, pointing down / up. Shown at 65x65 px
             (the lower half of the 170x130 "HERE" BillboardGui, ScaleType Fit).
Both: greyscale only (R = G = B), no outline; the marker has a faint black drop shadow in alpha only.
Shading is carved stone / old bone: a soft inner bevel lit from the top-left, grain noise, chipped edges, a few
hairline cracks. Values stay 0.55..1.0 so the tint (BONE 226,212,186 / EMBER 235,150,80) reads as the colour.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
RNG = np.random.default_rng(1913)
BONE = np.array((226, 212, 186)) / 255
EMBER = np.array((235, 150, 80)) / 255
NIGHT = np.array((20, 16, 30)) / 255


# ---------------------------------------------------------------- fields
def sd_polygon(px, py, pts):
    """Signed distance (pixels, negative inside) from every grid point to a closed polygon."""
    pts = np.asarray(pts, float)
    d = (px - pts[0, 0]) ** 2 + (py - pts[0, 1]) ** 2
    s = np.ones_like(px)
    n = len(pts)
    for i in range(n):
        ax, ay = pts[i - 1]; bx, by = pts[i]
        ex, ey = ax - bx, ay - by
        wx, wy = px - bx, py - by
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1 = py >= by; c2 = py < ay; c3 = ex * wy > ey * wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -s, s)
    return s * np.sqrt(d)


def noise(size, cells, octaves=4, seed=0):
    """Fractal value noise in 0..1 (bicubic-upsampled random grids)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((size, size)); amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = cells * 2 ** o
        g = Image.fromarray((rng.random((c + 1, c + 1)) * 255).astype(np.uint8))
        out += amp * np.asarray(g.resize((size, size), Image.BICUBIC), float) / 255
        tot += amp; amp *= 0.5
    return out / tot


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def carve(sd, size, seed, bevel, light=(-0.6, -0.8), chip=3.0, cracks=True, base=0.93):
    """Greyscale value + alpha for a shape given by its signed distance field."""
    n_chip = noise(size, 6, 4, seed) - 0.5
    sd = sd + n_chip * chip * 2.2                                   # chipped, worn edges
    alpha = smoothstep(1.6, -1.6, sd)                               # soft ~3 px edge
    # inner bevel: the distance field's slope is the bevel's normal inside a band of width `bevel`
    gy, gx = np.gradient(sd)
    band = smoothstep(-bevel, 0.0, sd)                              # 0 deep inside -> 1 at the edge
    lx, ly = light
    facing = -(gx * lx + gy * ly)                                   # +1 where the bevel faces the light
    shade = base + band * facing * 0.2 - band * 0.06
    grain = noise(size, 10, 5, seed + 7)
    shade *= 0.9 + 0.12 * grain                                     # stone / bone grain
    pits = noise(size, 40, 2, seed + 11)
    shade -= np.clip(pits - 0.7, 0, 1) * 0.5                        # small pits
    wear = noise(size, 14, 3, seed + 31)
    shade -= band * np.clip(wear - 0.55, 0, 1) * 0.5                # rubbed, darker patches along the worn rim
    if cracks:
        r = noise(size, 5, 3, seed + 23)
        line = np.abs(r - 0.5)
        crack = smoothstep(0.012, 0.0, line) * smoothstep(-bevel * 0.4, -bevel * 1.6, sd)
        shade -= crack * 0.22                                       # a few hairline cracks, kept off the rim
    return np.clip(shade, 0.55, 1.0), alpha


def save_grey(path, v, a):
    g = (np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8)
    al = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(np.dstack([g, g, g, al]), "RGBA").save(path, optimize=True)   # no text chunks written


# ---------------------------------------------------------------- chevron
def chevron():
    S = 512
    py, px = np.mgrid[0:S, 0:S].astype(float)
    # outer V and inner notch (points DOWN). Vertical extents are 1/0.77 of the look we want on the beam.
    top, apex, thick, half = 70.0, 430.0, 132.0, 226.0
    pts = [(256 - half, top), (256, apex - thick), (256 + half, top),          # inner notch along the top
           (256 + half, top + thick), (256, apex), (256 - half, top + thick)]
    # order as a simple polygon: left-top, notch, right-top, right-low, apex, left-low
    sd = sd_polygon(px, py, [pts[0], pts[1], pts[2], pts[3], pts[4], pts[5]])
    v, a = carve(sd, S, 5, bevel=26.0, chip=3.2, cracks=False, base=0.88)
    a[:2, :] = 0; a[-2:, :] = 0                                     # wrap seam: clear top/bottom rows
    return v, a


# ---------------------------------------------------------------- marker
def arrowhead(direction):
    S = 256
    py, px = np.mgrid[0:S, 0:S].astype(float)
    if direction == "up":
        py = S - 1 - py                                             # build the down shape, read it flipped
    # broadhead: socket (short neck) on top, flared barbs, long sharp point at the bottom
    head = [(128, 240), (34, 128), (50, 104), (90, 118), (110, 84), (146, 84), (166, 118), (206, 104), (222, 128)]
    neck = [(112, 90), (112, 18), (144, 18), (144, 90)]
    sd = np.minimum(sd_polygon(px, py, head), sd_polygon(px, py, neck))
    ring = np.maximum(np.abs(py - 36) - 6, np.abs(px - 128) - 21)   # binding band round the socket
    sd = np.minimum(sd, ring)
    # sd lives on the screen grid (only the inputs were flipped), so the light stays at the screen's top-left
    v, a = carve(sd, S, 17, bevel=12.0, chip=1.6, cracks=False)
    # a central ridge down the blade: the left face lit, the right face in shade
    blade = smoothstep(2, -2, sd_polygon(px, py, head))
    v = np.where(blade > 0, v - np.clip((px - 128) / 90, 0, 1) * 0.16 * blade
                 + np.clip((128 - px) / 90, 0, 1) * 0.04 * blade, v)
    ridge = smoothstep(3.0, 0.0, np.abs(px - 128)) * blade * smoothstep(96, 126, py)
    v = v - ridge * 0.12
    # faint drop shadow, alpha only (black), 4 px down, soft
    sh = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
    sh = np.roll(np.asarray(sh, float) / 255, 4, axis=0) * 0.35
    out_a = a + sh * (1 - a)
    out_v = np.where(out_a > 0, v * a / np.maximum(out_a, 1e-6), 0)  # un-premultiplied over black shadow
    return np.clip(out_v, 0, 1), out_a


# ---------------------------------------------------------------- preview
def tint_rgba(path, tint):
    im = np.asarray(Image.open(path).convert("RGBA"), float) / 255
    return np.dstack([im[..., :3] * tint, im[..., 3:]])


def over(bg, fg, x, y, emission=0.0):
    """Composite fg (h,w,4 float, straight alpha) onto bg at x,y. emission mixes toward additive like a Beam's
    LightEmission."""
    h, w = fg.shape[:2]
    reg = bg[y:y + h, x:x + w]
    a = fg[..., 3:]
    norm = reg * (1 - a) + fg[..., :3] * a
    add = reg + fg[..., :3] * a
    bg[y:y + h, x:x + w] = np.clip(norm * (1 - emission) + add * emission, 0, 1)


def resize(arr, w, h):
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGBA")
    return np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255


def font(size, bold=True):
    for f in (("ariblk.ttf", "seguibl.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
        p = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", f)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def preview():
    W, H = 1500, 900
    bg = np.ones((H, W, 3)) * NIGHT
    # a faint vertical gradient + noise so it reads as a night scene rather than flat fill
    bg *= (0.85 + 0.3 * np.linspace(1, 0, H))[:, None, None]
    chev = tint_rgba(os.path.join(HERE, "chevron.png"), BONE)
    PX = 44                                                          # px per stud in the flat strip
    cw, ch = int(4.4 * PX), int(3.4 * PX)
    tile = resize(chev, cw, ch)
    # 1) flat strip, chevrons only, 5 tiles (tiling seam check), Beam blend at LightEmission 0.4
    x0, y0 = 60, 90
    for k in range(5):
        over(bg, tile, x0, y0 + k * ch, emission=0.4)
    # 2) same strip over the ember glow band (Glow: width 7 studs, Bright 0.8, transparency ~0.3)
    x1 = 330
    gw = int(7 * PX)
    xs = np.linspace(-1, 1, gw)
    band = np.exp(-(xs / 0.45) ** 2) * 0.7 * 0.8
    glow = np.zeros((5 * ch, gw, 4)); glow[..., :3] = EMBER; glow[..., 3] = band[None, :]
    over(bg, glow, x1 - (gw - cw) // 2, y0, emission=1.0)
    for k in range(5):
        over(bg, tile, x1, y0 + k * ch, emission=0.4)
    # 3) the path receding from the camera (perspective), with glow, as seen from the default camera behind the avatar
    strip = np.zeros((8 * ch, gw, 4))
    strip[..., :3] = EMBER; strip[..., 3] = band[None, :]
    big = np.zeros((8 * ch, gw, 4))
    for k in range(8):
        big[k * ch:(k + 1) * ch, (gw - cw) // 2:(gw - cw) // 2 + cw] = tile
    def persp(arr, out_w, out_h, near_w, far_w):
        im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGBA")
        w, h = im.size
        cx = out_w / 2
        quad = (cx - far_w / 2, 0, cx - near_w / 2, out_h, cx + near_w / 2, out_h, cx + far_w / 2, 0)
        # solve the inverse projective transform for PIL from the destination quad
        src = [(0, 0), (0, h), (w, h), (w, 0)]
        dst = [(quad[0], quad[1]), (quad[2], quad[3]), (quad[4], quad[5]), (quad[6], quad[7])]
        A, B = [], []
        for (xd, yd), (xs_, ys_) in zip(dst, src):
            A.append([xd, yd, 1, 0, 0, 0, -xs_ * xd, -xs_ * yd]); B.append(xs_)
            A.append([0, 0, 0, xd, yd, 1, -ys_ * xd, -ys_ * yd]); B.append(ys_)
        coeffs = np.linalg.solve(np.array(A, float), np.array(B, float))
        out = im.transform((out_w, out_h), Image.PERSPECTIVE, tuple(coeffs), Image.BICUBIC)
        return np.asarray(out, float) / 255
    # the image top is the avatar's end, NEAR the camera (frame bottom): turn the strip over so the chevrons point
    # away from the camera, toward the target at the top of the frame, as in game
    g_p = persp(strip[::-1], 420, 700, 420, 70)
    c_p = persp(big[::-1], 420, 700, 420, 70)
    over(bg, g_p, 620, 120, emission=1.0)
    over(bg, c_p, 620, 120, emission=0.4)
    # 4) markers at 170x130 (PC) and 102x78 (phone, Touch 0.6): HERE text in EMBER, icon in the lower half, Fit
    img = Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    def marker(x, y, scale, icon, tinted):
        w, h = int(170 * scale), int(130 * scale)
        f = font(int(48 * scale))
        t = "HERE"
        tw = d.textlength(t, font=f)
        d.text((x + (w - tw) / 2, y + int(h * 0.45 / 2) - int(48 * scale) // 2 - int(6 * scale)), t, font=f,
               fill=tuple(int(c * 255) for c in EMBER))
        s = int(h * 0.5)
        ic = tint_rgba(os.path.join(HERE, icon), EMBER if tinted else np.ones(3))
        ic = resize(ic, s, s)
        arr = np.asarray(img, float) / 255
        over(arr, ic, x + (w - s) // 2, y + int(h * 0.5))
        return Image.fromarray((arr * 255).astype(np.uint8))
    mx = 1110
    img = marker(mx, 90, 1.0, "marker_down.png", True)
    d = ImageDraw.Draw(img)
    img = marker(mx + 200, 90, 0.6, "marker_down.png", True)
    d = ImageDraw.Draw(img)
    img = marker(mx, 300, 1.0, "marker_up.png", True)
    d = ImageDraw.Draw(img)
    img = marker(mx, 510, 1.0, "marker_down.png", False)
    d = ImageDraw.Draw(img)
    # 5) the raw greyscale textures, small, on a mid checker, so their own shading is visible
    chk = (np.indices((128, 128)).sum(0) // 16 % 2)[:, :, None] * 0.12 + 0.3
    arr = np.asarray(img, float) / 255
    for i, name in enumerate(("chevron.png", "marker_down.png", "marker_up.png")):
        raw = np.asarray(Image.open(os.path.join(HERE, name)).convert("RGBA").resize((128, 128), Image.LANCZOS), float) / 255
        tile_bg = np.repeat(chk, 3, axis=2).copy()
        over(tile_bg, raw, 0, 0)
        arr[730:858, 1110 + i * 130 - 0:1110 + i * 130 + 128] = tile_bg if i == 0 else tile_bg
    img = Image.fromarray((arr * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    lab = font(17, bold=False)
    grey = (170, 160, 185)
    d.text((60, 40), "DF3 GuidePointer art over night (20,16,30). Chevrons tinted BONE 226,212,186, beam LightEmission 0.4", font=lab, fill=grey)
    d.text((60, 62), "4.4 x 3.4 stud tiles at 44 px/stud", font=lab, fill=grey)
    d.text((60, y0 + 5 * ch + 8), "chevrons only (5 tiles: wrap seam)", font=lab, fill=grey)
    d.text((330, y0 + 5 * ch + 30), "over the ember glow band (7 studs)", font=lab, fill=grey)
    d.text((620, 830), "the path receding toward the target (perspective sketch)", font=lab, fill=grey)
    d.text((mx, 232), "marker 170x130, icon EMBER", font=lab, fill=grey)
    d.text((mx + 200, 172), "phone 0.6x", font=lab, fill=grey)
    d.text((mx, 442), "Up icon", font=lab, fill=grey)
    d.text((mx, 652), "icon UNTINTED (no ImageColor3 today)", font=lab, fill=grey)
    d.text((mx, 862), "raw greyscale textures", font=lab, fill=grey)
    img.save(os.path.join(HERE, "preview.png"), optimize=True)


if __name__ == "__main__":
    v, a = chevron(); save_grey(os.path.join(HERE, "chevron.png"), v, a)
    for dname in ("down", "up"):
        v, a = arrowhead(dname); save_grey(os.path.join(HERE, f"marker_{dname}.png"), v, a)
    preview()
    print("wrote chevron.png, marker_down.png, marker_up.png, preview.png")
