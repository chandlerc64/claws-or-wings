# beforeafter.py - session-5 review sheet: the old render (left) next to the new one (right), one row per shot.
#   python beforeafter.py <out.jpg> <old1.jpg> <new1.png> [<old2> <new2> ...]
import sys
from PIL import Image, ImageDraw

out, files = sys.argv[1], sys.argv[2:]
W, H, PAD = 800, 450, 8
rows = list(zip(files[0::2], files[1::2]))
sheet = Image.new("RGB", (W * 2 + PAD * 3, (H + PAD) * len(rows) + PAD), (12, 12, 16))
d = ImageDraw.Draw(sheet)
for i, (old, new) in enumerate(rows):
    y = PAD + i * (H + PAD)
    for j, p in enumerate((old, new)):
        im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
        x = PAD + j * (W + PAD)
        sheet.paste(im, (x, y))
        d.rectangle((x, y, x + 70, y + 22), fill=(0, 0, 0))
        d.text((x + 6, y + 5), "BEFORE" if j == 0 else "AFTER", fill=(230, 230, 230))
sheet.save(out, quality=88)
print("sheet", out, sheet.size)
