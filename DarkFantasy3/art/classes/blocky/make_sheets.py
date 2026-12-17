# make_sheets.py - turnaround, wear close-up, flat (game-like) and bar-comparison sheets for the blocky classes.
# Run after the render, close and flat stages of build_blocky.py:  py make_sheets.py
#   renders/<Class>_turnaround.png, <Class>_wear.png, <Class>_flat.png, Classes_vs_Voidcrystal.png
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "renders")
BAR = os.path.join(HERE, "..", "..", "armor", "souls", "renders", "Voidcrystal_turnaround.png")
BG = (10, 11, 16)
VIEWS = [("front", "FRONT"), ("side", "SIDE"), ("back", "BACK"), ("3q", "3/4")]
CLOSE = {
    "Wizard": [("hood", "deep cowl, pointed arch opening, peak swept back"),
               ("mantle_clasp", "dagged wool mantle, stand collar, iron clasp"),
               ("belt_kit", "belt, cord, grimoire on a chain, vials, pouches"),
               ("bell_sleeve", "bell sleeve over a buckled arm strap, glove"),
               ("hem_boots", "torn robe hem over the under-robe, strapped boots"),
               ("back", "staff slung across the back on two straps")],
    "Rogue": [("hood_mask", "close hood, face wrap"), ("harness", "jerkin placket and studs, bandolier, four knives"),
              ("belt_gear", "belt, dagger in a frog, pouches, vial"), ("bracer", "laced bracer, studded glove"),
              ("boots", "tall boots: flared top, cuff, buckled straps"), ("cape", "torn cape over the shoulders")],
}
TITLES = {"Wizard": "WIZARD  -  blocky R15  -  layered wool robe, hood, mantle, belt kit, staff",
          "Rogue": "ROGUE  -  blocky R15  -  leather jerkin, hood and wrap, cape, bandolier, tall boots"}


def font(size):
    for f in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def fit(im, h):
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def label(d, x, y, text, size=22):
    f = font(size)
    w = d.textlength(text, font=f)
    d.rectangle((x, y, x + w + 20, y + size + 14), fill=(0, 0, 0))
    d.text((x + 10, y + 6), text, fill=(232, 228, 240), font=f)


def strip_row(files, labels, title, out, H=900):
    gap, top = 12, 70
    panels = [fit(Image.open(f).convert("RGB"), H) for f in files]
    W = sum(p.width for p in panels) + gap * (len(panels) + 1)
    S = Image.new("RGB", (W, H + top + gap), BG)
    d = ImageDraw.Draw(S)
    d.text((gap, 16), title, fill=(220, 214, 236), font=font(32))
    x = gap
    for im, lab in zip(panels, labels):
        S.paste(im, (x, top))
        label(d, x, top, lab)
        x += im.width + gap
    S.save(out)
    print(out, S.size)
    return out


def wear(s):
    tile, gap, top, cols = 600, 12, 70, 3
    items = CLOSE[s]
    rows = (len(items) + cols - 1) // cols
    S = Image.new("RGB", (cols * tile + (cols + 1) * gap, top + rows * (tile + gap)), BG)
    d = ImageDraw.Draw(S)
    d.text((gap, 16), TITLES[s].split("  -  ")[0] + "  -  close-ups", fill=(220, 214, 236), font=font(32))
    for k, (key, lab) in enumerate(items):
        im = Image.open(os.path.join(R, f"{s}_close_{key}.png")).convert("RGB").resize((tile, tile), Image.LANCZOS)
        x, y = gap + (k % cols) * (tile + gap), top + (k // cols) * (tile + gap)
        S.paste(im, (x, y))
        label(d, x, y + tile - 40, lab, size=18)
    out = os.path.join(R, f"{s}_wear.png")
    S.save(out)
    print(out, S.size)


def versus():
    """the bar (Voidcrystal turnaround) above both class turnarounds, same width: the honest side-by-side"""
    rows = [Image.open(BAR).convert("RGB")] + [Image.open(os.path.join(R, f"{s}_turnaround.png")).convert("RGB")
                                               for s in ("Wizard", "Rogue")]
    W = max(r.width for r in rows)
    rows = [r.resize((W, round(r.height * W / r.width)), Image.LANCZOS) for r in rows]
    S = Image.new("RGB", (W, sum(r.height for r in rows)), BG)
    y = 0
    for r in rows:
        S.paste(r, (0, y))
        y += r.height
    S.thumbnail((2400, 4000))
    out = os.path.join(R, "Classes_vs_Voidcrystal.png")
    S.save(out)
    print(out, S.size)


for s in ("Wizard", "Rogue"):
    strip_row([os.path.join(R, f"{s}_{v}.png") for v, _ in VIEWS], [l for _, l in VIEWS], TITLES[s],
              os.path.join(R, f"{s}_turnaround.png"))
    wear(s)
    strip_row([os.path.join(R, f"{s}_flat_{v}.png") for v, _ in VIEWS], [l for _, l in VIEWS],
              TITLES[s].split("  -  ")[0] + "  -  flat base colour (game-like read)", os.path.join(R, f"{s}_flat.png"),
              H=720)
versus()
