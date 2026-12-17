# refsheet.py - session-4 review images: each rendered shot as a JPG, and a sheet pairing Chandler's references with
# the matching renders.
#   blender -b --factory-startup -P refsheet.py -- <out_dir> <renders_dir> <ref1> <shot1> [<ref2> <shot2> ...]
import bpy, os, sys
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
out, rdir, pairs = a[0], a[1], list(zip(a[2::2], a[3::2]))
sc = bpy.context.scene


def load(p):
    im = bpy.data.images.load(p)
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(h, w, 4)


def save_jpg(arr, p):
    h, w = arr.shape[:2]
    im = bpy.data.images.new("o", w, h)
    im.pixels.foreach_set(arr.ravel())
    im.filepath_raw = p
    im.file_format = "JPEG"
    im.save(filepath=p, quality=90)
    bpy.data.images.remove(im)


def fit_h(arr, H):
    h, w = arr.shape[:2]
    ys = (np.arange(H) * h / H).astype(int)
    W = int(w * H / h)
    xs = (np.arange(W) * w / W).astype(int)
    return arr[ys][:, xs]


for f in sorted(os.listdir(out)):
    if f.startswith("shot_") and f.endswith(".png"):
        save_jpg(load(os.path.join(out, f)), os.path.join(rdir, "df4_" + f[5:-4] + ".jpg"))
H = 450
rows = []
for ref, shot in pairs:
    r = fit_h(load(ref), H)
    s = fit_h(load(os.path.join(out, f"shot_{shot}.png")), H)
    gap = np.ones((H, 10, 4), np.float32)
    rows.append(np.concatenate([r, gap, s], 1))
W = max(r.shape[1] for r in rows)
rows = [np.concatenate([r, np.zeros((H, W - r.shape[1], 4), np.float32)], 1) if r.shape[1] < W else r for r in rows]
sheet = []
for r in reversed(rows):  # blender images are bottom-up
    sheet += [r, np.ones((10, W, 4), np.float32)]
save_jpg(np.concatenate(sheet[:-1], 0), os.path.join(rdir, "df4_refs.jpg"))
print("sheet done")
