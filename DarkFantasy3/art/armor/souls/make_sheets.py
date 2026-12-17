# make_sheets.py - turnaround and wear close-up sheets for the souls pass.
# Run after the render + close stages:  py make_sheets.py  -> renders/<Set>_turnaround.png, renders/<Set>_wear.png
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "renders")
BG = (10, 11, 16)
VIEWS = [("front", "FRONT"), ("side", "SIDE"), ("back", "BACK"), ("3q", "3/4")]
CLOSE = {
    "Voidcrystal": [("chest_crack", "crystal erupting from the split breastplate"), ("back_eruption", "shoulder rupture above the cape"),
                    ("helm", "fluted helm, dim ember visor, cracked crown"), ("gauntlet", "gauntlet rupture, scratched edges"),
                    ("belt_hem", "sword belt, pouches, torn tabard hem"), ("knee_mud", "pointed poleyn, mud on the greave"),
                    ("cape", "heavy cape, torn and frayed hem")],
    "Ironbound": [("helm_dents", "dented helm, rust bleed"), ("arm_patch", "patched gambeson, plain couter"),
                  ("odd_pauldron", "mismatched pauldron from another harness"), ("rope_belt", "rope belt, sack pouch"),
                  ("hem", "dirty torn tabard, sewn patch"), ("greave_mud", "mud-caked greave and straps")],
}
TITLES = {"Voidcrystal": "VOIDCRYSTAL KNIGHT  -  endgame  -  souls pass: ancient, cursed, crystal through the plate",
          "Ironbound": "IRONBOUND  -  starter  -  souls pass: poor, patched, mismatched, real"}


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


def turnaround(s):
    H, gap, top = 900, 12, 70
    panels = [(fit(Image.open(os.path.join(R, f"{s}_{v}.png")).convert("RGB"), H), lab) for v, lab in VIEWS]
    W = sum(p.width for p, _ in panels) + gap * (len(panels) + 1)
    S = Image.new("RGB", (W, H + top + gap), BG)
    d = ImageDraw.Draw(S)
    d.text((gap, 16), TITLES[s], fill=(220, 214, 236), font=font(32))
    x = gap
    for im, lab in panels:
        S.paste(im, (x, top))
        label(d, x, top, lab)
        x += im.width + gap
    out = os.path.join(R, f"{s}_turnaround.png")
    S.save(out)
    print(out, S.size)


def wear(s):
    tile, gap, top, cols = 600, 12, 70, 4
    items = CLOSE[s]
    rows = (len(items) + cols - 1) // cols
    S = Image.new("RGB", (cols * tile + (cols + 1) * gap, top + rows * (tile + gap)), BG)
    d = ImageDraw.Draw(S)
    d.text((gap, 16), TITLES[s].split("  -  ")[0] + "  -  wear close-ups", fill=(220, 214, 236), font=font(32))
    for k, (key, lab) in enumerate(items):
        im = Image.open(os.path.join(R, f"{s}_close_{key}.png")).convert("RGB").resize((tile, tile), Image.LANCZOS)
        x, y = gap + (k % cols) * (tile + gap), top + (k // cols) * (tile + gap)
        S.paste(im, (x, y))
        label(d, x, y + tile - 40, lab, size=18)
    out = os.path.join(R, f"{s}_wear.png")
    S.save(out)
    print(out, S.size)


for s in ("Voidcrystal", "Ironbound"):
    turnaround(s)
    wear(s)
