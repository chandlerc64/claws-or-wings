"""Dark Fantasy 3 window chrome: a blackened-iron header strip and an iron close button (+ pressed/hover variant),
to replace the GameUI pack's bright silver stud-pattern header and hot-pink close X (Atlas, after the HUD colour pass).

What the pack draws today (assets/ui/GameUI.json, Main.Upgrades = the shell of Settings / Gear / Class / Smith ...):
  Top        Frame, Size 1 x 0.1707 of a 1.48-aspect window -> aspect 8.67; BackgroundColor3 = the palette Lip
    Container  Frame 1 x 0.914 (the face; the bottom 8.6 % of Top is the darker lip), white + UIGradient (palette)
      Textures.ImageLabel  rbxassetid://89333738374139, ScaleType Tile, TileSize 0.07 x 0.65, 0.33 (the studs)
      Inner (UIStroke, white rim) / Effect (white stripes = the shine) / ImageBg (the menu icon, huge, faint)
      Text (+ Color)  the 3D title: dark base + white top layer
    Outer (UIStroke, ink) / Icon (ImageLabel overhanging the top-left corner) / Close (TextButton, below)
  Close      TextButton 0.0802 x 0.689 of Top -> 1:1 square, pink UIGradient face (Container 1 x 0.94 + lip), "X" label
Neither is an image, so the art matches the frames' pixel shapes instead:
  header_iron.png        1024 x 118  (aspect 8.67 = Top on every 1.48 window: Stretch is pixel-exact, ~1:1 on a
                         1080 p PC). For other window aspects use ScaleType Slice, SliceCenter = SLICE below
                         (the rivet caps and the worn top edge / lip keep their size; the iron grain is periodic in x,
                         so the stretched centre does not smear), SliceScale = Top.AbsoluteSize.Y / 118.
  close_iron.png         256 x 256   (Close is square; same canvas as art/ui/settings_icons)
  close_iron_pressed.png 256 x 256   (hover / pressed: a touch darker, face pressed down onto the lip)
Style: blackened iron (UiPackConfig.Colors.Iron family), bone X (232, 222, 200) with the Settings icons' near-black
ink (20, 16, 20) outline, thin worn edges, no neon, no silver sheen. No baked text: the live white title with its
dark outline sits on the strip.

Run: python make_window_art.py            -> the 3 PNGs
     python make_window_art.py preview    -> + preview_settings_before_after.png (PC and 844 x 390 phone, from the
                                             in-game shots in docs/shots/hud_run885)
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "docs", "shots", "hud_run885"))

BONE = np.array((232, 222, 200), float)
INK = np.array((20, 16, 20), float)
IRON_TOP = np.array((66, 63, 72), float)       # a step under UiPackConfig.Colors.Iron (74,72,80 -> 28,27,32) so a
IRON_BOT = np.array((30, 28, 34), float)       # white title reads on it at phone size
LIP = np.array((16, 14, 18), float)
WORN = np.array((150, 144, 150), float)        # worn edge: pale iron, never white
RUST = np.array((70, 44, 32), float)

HW, HH = 1024, 118                             # header strip
LIP_H = round(HH * (1 - 0.91445))              # the pack's lip share of Top (Container is 0.914 tall)
CAP = 40                                       # rivet caps at both ends (x)
SLICE = (CAP, 14, HW - CAP, HH - LIP_H - 4)    # SliceCenter Rect(x0, y0, x1, y1)
CS = 256                                       # close button canvas
SS = 4                                         # supersample for shapes


def fnoise(h, w, sx, sy, seed):
    """band-limited noise, periodic in both axes (FFT): sx / sy = feature size in px along x / y"""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((h, w)))
    ky = np.fft.fftfreq(h)[:, None]
    kx = np.fft.fftfreq(w)[None, :]
    g = np.exp(-((kx * sx) ** 2 + (ky * sy) ** 2) * 2.0)
    n = np.real(np.fft.ifft2(f * g))
    return n / (n.std() + 1e-9)


def forged(h, w, seed):
    """blackened forged iron value field around 0: hammer mottling + lengthwise grain + a few pits"""
    mott = fnoise(h, w, 46, 30, seed) * 0.55 + fnoise(h, w, 14, 10, seed + 1) * 0.25
    grain = fnoise(h, w, 140, 1.6, seed + 2) * 0.30                       # long horizontal streaks
    rng = np.random.default_rng(seed + 3)
    pits = np.zeros((h, w))
    for _ in range(int(w * h / 2200)):
        y, x = rng.integers(0, h), rng.integers(0, w)
        r = rng.uniform(0.8, 2.2)
        yy, xx = np.ogrid[-4:5, -4:5]
        d = np.clip(1 - (xx ** 2 + yy ** 2) / (r * r), 0, 1)
        ys, xs = (np.arange(-4, 5) + y) % h, (np.arange(-4, 5) + x) % w
        pits[np.ix_(ys, xs)] -= d * rng.uniform(0.5, 1.0)
    return mott + grain + pits * 0.8


def rivet(img, cx, cy, r):
    """a domed rivet head: dark ring, shaded dome lit from the top-left, a small worn highlight"""
    h, w, _ = img.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    dx, dy = (xx - cx) / r, (yy - cy) / r
    d2 = dx * dx + dy * dy
    ring = (d2 <= 1.45 ** 2) & (d2 > 1.0)
    img[ring] = img[ring] * 0.55                                           # seated shadow ring
    m = d2 <= 1.0
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    light = np.clip((-dx * 0.55 - dy * 0.65 + nz * 0.55), 0, 1)
    col = IRON_BOT * 0.9 + (WORN - IRON_BOT * 0.9) * light[..., None] ** 2.2
    img[m] = col[m]
    hi = m & (((dx + 0.38) ** 2 + (dy + 0.42) ** 2) < 0.07)
    img[hi] = img[hi] * 0.4 + WORN * 0.6


def header():
    img = np.zeros((HH, HW, 3))
    face_h = HH - LIP_H
    t = np.linspace(0, 1, face_h)[:, None, None]
    img[:face_h] = IRON_TOP * (1 - t) + IRON_BOT * t
    v = forged(HH, HW, 7)
    img[:face_h] *= (1 + 0.13 * v[:face_h, :, None])
    # a faint rust bloom in the pits and the lower face (blackened iron, not clean steel)
    rustm = np.clip(fnoise(HH, HW, 60, 20, 11) * 0.5 - 0.4, 0, 1)[:face_h, :, None] * 0.35
    img[:face_h] = img[:face_h] * (1 - rustm) + RUST * rustm
    # lip: the darker base the face sits on (the pack's own layout), with a soft shadow line under the face
    img[face_h:] = LIP * (1 + 0.06 * v[face_h:, :, None])
    img[face_h - 3:face_h] *= np.array([0.85, 0.7, 0.55])[:, None, None]
    # worn top edge: a thin pale bevel, broken up so it reads as wear and not a chrome line
    wear = np.clip(fnoise(1, HW, 30, 1, 21)[0] * 0.6 + 0.55, 0.15, 1.0)
    for k, a in enumerate((0.95, 0.7, 0.4, 0.15)):
        img[2 + k] = img[2 + k] * (1 - a * wear[:, None]) + WORN * (a * wear[:, None])
    img[0:2] = img[0:2] * 0.5                                              # dark arris above the bevel
    # a darker inner edge at the face bottom (bevel facing down)
    img[face_h - 6:face_h - 3] *= 0.8
    # end caps: a slightly raised strap at each end with two rivets (Slice keeps them square)
    for x0 in (0, HW - CAP):
        cap = img[:face_h, x0:x0 + CAP]
        cap *= 1.08
        edge = x0 + CAP - 1 if x0 == 0 else x0
        img[:face_h, edge] *= 0.55                                         # the strap's edge shadow
        img[4:face_h, edge + (1 if x0 == 0 else -1)] = img[4:face_h, edge + (1 if x0 == 0 else -1)] * 0.7 + WORN * 0.3 * 0.5
        cx = x0 + CAP / 2
        for cy in (face_h * 0.30, face_h * 0.72):
            rivet(img, cx, cy, 8.0)
    img = np.clip(img, 0, 255).astype(np.uint8)
    return Image.fromarray(img, "RGB").convert("RGBA")


def rounded_mask(size, box, r, ss=SS):
    m = Image.new("L", (size * ss, size * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([c * ss for c in box], radius=r * ss, fill=255)
    return np.asarray(m.resize((size, size), Image.LANCZOS)) / 255.0


def x_mask(size, c, half, thick, ss=SS):
    """two crossed bars with chiselled (cut) ends"""
    m = Image.new("L", (size * ss, size * ss), 0)
    d = ImageDraw.Draw(m)
    for sgn in (1, -1):
        ang = math.radians(45 * sgn)
        ux, uy = math.cos(ang), math.sin(ang)
        px, py = -uy, ux
        pts = []
        for s, e in ((-half, -1), (half, 1)):
            # chisel: the bar ends are cut square to the bar, corners clipped a little
            for q in (-1, 1):
                pts.append((c[0] + ux * s + px * q * thick / 2 - ux * e * thick * 0.18 * (q > 0),
                            c[1] + uy * s + py * q * thick / 2 - uy * e * thick * 0.18 * (q > 0)))
        quad = [pts[0], pts[1], pts[3], pts[2]]
        d.polygon([(x * ss, y * ss) for x, y in quad], fill=255)
    return np.asarray(m.resize((size, size), Image.LANCZOS)) / 255.0


def dilate(a, px):
    im = Image.fromarray((a * 255).astype(np.uint8), "L")
    return np.asarray(im.filter(ImageFilter.MaxFilter(px * 2 + 1))) / 255.0


def close_button(pressed):
    S = CS
    lip = 14                                     # the pack's lip under the face (Container 0.94 tall)
    drop = lip - 4 if pressed else 0             # pressed: the face sinks onto the lip
    plate_box = (10, 10, S - 10, S - 10)
    face_box = (10, 10 + drop, S - 10, S - 10 - lip + drop)
    a_plate = rounded_mask(S, plate_box, 26)
    a_face = rounded_mask(S, face_box, 24)
    rgb = np.zeros((S, S, 3))
    rgb[:] = LIP
    t = np.linspace(0, 1, S)[:, None, None]
    face = IRON_TOP * 1.05 * (1 - t) + IRON_BOT * t
    v = forged(S, S, 31)
    face = face * (1 + 0.09 * v[..., None])
    rgb = rgb * (1 - a_face[..., None]) + face * a_face[..., None]
    # bevel: worn pale rim along the top and left of the face, dark along the bottom and right
    inner = rounded_mask(S, (face_box[0] + 7, face_box[1] + 7, face_box[2] - 7, face_box[3] - 7), 18)
    rim = np.clip(a_face - inner, 0, 1)
    yy, xx = np.mgrid[0:S, 0:S].astype(float)
    cx, cy = (face_box[0] + face_box[2]) / 2, (face_box[1] + face_box[3]) / 2
    side = np.clip(((cx - xx) * 0.6 + (cy - yy) * 0.8) / (S * 0.45), -1, 1)
    wear = np.clip(fnoise(S, S, 18, 18, 41) * 0.5 + 0.6, 0.2, 1)
    lit = np.clip(side, 0, 1)[..., None] * rim[..., None] * wear[..., None]
    shade = np.clip(-side, 0, 1)[..., None] * rim[..., None]
    rgb = rgb * (1 - lit * 0.75) + WORN * (lit * 0.75)
    rgb = rgb * (1 - shade * 0.45)
    # the X: bone bars with the icon family's 6 px ink halo, plus a soft drop shadow into the plate
    c = (S / 2, (face_box[1] + face_box[3]) / 2)
    xm = x_mask(S, c, 70, 40)
    halo = np.clip(dilate(xm, 6), 0, 1)
    shadow = np.clip(np.roll(np.roll(halo, 5, 0), 4, 1) - halo, 0, 1)
    rgb = rgb * (1 - shadow[..., None] * 0.5)
    bone = BONE * (0.86 if pressed else 1.0)
    # bone shading: a touch darker toward the bottom, pale chips along the upper edges (worn, not glossy)
    bone_px = bone * (1 - 0.10 * (yy / S))[..., None]
    rgb = rgb * (1 - halo[..., None]) + INK * halo[..., None]
    rgb = rgb * (1 - xm[..., None]) + bone_px * xm[..., None]
    if pressed:
        rgb = rgb * 0.82 + 0 * rgb                                         # the whole plate a touch darker
    # ink outline round the plate (same weight as the icon family), then alpha
    outline = np.clip(dilate(a_plate, 6) - a_plate, 0, 1)
    rgb = rgb * (1 - outline[..., None]) + INK * outline[..., None]
    alpha = np.clip(np.maximum(a_plate, dilate(a_plate, 6)), 0, 1)
    out = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


# ---------------------------------------------------------------------------------------------------------- preview
# Measured on the in-game shots (docs/shots/hud_run885): the header Top rect and the Close centre / size in px.
SHOT = {
    "pc": dict(file="ingame_pc_02_settings.jpg", top=(730, 308, 1806, 432), crop=(690, 260, 1850, 1060)),
    "phone": dict(file="ingame_phone_02_settings.jpg", top=(258, 93, 584, 131), crop=(240, 80, 600, 322)),
}


def close_rect(top):
    x0, y0, x1, y1 = top
    w, h = x1 - x0, y1 - y0
    s = 0.0802 * w
    cx, cy = x0 + 0.944 * w, y0 + 0.4506 * h
    return (round(cx - s / 2), round(cy - s / 2), round(cx + s / 2), round(cy + s / 2))


def icon_mask(arr, top):
    """the window icon overhanging the header's top-left corner: everything in its box NOT reachable from the
    silver header through bright pixels (its thick dark outline closes it), so the new strip goes behind it"""
    from collections import deque
    x0, y0, x1, y1 = top
    w, h = x1 - x0, y1 - y0
    bx0, bx1 = int(x0 - 0.03 * w), int(x0 + 0.13 * w)
    by0, by1 = y0, y1
    lum = arr[by0:by1, bx0:bx1].mean(2)
    H, W = lum.shape
    seen = np.zeros((H, W), bool)
    q = deque()
    for yy in range(H):                                      # seeds: the silver header just right of the icon box
        if lum[yy, W - 1] > 110:
            q.append((yy, W - 1))
            seen[yy, W - 1] = True
    while q:
        yy, xx = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = yy + dy, xx + dx
            if 0 <= ny < H and 0 <= nx < W and not seen[ny, nx] and lum[ny, nx] > 95:
                seen[ny, nx] = True
                q.append((ny, nx))
    m = np.zeros(arr.shape[:2], bool)
    m[by0:by1, bx0:bx1] = ~seen
    # only the icon itself: its Fit square is 0.1466 w wide at (-0.023 w, -0.29 h) -> clip to that disc
    r = 0.1466 * w / 2
    cx, cy = x0 - 0.023 * w + r, y0 - 0.29 * h + 1.494 * h / 2
    yy, xx = np.mgrid[0:arr.shape[0], 0:arr.shape[1]]
    return m & ((xx - cx) ** 2 + (yy - cy) ** 2 <= (r * 0.97) ** 2)


def title_box(arr, top):
    """bbox of the white title letters on the header (they are re-typeset over the new strip)"""
    x0, y0, x1, y1 = top
    w = x1 - x0
    skip = max(2, round((y1 - y0) * 0.1))       # the silver header's own bright top band is not the title
    sub = arr[y0 + skip:y1, int(x0 + 0.115 * w):int(x0 + 0.55 * w)]
    white = (sub.min(2) > 225)
    ys, xs = np.nonzero(white)
    return (int(x0 + 0.115 * w) + xs.min(), y0 + skip + ys.min(), int(x0 + 0.115 * w) + xs.max(), y0 + skip + ys.max())


def after_shot(key, strip, close):
    s = SHOT[key]
    im = Image.open(os.path.join(SHOTS, s["file"])).convert("RGB")
    arr = np.asarray(im).astype(int)
    top = s["top"]
    keep = icon_mask(arr, top)
    tb = title_box(arr, top)
    out = im.copy()
    x0, y0, x1, y1 = top
    out.paste(strip.resize((x1 - x0, y1 - y0), Image.LANCZOS).convert("RGB"), (x0, y0))
    o = np.asarray(out).copy()
    o[keep] = arr[keep]
    out = Image.fromarray(o.astype(np.uint8))
    # the live title: white with the pack's dark outline (GothamSSm ExtraBold in game; Segoe UI Black here), sized so
    # its ink box matches the old title's white letters
    d = ImageDraw.Draw(out)
    want = tb[3] - tb[1]
    size = want
    for _ in range(6):
        font = ImageFont.truetype("seguibl.ttf", size)
        ib = d.textbbox((0, 0), "Settings", font=font)
        size = max(6, round(size * want / max(1, ib[3] - ib[1])))
    font = ImageFont.truetype("seguibl.ttf", size)
    ib = d.textbbox((0, 0), "Settings", font=font)
    stroke = max(1, round(want * 0.08))
    d.text((tb[0] - ib[0], tb[1] - ib[1]), "Settings", font=font, fill=(255, 255, 255), stroke_width=stroke,
           stroke_fill=(25, 25, 25))
    cr = close_rect(top)
    cimg = close.resize((cr[2] - cr[0], cr[3] - cr[1]), Image.LANCZOS)
    # cover the old pink button (and its lip / outline) with the header strip under the new close
    pad = max(2, round((cr[2] - cr[0]) * 0.08))
    sx0, sy0 = cr[0] - pad, cr[1] - pad
    strip_px = strip.resize((x1 - x0, y1 - y0), Image.LANCZOS).convert("RGB")
    patch = strip_px.crop((sx0 - x0, max(0, sy0 - y0), cr[2] + pad - x0, min(y1 - y0, cr[3] + pad - y0)))
    out.paste(patch, (sx0, max(sy0, y0)))
    out.paste(cimg, cr[:2], cimg)
    return im.crop(s["crop"]), out.crop(s["crop"])


def preview(strip, close, pressed):
    font = ImageFont.truetype("arialbd.ttf", 22)
    small = ImageFont.truetype("arial.ttf", 18)
    pb, pa = after_shot("pc", strip, close)
    hb, ha = after_shot("phone", strip, close)
    pw = 640
    pb, pa = [i.resize((pw, round(i.height * pw / i.width)), Image.LANCZOS) for i in (pb, pa)]
    hb2, ha2 = [i.resize((pw, round(i.height * pw / i.width)), Image.LANCZOS) for i in (hb, ha)]
    W = 2 * pw + 3 * 16
    H = 50 + 30 + pb.height + 40 + 30 + hb2.height + 30 + hb.height + 40 + 150
    out = Image.new("RGB", (W, H), (12, 10, 16))
    d = ImageDraw.Draw(out)
    d.text((16, 14), "DF3 window chrome: BEFORE (kit silver header + pink X) | AFTER (iron header strip + iron close). "
           "Painted into the in-game shots; title re-typeset.", fill=(235, 225, 210), font=small)
    y = 50
    d.text((16, y), "PC (2536 x 1215 shot, scaled)", fill=(200, 190, 175), font=font)
    y += 30
    out.paste(pb, (16, y)); out.paste(pa, (32 + pw, y))
    y += pb.height + 10
    d.text((16, y), "BEFORE", fill=(160, 150, 140), font=small); d.text((32 + pw, y), "AFTER", fill=(235, 225, 210), font=small)
    y += 30
    d.text((16, y), "Phone, iPhone 13 landscape 844 x 390 (enlarged, then 1:1)", fill=(200, 190, 175), font=font)
    y += 30
    out.paste(hb2, (16, y)); out.paste(ha2, (32 + pw, y))
    y += hb2.height + 10
    out.paste(hb, (16, y)); out.paste(ha, (32 + pw, y))
    y += hb.height + 20
    # the art itself
    d.text((16, y), "Art: header_iron.png 1024x118 (SliceCenter box drawn) | close_iron.png | close_iron_pressed.png",
           fill=(200, 190, 175), font=small)
    y += 26
    st = strip.resize((900, round(118 * 900 / 1024)), Image.LANCZOS)
    out.paste(st, (16, y), st)
    k = 900 / 1024
    d.rectangle([16 + SLICE[0] * k, y + SLICE[1] * k, 16 + SLICE[2] * k, y + SLICE[3] * k], outline=(232, 138, 58))
    for i, c in enumerate((close, pressed)):
        ci = c.resize((96, 96), Image.LANCZOS)
        out.paste(ci, (940 + i * 110, y), ci)
    for i, c in enumerate((close, pressed)):
        ci = c.resize((26, 26), Image.LANCZOS)
        out.paste(ci, (1160 + i * 40, y + 10), ci)
    out = out.crop((0, 0, W, y + 110))
    out.save(os.path.join(HERE, "preview_settings_before_after.png"), optimize=True)
    print("preview", out.size)


def main():
    strip = header()
    close = close_button(False)
    pressed = close_button(True)
    strip.save(os.path.join(HERE, "header_iron.png"), optimize=True)
    close.save(os.path.join(HERE, "close_iron.png"), optimize=True)
    pressed.save(os.path.join(HERE, "close_iron_pressed.png"), optimize=True)
    for n in ("header_iron.png", "close_iron.png", "close_iron_pressed.png"):
        print(n, Image.open(os.path.join(HERE, n)).size)
    if "preview" in sys.argv[1:]:
        preview(strip, close, pressed)


if __name__ == "__main__":
    main()
