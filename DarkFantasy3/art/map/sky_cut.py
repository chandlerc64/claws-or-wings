# sky_cut.py - cut the qwantani_night_puresky panorama into the six Roblox skybox faces, graded violet like the render.
#   blender -b --factory-startup --python-exit-code 1 -P sky_cut.py -- <panorama.jpg> <out_dir> [size]
# Face convention (realism.md, measured): seen from inside as (forward, image-right, image-up):
#   Ft (-Z,+X,+Y)  Bk (+Z,-X,+Y)  Lf (+X,+Z,+Y)  Rt (-X,-Z,+Y)  Up (+Y,-Z,+X)  Dn (-Y,+Z,+X)
import bpy, os, sys, math
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
PANO, OUT = argv[0], argv[1]
SIZE = int(argv[2]) if len(argv) > 2 else 1024
YAW = math.radians(float(os.environ.get("DF3_SKY_YAW", "200")))
os.makedirs(OUT, exist_ok=True)

im = bpy.data.images.load(PANO)
W, H = im.size
px = np.empty(W * H * 4, np.float32)
im.pixels.foreach_get(px)
pano = px.reshape(H, W, 4)[::-1, :, :3]  # Blender rows are bottom-up; flip so row 0 = top (zenith)

FACES = {
    "Ft": ((0, 0, -1), (1, 0, 0), (0, 1, 0)),
    "Bk": ((0, 0, 1), (-1, 0, 0), (0, 1, 0)),
    "Lf": ((1, 0, 0), (0, 0, 1), (0, 1, 0)),
    "Rt": ((-1, 0, 0), (0, 0, -1), (0, 1, 0)),
    "Up": ((0, 1, 0), (0, 0, -1), (1, 0, 0)),
    "Dn": ((0, -1, 0), (0, 0, 1), (1, 0, 0)),
}

t = (np.arange(SIZE) + 0.5) / SIZE * 2 - 1
gx, gy = np.meshgrid(t, -t)  # image-right, image-up
tint = np.array([0.62, 0.48, 1.0])


def to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


for name, (f, r, u) in FACES.items():
    f, r, u = np.array(f, float), np.array(r, float), np.array(u, float)
    d = f[None, None] + gx[..., None] * r[None, None] + gy[..., None] * u[None, None]
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    lon = np.arctan2(d[..., 0], -d[..., 2]) + YAW
    lat = np.arcsin(np.clip(d[..., 1], -1, 1))
    uu = (0.5 + lon / (2 * np.pi)) % 1.0
    vv = np.clip(0.5 - lat / np.pi, 0, 1)
    xi = np.clip((uu * W).astype(int), 0, W - 1)
    yi = np.clip((vv * H).astype(int), 0, H - 1)
    c = to_lin(pano[yi, xi])
    lum = c @ np.array([0.2126, 0.7152, 0.0722])
    c = lum[..., None] + (c - lum[..., None]) * 1.3  # saturation
    c = c * (1 - 0.7) + c * tint * 0.7  # violet multiply, like the render's world
    c = c * float(os.environ.get("DF3_SKY_GAIN", "0.75"))
    img = to_srgb(c)
    out = bpy.data.images.new("sky_" + name, SIZE, SIZE, alpha=False)
    rgba = np.dstack([img[::-1], np.ones((SIZE, SIZE))]).astype(np.float32)
    out.pixels.foreach_set(rgba.ravel())
    out.filepath_raw = os.path.join(OUT, f"sky_{name}.png")
    out.file_format = "PNG"
    out.save()
    print("[sky]", name)
