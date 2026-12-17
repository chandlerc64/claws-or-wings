# gorget_preview.py - before/after of the Ironbound upper-chest plate (gorget_detail.py) from the GAME GLBs on the
# blocky R15 body: a front 3/4 and the waist-up icon frame (also shown at 150 px), dim violet key + warm rim, and a
# violet-sky / dark-ground world so metal mirrors what it mirrors in Roblox (the old lens plate's "frown" was that
# horizon reflected across its bent lower half).
#   blender -b --factory-startup --python-exit-code 1 -P gorget_preview.py -- <export_dir> <tag>
#       -> renders/_tmp/gorget_<tag>_{front34,waist}.png
#   py gorget_preview.py sheet     (plain python, PIL) -> renders/IronboundGorget_before_after.png
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import helm_preview as hp

hp.PREFIX = "gorget"
hp.SKY = True
# (yaw from the face, pitch, distance, lens, look-at offset from the Head centre, res)
hp.SHOTS = {"front34": (30, 4, 6.0, 55, -1.05, (900, 900)),
            "waist": (28, 6, 6.6, 50, -0.85, (900, 900))}


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype("arialbd.ttf", 26)
        small = ImageFont.truetype("arial.ttf", 20)
    except OSError:
        font = small = ImageFont.load_default()
    T, S = 600, 150
    out = Image.new("RGB", (2 * T + S + 4 * 12, 2 * (T + 44) + 70), (10, 8, 14))
    d = ImageDraw.Draw(out)
    d.text((14, 14), "Ironbound chest plate: BEFORE lens plackart (live v96) | AFTER 3 shingled lames. Game GLBs, "
                     "violet key + warm rim. Right: 150 px.", fill=(235, 225, 210), font=small)
    y = 56
    for tag in ("before", "after"):
        d.text((14, y), tag.upper(), fill=(235, 225, 210) if tag == "after" else (160, 150, 140), font=font)
        y += 36
        a = Image.open(os.path.join(hp.TMP, f"gorget_{tag}_front34.png")).convert("RGB")
        w = Image.open(os.path.join(hp.TMP, f"gorget_{tag}_waist.png")).convert("RGB")
        out.paste(a.resize((T, T), Image.LANCZOS), (12, y))
        out.paste(w.resize((T, T), Image.LANCZOS), (T + 24, y))
        out.paste(w.resize((S, S), Image.LANCZOS), (2 * T + 36, y))
        d.text((2 * T + 36, y + S + 6), "150 px", fill=(190, 180, 170), font=small)
        y += T + 8
    out.save(os.path.join(HERE, "renders", "IronboundGorget_before_after.png"), optimize=True)
    for tag in ("before", "after"):
        Image.open(os.path.join(hp.TMP, f"gorget_{tag}_waist.png")).convert("RGB").resize((S, S), Image.LANCZOS).save(
            os.path.join(hp.TMP, f"gorget_{tag}_150.png"))
    print("sheet ok", out.size)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if args and args[0] == "sheet":
        sheet()
    else:
        hp.render(args[0], args[1])
