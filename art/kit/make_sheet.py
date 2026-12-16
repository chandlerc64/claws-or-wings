"""make_sheet.py <Animal> [shot ...] - 3x3 render sheet from renders/painted into renders/<Animal>_sheet.png"""
import sys, os
from PIL import Image, ImageDraw

A = sys.argv[1]
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), A, "renders")
default = ["rest_three_quarter", "rest_side", "rest_front", "closeup_head", "closeup_back",
           "poseB_closeup_joints", "poseB_closeup_tail", "tailUpSwish_back", "eat_side"]
shots = sys.argv[2:] or default
shots = [s for s in shots if os.path.exists(os.path.join(here, "painted", s + ".png"))]
for extra in ("player_distance", "tailUp_side"):
    if len(shots) < 9 and os.path.exists(os.path.join(here, "painted", extra + ".png")) and extra not in shots:
        shots.append(extra)
shots = shots[:9]
TW, TH, HD = 600, 420, 40
sheet = Image.new("RGB", (TW * 3, (TH + HD) * 3), (30, 30, 30))
d = ImageDraw.Draw(sheet)
for i, s in enumerate(shots):
    im = Image.open(os.path.join(here, "painted", s + ".png")).convert("RGB")
    im.thumbnail((TW, TH))
    x, y = (i % 3) * TW, (i // 3) * (TH + HD)
    d.text((x + 10, y + 12), f"{A}: {s}", fill=(235, 235, 235))
    sheet.paste(im, (x + (TW - im.width) // 2, y + HD + (TH - im.height) // 2))
out = os.path.join(here, f"{A}_sheet.png")
sheet.save(out)
print("SHEET", out, shots)
