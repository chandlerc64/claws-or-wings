# regrade.py - re-run the post grade on rendered EXRs and write the review JPGs + a before/after sheet.
#   blender -b --factory-startup -P regrade.py -- <out_dir> <renders_dir>
import bpy, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mood
out, rdir = sys.argv[sys.argv.index("--") + 1:][:2]
sc = bpy.context.scene
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = float(os.environ.get("DF3_EXPOSURE", "0.9"))
names = sorted(f[5:-4] for f in os.listdir(out) if f.startswith("shot_") and f.endswith(".exr"))
def load(p):
    im = bpy.data.images.load(p); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)
def save_jpg(a, p):
    h, w = a.shape[:2]
    im = bpy.data.images.new("o", w, h); im.pixels.foreach_set(a.ravel())
    im.filepath_raw = p; im.file_format = "JPEG"; sc.render.image_settings.quality = 92
    im.save(filepath=p, quality=92) if bpy.app.version >= (4, 0) else im.save()
    bpy.data.images.remove(im)
for n in names:
    png = os.path.join(out, f"shot_{n}.png")
    mood.post(sc, os.path.join(out, f"shot_{n}.exr"), png)
    save_jpg(load(png), os.path.join(rdir, f"df_{n}.jpg"))
    print("graded", n)
# before / after sheet: old session-2 renders on the left, the dark-fantasy pass on the right
rows = []
for n in ("overview", "town"):
    old = load(os.path.join(rdir, f"valley_{n}.jpg"))[::2, ::2]
    new = load(os.path.join(out, f"shot_{n}.png"))[::2, ::2]
    rows.append(np.concatenate([old, np.ones((old.shape[0], 8, 4), np.float32), new], 1))
gap = np.ones((8, rows[0].shape[1], 4), np.float32)
sheet = np.concatenate([rows[1], gap, rows[0]], 0)  # images are bottom-up
save_jpg(sheet, os.path.join(rdir, "df_before_after.jpg"))
print("sheet done")
