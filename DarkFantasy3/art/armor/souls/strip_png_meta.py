"""strip_png_meta.py - re-save PNGs without text chunks (Blender stamps the local .blend path into them).
usage: py strip_png_meta.py <png or folder> [...]   Run on renders/ before every push: the repo is shared."""
import os
import sys
from PIL import Image


def strip(path):
    im = Image.open(path)
    if not im.text:
        return False
    im.load()
    clean = Image.new(im.mode, im.size)
    clean.putdata(list(im.getdata()))
    clean.save(path, "PNG", optimize=True)
    return True


if __name__ == "__main__":
    files = []
    for a in sys.argv[1:]:
        if os.path.isdir(a):
            files += [os.path.join(a, f) for f in sorted(os.listdir(a)) if f.lower().endswith(".png")]
        else:
            files.append(a)
    n = sum(strip(f) for f in files)
    left = [f for f in files if Image.open(f).text]
    print(f"stripped {n} of {len(files)}; still carrying text: {left}")
