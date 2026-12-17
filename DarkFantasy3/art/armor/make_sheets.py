# make_sheets.py - turnaround sheets: Chandler's reference first, then front / side / back / 3-4, labelled.
# Run after the render stage:  py make_sheets.py   -> renders/<Set>_turnaround.png
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "renders")
REF = os.path.join(HERE, "reference", "voidcrystal_reference.png")
VIEWS = [("front", "FRONT"), ("side", "SIDE"), ("back", "BACK"), ("3q", "3/4")]
H = 900
BG = (14, 11, 24)


def font(size):
    for f in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def fit(im, h):
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def sheet(set_name, title):
    panels = [(fit(Image.open(REF).convert("RGB"), H), "REFERENCE")]
    panels += [(fit(Image.open(os.path.join(R, f"{set_name}_{v}.png")).convert("RGB"), H), lab) for v, lab in VIEWS]
    gap, top = 12, 70
    W = sum(p.width for p, _ in panels) + gap * (len(panels) + 1)
    S = Image.new("RGB", (W, H + top + gap), BG)
    d = ImageDraw.Draw(S)
    d.text((gap, 14), title, fill=(225, 205, 255), font=font(36))
    x = gap
    for im, lab in panels:
        S.paste(im, (x, top))
        d.rectangle((x, top, x + 170, top + 40), fill=(0, 0, 0))
        d.text((x + 10, top + 6), lab, fill=(235, 225, 255), font=font(24))
        x += im.width + gap
    out = os.path.join(R, f"{set_name}_turnaround.png")
    S.save(out)
    print(out, S.size)


sheet("Voidcrystal", "VOIDCRYSTAL KNIGHT  -  endgame set  -  Dark Fantasy 3")
sheet("Ironbound", "IRONBOUND  -  starter set  -  Dark Fantasy 3")
