"""compose_sheet.py - the gothic pass kit sheet (system Python + Pillow): the gothic town-kit pieces (art/town/renders/kit)
and the gothic dressing set (art/gothic/renders), one labelled tile each (every render has the 5.8-stud hooded scale
figure beside the piece).  Also strips text chunks (Blender writes the file path into them) from every render PNG.
usage: python compose_sheet.py      ->  renders/GothicKitSheet.png
"""
import os, json, glob
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TOWN = os.path.join(HERE, "..", "town")
TOWN_PIECES = ["Wall_Plain", "Wall_Window", "Wall_Door", "Wall_Corner", "Buttress", "Roof_Slate",
               "Dormer", "Tower_Round", "Cap_Spire", "Door_Arched", "Window_Arched", "Chimney"]
SET_PIECES = ["Pillar_Broken", "Ruin_WallEnd", "Rubble_Pile", "Fence_Iron", "Gate_Iron", "Brazier",
              "Lantern_Bracket", "Banner_Tattered", "Clutter_Stores", "Candle_Group"]
TW, TH, COLS, HEAD, LAB = 520, 404, 6, 86, 34


def font(sz, bold=False):
    for f in (("arialbd.ttf" if bold else "arial.ttf"), "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def strip(path):
    """re-save a PNG with pixels only (no tEXt/iTXt/zTXt chunks)."""
    im = Image.open(path)
    im.load()
    clean = Image.new(im.mode, im.size)
    clean.putdata(list(im.getdata()))
    clean.save(path, optimize=True)


def tris(json_path):
    try:
        return json.load(open(json_path)).get("tris_total") or json.load(open(json_path)).get("tris")
    except Exception:
        return None


def main():
    tiles = [(p, os.path.join(TOWN, "renders", "kit", p + ".png"), os.path.join(TOWN, "kit", p + ".json"), "town kit") for p in TOWN_PIECES]
    tiles += [(p, os.path.join(HERE, "renders", p + ".png"), os.path.join(HERE, "kit", p + ".json"), "gothic set") for p in SET_PIECES]
    rows = (len(tiles) + COLS - 1) // COLS
    sheet = Image.new("RGB", (TW * COLS, HEAD + rows * (TH + LAB)), (14, 16, 20))
    d = ImageDraw.Draw(sheet)
    d.text((24, 14), "Hollowmere gothic pass - town kit (top) + gothic dressing set", font=font(34, True), fill=(214, 218, 226))
    d.text((24, 54), "Cycles, cold moonlight + warm practicals, light mist.  Hooded figure = 5.8 studs.  Blender units = studs.",
           font=font(20), fill=(150, 158, 170))
    for i, (name, png, js, kind) in enumerate(tiles):
        x, y = (i % COLS) * TW, HEAD + (i // COLS) * (TH + LAB)
        if os.path.exists(png):
            im = Image.open(png).convert("RGB")
            im = im.resize((TW, int(im.height * TW / im.width)))
            sheet.paste(im.crop((0, (im.height - TH) // 2, TW, (im.height - TH) // 2 + TH)), (x, y))
        else:
            d.text((x + 20, y + 20), "missing render", font=font(20), fill=(200, 80, 80))
        t = tris(js)
        d.rectangle((x, y + TH, x + TW, y + TH + LAB), fill=(22, 25, 31))
        d.text((x + 12, y + TH + 6), name, font=font(20, True), fill=(220, 222, 228))
        d.text((x + TW - 12, y + TH + 8), f"{kind}  {t} tris" if t else kind, font=font(16), fill=(140, 148, 160), anchor="ra")
        d.line((x, y, x, y + TH + LAB), fill=(8, 9, 12), width=2)
    out = os.path.join(HERE, "renders", "GothicKitSheet.png")
    sheet.save(out, optimize=True)
    print("sheet", out, sheet.size)
    pngs = glob.glob(os.path.join(HERE, "renders", "*.png")) + glob.glob(os.path.join(TOWN, "renders", "kit", "*.png")) \
        + glob.glob(os.path.join(TOWN, "renders", "tavern", "*.png"))
    for p in pngs:
        strip(p)
    print("stripped", len(pngs), "PNGs")


if __name__ == "__main__":
    main()
