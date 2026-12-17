"""Draw SettingsCamera.png and SettingsMusic.png to match SettingsSound.png (the bone speaker).

Style measured from SettingsSound.png: 256x256 RGBA, transparent background, flat bone fill
(232, 222, 200), near-black ink outline (20, 16, 20) about 6 px wide, content inside ~42..221.
Every element is a bone shape with a uniform ink halo, drawn in layers (later layers sit on top),
rendered at 4x and downsampled so the edges are clean.

Run: python make_settings_icons.py   (writes both PNGs + preview_48.png next to this file)
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
S = 4                      # supersample
N = 256 * S                # working canvas
BONE = (232, 222, 200)
INK = (20, 16, 20)
STROKE = 6 * S             # ink halo width, same as the speaker


def disk_offsets(r):
    return [(dx, dy) for dy in range(-r, r + 1) for dx in range(-r, r + 1) if dx * dx + dy * dy <= r * r]


OFFSETS = disk_offsets(STROKE)
# SettingsSound.png's content box (x 42..221, y 42..214): every icon is fitted into it so all three
# read the same size, and drawn with a halo that lands on the same 6 px after the fit.
BOX = (42, 42, 222, 215)


def set_stroke(px):
    global STROKE, OFFSETS
    STROKE = px
    OFFSETS = disk_offsets(px)


def dilate(mask):
    out = np.zeros_like(mask)
    p = STROKE
    padded = np.pad(mask, p)
    for dx, dy in OFFSETS:
        out |= padded[p + dy:p + dy + N, p + dx:p + dx + N]
    return out


def new_mask():
    img = Image.new("L", (N, N), 0)
    return img, ImageDraw.Draw(img)


def as_bool(img):
    return np.asarray(img) > 127


class Icon:
    """RGBA canvas built from layers: each layer = bone fill with an ink halo, optional ink marks inside."""

    def __init__(self):
        self.rgb = np.zeros((N, N, 3), np.uint8)
        self.alpha = np.zeros((N, N), bool)

    def layer(self, mask, ink_marks=None):
        halo = dilate(mask)
        self.rgb[halo] = INK
        self.rgb[mask] = BONE
        if ink_marks is not None:
            self.rgb[ink_marks & mask] = INK
        self.alpha |= halo

    def ink(self, mask):
        self.rgb[mask] = INK
        self.alpha |= mask

    def image(self):
        return Image.fromarray(np.dstack([self.rgb, (self.alpha * 255).astype(np.uint8)]), "RGBA")

    def fit_scale(self):
        x0, y0, x1, y1 = self.image().getbbox()
        bw, bh = (BOX[2] - BOX[0]) * S, (BOX[3] - BOX[1]) * S
        return min(bw / (x1 - x0), bh / (y1 - y0))

    def save(self, path):
        big = self.image()
        big = big.crop(big.getbbox())
        k = self.fit_scale()
        big = big.resize((round(big.width * k), round(big.height * k)), Image.LANCZOS)
        canvas = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        cx, cy = (BOX[0] + BOX[2]) * S / 2, (BOX[1] + BOX[3]) * S / 2
        canvas.alpha_composite(big, (round(cx - big.width / 2), round(cy - big.height / 2)))
        canvas.resize((256, 256), Image.LANCZOS).save(path)
        return path


def circle(d, cx, cy, r, **kw):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), **kw)


def thick_arc_mask(cx, cy, r, width, a0, a1):
    img, d = new_mask()
    d.arc((cx - r, cy - r, cx + r, cy + r), a0, a1, fill=255, width=width)
    return as_bool(img)


# ---------------------------------------------------------------- camera: a stern almond eye under a helm brow
def camera():
    icon = Icon()
    cx, cy = N // 2, int(N * 0.54)
    a, s = int(N * 0.30), int(N * 0.165)          # half width, half height of the almond
    R = (a * a + s * s) / (2 * s)

    # helm brow: a heavy plate that dips toward the nose (a stern V), like the edge of a visor slit
    brow, d = new_mask()
    top = cy - s - int(N * 0.15)
    t = 15 * S                                   # plate thickness
    d.polygon([
        (cx - a + 2 * S, top), (cx, top + 12 * S), (cx + a - 2 * S, top),
        (cx + a - 14 * S, top + t), (cx, top + 12 * S + t), (cx - a + 14 * S, top + t),
    ], fill=255)
    icon.layer(as_bool(brow))

    # almond: intersection of two circles
    up, du = new_mask()
    circle(du, cx, cy - s + R, R, fill=255)
    lo, dl = new_mask()
    circle(dl, cx, cy + s - R, R, fill=255)
    almond = as_bool(up) & as_bool(lo)
    icon.layer(almond)

    # iris ring and pupil, clipped to the almond so the lids cut them
    ring = thick_arc_mask(cx, cy, int(N * 0.125), 6 * S, 0, 360) & almond
    icon.ink(ring)
    pupil, dp = new_mask()
    circle(dp, cx, cy, int(N * 0.062), fill=255)
    icon.ink(as_bool(pupil) & almond)

    return icon


# ---------------------------------------------------------------- music: a cast bell with a note
def music():
    icon = Icon()
    bx = int(N * 0.40)                  # bell axis

    # hanger loop
    loop = thick_arc_mask(bx, int(N * 0.225), int(N * 0.05), 9 * S, 180, 360)
    icon.layer(loop)

    # bell body: crown dome, waist, flared lip
    body, d = new_mask()
    crown_y, lip_y = int(N * 0.25), int(N * 0.70)
    pts = []
    half = lambda t: (0.17 + 0.03 * t + 0.13 * t ** 3) * N   # flare grows toward the lip
    steps = 24
    for i in range(steps + 1):
        t = i / steps
        pts.append((bx + half(t), crown_y + 30 * S + t * (lip_y - crown_y - 30 * S)))
    right = pts
    left = [(2 * bx - x, y) for x, y in reversed(pts)]
    dome_r = half(0)
    d.polygon(right + left, fill=255)
    d.pieslice((bx - dome_r, crown_y, bx + dome_r, crown_y + 2 * 30 * S + 2 * 0), 180, 360, fill=255)
    d.rectangle((bx - dome_r, crown_y + 30 * S, bx + dome_r, crown_y + 34 * S), fill=255)
    body_mask = as_bool(body)

    # clapper hangs under the lip, drawn before the body so the body overlaps it
    clap, dc = new_mask()
    circle(dc, bx, lip_y + int(N * 0.06), int(N * 0.045), fill=255)
    icon.layer(as_bool(clap))

    # cast bands: two ink rings across the body
    bands, db = new_mask()
    for y in (crown_y + int(N * 0.10), lip_y - int(N * 0.08)):
        db.rectangle((0, y, N, y + 4 * S), fill=255)
    icon.layer(body_mask, ink_marks=as_bool(bands))

    # lip: a rounded rim band under the body
    lip, dl = new_mask()
    hw = half(1) + 8 * S
    dl.rounded_rectangle((bx - hw, lip_y - 6 * S, bx + hw, lip_y + 14 * S), radius=10 * S, fill=255)
    icon.layer(as_bool(lip))

    # eighth note, upper right, ringing off the bell like the speaker's waves
    note, dn = new_mask()
    nx, top, bot = int(N * 0.80), int(N * 0.20), int(N * 0.52)
    stem = 9 * S
    dn.rectangle((nx - stem, top, nx, bot), fill=255)
    head = Image.new("L", (N, N), 0)
    dh = ImageDraw.Draw(head)
    hx, hy, hrx, hry = nx - int(N * 0.045), bot, int(N * 0.058), int(N * 0.040)
    dh.ellipse((hx - hrx, hy - hry, hx + hrx, hy + hry), fill=255)
    head = head.rotate(22, center=(hx, hy), resample=Image.BICUBIC)
    flag = []
    for i in range(13):
        t = i / 12
        flag.append((nx + t * N * 0.075, top + t * N * 0.07 + math.sin(t * math.pi) * -N * 0.01))
    for i in range(12, -1, -1):
        t = i / 12
        flag.append((nx + t * N * 0.06, top + N * 0.045 + t * N * 0.09))
    dn.polygon(flag, fill=255)
    note_mask = as_bool(note) | as_bool(head)
    icon.layer(note_mask)
    return icon


if __name__ == "__main__":
    out = []
    for name, fn in (("SettingsCamera", camera), ("SettingsMusic", music)):
        set_stroke(6 * S)
        k = fn().fit_scale()                      # how much the fit will shrink or grow it
        set_stroke(round(6 * S / k))              # so the halo ends up 6 px after the fit
        out.append(fn().save(os.path.join(HERE, name + ".png")))

    # side-by-side preview of all three at 48 px (on the dark window panel colour and on white)
    names = ["SettingsCamera", "SettingsMusic", "SettingsSound"]
    icons = [Image.open(os.path.join(HERE, n + ".png")).convert("RGBA") for n in names]
    pad, size = 16, 48
    rows = [(30, 30, 40), (255, 255, 255)]
    sheet = Image.new("RGBA", (pad + len(icons) * (size + pad), pad + len(rows) * (size + pad)), (0, 0, 0, 0))
    for r, bg in enumerate(rows):
        y = pad + r * (size + pad)
        ImageDraw.Draw(sheet).rectangle((0, y - pad // 2, sheet.width, y + size + pad // 2), fill=bg + (255,))
        for i, ic in enumerate(icons):
            small = ic.resize((size, size), Image.LANCZOS)
            sheet.alpha_composite(small, (pad + i * (size + pad), y))
    out.append(os.path.join(HERE, "preview_48.png"))
    sheet.save(out[-1])
    print("\n".join(out))
