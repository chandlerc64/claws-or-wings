"""compose_sheets.py - contact sheets from the night renders (plain Python + PIL, run after the Blender builds).
  renders/kit/KitSheet.png        every kit piece, labelled
  renders/tavern/TavernSheet.png  the tavern shots (gothic pass: street eye-level, 2 exteriors, 2 interiors), labelled
  _compare/*_compare.png          each sheet beside one of Chandler's references and one real night photo
                                  (git-ignored: third-party images stay out of the public repo; posted in Relay only)
usage: python compose_sheets.py [chandler_ref.png] [real_photo.jpg] ["photo credit"]"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = ["Wall_Plain", "Wall_Window", "Wall_Door", "Wall_Corner", "Buttress", "Timber_Storey", "Timber_Storey_Window",
       "Roof_Slate", "Dormer", "Chimney", "Door_Arched", "Window_Arched", "Window_Square", "Tower_Round", "Cap_Spire",
       "Cobble_Tile", "Lantern_Post", "Prop_Crates", "Prop_Cart"]
TAV = ["street_eye", "ext_front_34", "ext_back_34", "int_hall_from_door", "int_hearth"]


def font(sz, bold=False):
    for f in (("segoeuib.ttf" if bold else "segoeui.ttf"), "arial.ttf"):
        try:
            return ImageFont.truetype("C:/Windows/Fonts/" + f, sz)
        except OSError:
            continue
    return ImageFont.load_default()


def sheet(folder, names, cols, tw, out, title):
    ims = [(n, os.path.join(folder, n + ".png")) for n in names if os.path.exists(os.path.join(folder, n + ".png"))]
    a = Image.open(ims[0][1]); th = int(tw * a.height / a.width)
    rows = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (cols * tw, rows * th + 56), (14, 16, 20))
    d = ImageDraw.Draw(S)
    d.text((14, 12), title, font=font(26, True), fill=(236, 226, 205))
    for i, (n, p) in enumerate(ims):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, 56 + (i // cols) * th
        S.paste(im, (x, y))
        d.rectangle([x, y, x + 8 + d.textlength(n, font=font(18)) + 8, y + 30], fill=(0, 0, 0))
        d.text((x + 8, y + 4), n, font=font(18), fill=(236, 226, 205))
    S.save(out, optimize=True)
    return out


def compare(sheet_path, ref, photo, credit, out):
    S = Image.open(sheet_path).convert("RGB")
    colw = int(S.height * 0.42)
    side = Image.new("RGB", (colw, S.height), (14, 16, 20))
    d = ImageDraw.Draw(side)
    half = (S.height - 20) // 2
    for k, (p, label) in enumerate(((ref, "Chandler's reference"), (photo, "Real photo: " + credit))):
        if not (p and os.path.exists(p)):
            continue
        im = Image.open(p).convert("RGB")
        sc = min(colw / im.width, (half - 40) / im.height)
        im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
        y0 = 10 + k * (half + 10)
        side.paste(im, ((colw - im.width) // 2, y0 + 36))
        d.text((12, y0 + 6), label, font=font(17, True), fill=(236, 226, 205))
    C = Image.new("RGB", (colw + S.width, S.height), (14, 16, 20))
    C.paste(side, (0, 0)); C.paste(S, (colw, 0))
    C.save(out)
    return out


if __name__ == "__main__":
    ks = sheet(os.path.join(HERE, "renders", "kit"), KIT, 5, 540, os.path.join(HERE, "renders", "kit", "KitSheet.png"),
               "Hollowmere town kit - gothic pass, night (Cycles, scanned CC0 PBR, 5.8-stud figure for scale)")
    ts = sheet(os.path.join(HERE, "renders", "tavern"), TAV, 4, 800, os.path.join(HERE, "renders", "tavern", "TavernSheet.png"),
               "The Gilded Raven - gothic pass, night: street eye-level, exterior x2, interior x2")
    ref = sys.argv[1] if len(sys.argv) > 1 else None
    photo = sys.argv[2] if len(sys.argv) > 2 else None
    credit = sys.argv[3] if len(sys.argv) > 3 else ""
    if ref or photo:
        os.makedirs(os.path.join(HERE, "_compare"), exist_ok=True)
        print(compare(ks, ref, photo, credit, os.path.join(HERE, "_compare", "KitSheet_compare.png")))
        print(compare(ts, ref, photo, credit, os.path.join(HERE, "_compare", "TavernSheet_compare.png")))
    print(ks, ts)
