"""Before/after PREVIEWS of the run-885 HUD colour pass, painted over the real run-872 shots.

Not an in-engine capture: no Studio was free on the PC this ran on. Each skinned button / bar is re-drawn from the
GameUI pack's own layer recipe (assets/ui/GameUI.json: Lip, Container face gradient, Effect stripe gradient, Inner rim,
Outer ink) with the palettes in UiPackConfig. The "before" panel is drawn with the old palettes too, so it can be
compared with the real shot to check the recipe; the "after" panel uses the new ones.

Run from DarkFantasy3/: python docs/shots/hud_run885/make_previews.py
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, "..", "run872")
BOLD = "C:/Windows/Fonts/seguibl.ttf"
INK = (25, 25, 25)

PAL = {  # UiPackConfig.Colors (before: Green / Red / Blue / Gray, run 872 Blood / Iron; after: the run-885 set)
    "Green": dict(Top=(255, 255, 0), Bottom=(21, 255, 0), Lip=(7, 138, 0)),
    "Red": dict(Top=(255, 0, 140), Bottom=(255, 0, 4), Lip=(138, 0, 0)),
    "Blue": dict(Top=(144, 235, 253), Bottom=(7, 126, 254), Lip=(0, 71, 138)),
    "Gray": dict(Top=(190, 190, 190), Bottom=(75, 75, 75), Lip=(63, 63, 63)),
    "OldIron": dict(Top=(104, 102, 112), Bottom=(38, 37, 44), Lip=(18, 17, 22)),
    "OldBlood": dict(Top=(150, 44, 38), Bottom=(82, 16, 18), Lip=(42, 8, 10)),
    "Blood": dict(Top=(150, 44, 38), Bottom=(82, 16, 18), Lip=(42, 8, 10), Rim=(196, 104, 84), Sheen=((226, 150, 128), 0.82)),
    "Iron": dict(Top=(74, 72, 80), Bottom=(28, 27, 32), Lip=(14, 13, 16), Rim=(118, 114, 124), Sheen=((150, 146, 158), 0.86)),
    "Ember": dict(Top=(92, 74, 64), Bottom=(36, 28, 28), Lip=(110, 48, 16), Rim=(232, 138, 58), Sheen=((240, 160, 90), 0.84)),
    "Rust": dict(Top=(184, 64, 44), Bottom=(104, 26, 22)),
    "Amber": dict(Top=(222, 190, 120), Bottom=(150, 108, 50)),
    "Steel": dict(Top=(140, 166, 192), Bottom=(56, 80, 112)),
}
PACK_SHEEN, PACK_RIM = ((255, 255, 255), 0.5), (255, 255, 255)
# the Effect frame's stripe transparency gradient (Rotation 21), from GameUI.json
STRIPES = [(0, 1), (0.0237, 0.247), (0.1297, 1), (0.2768, 0.247), (0.3479, 1), (0.3628, 0.253), (0.6559, 1),
           (0.8367, 0.284), (0.8404, 1), (0.9913, 0.237), (1, 1)]


def lerp(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def stripe_t(t):
    for (t0, v0), (t1, v1) in zip(STRIPES, STRIPES[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * ((t - t0) / (t1 - t0) if t1 > t0 else 0)
    return 1


def font(px):
    return ImageFont.truetype(BOLD, max(6, int(px)))


def text3d(img, box, text, size, fill=(255, 255, 255)):
    """The pack's 3D label: a dark base a little lower, the white top with a dark ink outline."""
    d = ImageDraw.Draw(img)
    f = font(size)
    x0, y0, x1, y1 = box
    w, h = d.textbbox((0, 0), text, font=f)[2:]
    x, y = (x0 + x1 - w) / 2, (y0 + y1 - h) / 2 - size * 0.12
    stroke = max(1, round(size * 0.09))
    d.text((x, y + stroke), text, font=f, fill=INK, stroke_width=stroke, stroke_fill=INK)
    d.text((x, y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=INK)


def button(img, box, pal, text):
    p = PAL[pal]
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d = ImageDraw.Draw(img)
    d.rectangle(box, fill=p["Lip"])
    fh = round(h * 0.955)
    sheen_c, sheen_t = p.get("Sheen", PACK_SHEEN)
    th, cth = math.cos(math.radians(21)), math.sin(math.radians(21))
    span = abs(th) + abs(cth)
    px = img.load()
    for yy in range(fh):
        base = lerp(p["Top"], p["Bottom"], yy / max(1, fh - 1))
        for xx in range(w):
            u, v = xx / w - 0.5, yy / fh - 0.5
            t = 0.5 + (u * th + v * cth) / span
            a = (1 - sheen_t) * (1 - stripe_t(t))
            px[x0 + xx, y0 + yy] = lerp(base, sheen_c, a)
    rim = p.get("Rim", PACK_RIM)
    r = max(1, round(w * 0.021))
    for i in range(r):  # Inner rim stroke, 0.33 transparent, fading Rim -> Top like the pack's rim gradient
        for xx in range(x0 + i, x1 - i):
            for yy in (y0 + i, y0 + fh - 1 - i):
                px[xx, yy] = lerp(px[xx, yy], rim, 0.67)
        for yy in range(y0 + i, y0 + fh - i):
            for xx in (x0 + i, x1 - 1 - i):
                px[xx, yy] = lerp(px[xx, yy], lerp(rim, p["Top"], (yy - y0) / fh), 0.67)
    d.rectangle(box, outline=(10, 9, 12), width=max(2, round(h * 0.05)))
    text3d(img, (x0, y0, x1, y0 + fh), text, fh * 0.62)


def bar(img, box, pal, number=None):
    p = PAL[pal]
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    for yy in range(y0, y1):
        d.line((x0, yy, x1, yy), fill=lerp(p["Top"], p["Bottom"], (yy - y0) / max(1, y1 - y0 - 1)))
    d.rectangle(box, outline=(12, 10, 12), width=1)
    if number:
        text3d(img, box, number, (y1 - y0) * 0.95)


def label(img, text, where):
    d = ImageDraw.Draw(img)
    f = font(max(12, img.height // 26))
    w, h = d.textbbox((0, 0), text, font=f)[2:]
    x, y = (8, 8) if where == "tl" else (img.width - w - 8, img.height - h - 10)
    d.rectangle((x - 6, y - 2, x + w + 6, y + h + 8), fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=(255, 230, 160))


def pair(before, after, name, title):
    out = Image.new("RGB", (before.width, before.height * 2 + 6), (0, 0, 0))
    label(before, "BEFORE (run 872, real shot)", "tl")
    label(after, "AFTER (run 885 preview, palettes from UiPackConfig)", "tl")
    out.paste(before, (0, 0))
    out.paste(after, (0, before.height + 6))
    path = os.path.join(HERE, name)
    out.save(path, quality=92)
    print(path, title)


# ---------------------------------------------------------------- phone HUD (iPhone 13 landscape, 843x388)
phone = Image.open(os.path.join(SHOTS, "03_phone_hud_blood_iron.jpg")).convert("RGB")
check = phone.copy()  # the recipe drawn with the OLD palettes over the real shot, to compare
button(check, (621, 104, 773, 166), "OldBlood", "STRIKE")
button(check, (621, 174, 773, 236), "OldIron", "SKILL")
check.crop((600, 90, 790, 250)).resize((380, 320)).save(os.path.join(HERE, "recipe_check_old_palettes.png"))

after = phone.copy()
button(after, (621, 104, 773, 166), "Blood", "STRIKE")
button(after, (621, 174, 773, 236), "Iron", "SKILL")
bar(after, (311, 353, 418, 366), "Steel", "155 / 155")
bar(after, (432, 353, 542, 366), "Amber")
bar(after, (311, 368, 542, 385), "Rust", "106 / 106")
pair(phone.copy(), after, "01_phone_hud_before_after.jpg", "phone HUD")

# ---------------------------------------------------------------- PC Settings (2536x1215 capture)
pc = Image.open(os.path.join(SHOTS, "06_settings_new_icons.jpg")).convert("RGB")
after = pc.copy()
d = ImageDraw.Draw(after)
rows = [("First or third person (V)", "FIRST", 545), ("Village and dungeon music", "100%", 738), ("Effects and ambience", "100%", 931)]
desc_box = (945, 0, 1470, 0)
size = None
for text, _, cy in rows:  # EvenText: the largest size the LONGEST description fits in its box at
    for s in range(80, 8, -1):
        w = d.textbbox((0, 0), text, font=font(s))[2]
        if w <= desc_box[2] - desc_box[0]:
            size = min(size or 999, s)
            break
from PIL import ImageFilter
bg = after.getpixel((1000, 610))  # the row's own navy fill (clear of the old glow)
for text, value, cy in rows:
    d.rectangle((940, cy - 45, 1475, cy + 45), fill=bg)
    d.rectangle((1478, cy - 81, 1733, cy + 81), fill=bg)  # clear the old green UIShadow glow
    glow = Image.new("L", after.size, 0)
    ImageDraw.Draw(glow).rectangle((1497, cy - 45, 1718, cy + 45), fill=150)
    glow = glow.filter(ImageFilter.GaussianBlur(9))
    after.paste(Image.new("RGB", after.size, (170, 92, 40)), (0, 0), glow)  # Ember's Shadow (UIShadow) glow
    text3d(after, (945, cy - 40, 1470, cy + 40), text, size)
    button(after, (1497, cy - 45, 1718, cy + 45), "Ember", value)
bar(after, (1090, 1112, 1450, 1142), "Amber")
bar(after, (890, 1158, 1645, 1202), "Rust", "156 / 156")
pair(pc.copy(), after, "02_pc_settings_before_after.jpg", "PC Settings + vitals")

# the OFF state (blackened iron) and SKIP (oxblood) beside ON (ember), at the window's size
states = Image.new("RGB", (780, 130), (22, 24, 34))
for i, (pal, text) in enumerate((("Ember", "100%"), ("Iron", "OFF"), ("Blood", "SKIP"))):
    button(states, (20 + i * 255, 20, 241 + i * 255, 110), pal, text)
states.save(os.path.join(HERE, "03_settings_value_states.png"))
print(os.path.join(HERE, "03_settings_value_states.png"))

# ---------------------------------------------------------------- phone Settings (iPhone 13 landscape)
ph = Image.open(os.path.join(SHOTS, "04_phone_settings.jpg")).convert("RGB")
after = ph.copy()
d = ImageDraw.Draw(after)
rows = [("First or third person (V)", "FIRST", 166), ("Village and dungeon music", "100%", 225), ("Effects and ambience", "100%", 283)]
x0, x1 = 328, 476  # the description box
size = min(next(s for s in range(30, 4, -1) if d.textbbox((0, 0), t, font=font(s))[2] <= x1 - x0) for t, _, _ in rows)
bg = after.getpixel((300, 186))
for text, value, cy in rows:
    d.rectangle((x0 - 4, cy - 14, x1 + 6, cy + 14), fill=bg)
    d.rectangle((483, cy - 22, 559, cy + 22), fill=bg)
    glow = Image.new("L", after.size, 0)
    ImageDraw.Draw(glow).rectangle((489, cy - 15, 555, cy + 15), fill=150)
    after.paste(Image.new("RGB", after.size, (170, 92, 40)), (0, 0), glow.filter(ImageFilter.GaussianBlur(3)))
    text3d(after, (x0, cy - 12, x1, cy + 12), text, size)
    button(after, (489, cy - 15, 555, cy + 15), "Ember", value)
bar(after, (311, 353, 418, 366), "Steel", "155 / 155")
bar(after, (432, 353, 542, 366), "Amber")
bar(after, (311, 368, 542, 385), "Rust", "106 / 106")
pair(ph.copy(), after, "04_phone_settings_before_after.jpg", "phone Settings")
