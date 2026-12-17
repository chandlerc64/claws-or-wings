# sky_blood.py - the blood-moon night skybox for the Studio place (Chandler 2026-12-17, refs in
# docs/ART_DIRECTION.md "Lighting target"): saturated crimson sky over a violet horizon, dark torn cloud banks with
# crimson-lit edges near the moon, sparse stars up high, and a big red moon (NASA LRO map) baked into the faces.
# Pure numpy (Blender's python only for numpy + PNG IO), no scene needed:
#   blender -b --factory-startup --python-exit-code 1 -P sky_blood.py -- <out_dir> [size] [preview]
# The moon sits on the key light: MOON_DIR must equal Lighting:GetSunDirection() for LightingConfig's ClockTime +
# GeographicLatitude (10.0 / -24 -> above-left of Ravencrest seen from the village), so the light comes from it.
# Face convention (realism.md, measured): seen from inside as (forward, image-right, image-up).
import bpy, os, sys, math
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(__file__), "out", "sky_blood")
SIZE = int(argv[1]) if len(argv) > 1 else 1024
PREVIEW = len(argv) > 2 and argv[2] == "preview"
MOON_TEX = os.environ.get("DF3_MOONTEX", "C:/Users/Chandler/df3_dl/moon/moon_color.jpg")
MOON_DIR = np.array([0.3378, 0.5851, -0.7373])
MOON_DIR /= np.linalg.norm(MOON_DIR)
MOON_DEG = float(os.environ.get("DF3_MOON_DEG", "7.0"))  # angular diameter
os.makedirs(OUT, exist_ok=True)

FACES = {
    "Ft": ((0, 0, -1), (1, 0, 0), (0, 1, 0)),
    "Bk": ((0, 0, 1), (-1, 0, 0), (0, 1, 0)),
    "Lf": ((1, 0, 0), (0, 0, 1), (0, 1, 0)),
    "Rt": ((-1, 0, 0), (0, 0, -1), (0, 1, 0)),
    "Up": ((0, 1, 0), (0, 0, -1), (1, 0, 0)),
    "Dn": ((0, -1, 0), (0, 0, 1), (1, 0, 0)),
}


# ------------------------------------------------------------------ noise (3D value noise on the direction)
def _hash(ix, iy, iz, seed):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float32) / float(0xFFFFFF)


def vnoise(p, seed):
    f = np.floor(p)
    t = p - f
    t = t * t * (3 - 2 * t)
    i = f.astype(np.int64)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[..., 0] if dx else 1 - t[..., 0]) * (t[..., 1] if dy else 1 - t[..., 1]) * \
                    (t[..., 2] if dz else 1 - t[..., 2])
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


def fbm(p, octaves, seed, gain=0.55):
    s, a, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        s = s + a * vnoise(p * (2.03 ** o), seed + o * 17)
        tot += a
        a *= gain
    return s / tot


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(x, stops):
    xs = np.array([s[0] for s in stops])
    out = np.empty(x.shape + (3,), np.float32)
    for k in range(3):
        out[..., k] = np.interp(x, xs, [s[1][k] / 255.0 for s in stops])
    return out


def to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


# ------------------------------------------------------------------ moon texture
_im = bpy.data.images.load(MOON_TEX)
_W, _H = _im.size
_px = np.empty(_W * _H * 4, np.float32)
_im.pixels.foreach_get(_px)
MOON = _px.reshape(_H, _W, 4)[::-1, :, :3]  # row 0 = north
MR = np.cross(MOON_DIR, [0, 1, 0]); MR /= np.linalg.norm(MR)  # disc right
MU = np.cross(MR, MOON_DIR)  # disc up


# ------------------------------------------------------------------ the sky for any set of directions
def sky(d):
    e = d[..., 1]
    c = np.clip(d @ MOON_DIR, -1, 1)
    # base gradient, display sRGB: violet horizon -> crimson band -> dark plum zenith (ref 2)
    col = ramp(e, [(-1.0, (14, 6, 24)), (-0.08, (26, 10, 44)), (0.0, (84, 36, 118)), (0.06, (104, 30, 78)),
                   (0.18, (102, 18, 40)), (0.36, (74, 12, 30)), (0.6, (38, 8, 24)), (0.85, (18, 5, 17)),
                   (1.0, (11, 4, 12))])
    col = to_lin(col)
    # the moon's own crimson bloom in the air around it
    glow = np.clip(c, 0, 1)
    col = col + np.array([0.42, 0.05, 0.035]) * (glow ** 10 * 0.35 + glow ** 90 * 0.55)[..., None]

    # stars: sparse, high and away from the moon; hidden under cloud
    dirs_q = np.floor((d + 1.0) * 900).astype(np.int64)
    r1 = _hash(dirs_q[..., 0], dirs_q[..., 1], dirs_q[..., 2], 91)
    r2 = _hash(dirs_q[..., 0], dirs_q[..., 1], dirs_q[..., 2], 37)
    starmask = (r1 > 0.9965) * smooth(0.12, 0.45, e) * (1 - smooth(0.80, 0.95, c))
    star = starmask * (0.25 + 0.9 * r2 ** 3)
    col = col + (star[..., None] * np.array([1.0, 0.86, 0.92]))

    # torn cloud banks: flattened fbm, a dark mass whose thin edges catch the moon in crimson
    p = d * np.array([2.4, 7.5, 2.4]) + np.array([3.1, 0.0, -1.7])
    warp = fbm(d * 3.0 + 11.0, 3, 5)
    f = fbm(p + warp[..., None] * 0.9, 6, 2)
    band = smooth(-0.01, 0.07, e) * (1 - smooth(0.45, 0.75, e))
    dens = smooth(0.50, 0.66, f) * band
    thin = 1 - smooth(0.55, 0.74, f)  # thin edges glow, thick cores stay dark
    lit = np.clip(0.10 + 1.5 * glow ** 6 + 0.35 * glow ** 1.5, 0, 2) * (0.35 + 0.9 * thin)
    dark = to_lin(np.array([34, 7, 18]) / 255.0)
    litc = to_lin(np.array([205, 52, 44]) / 255.0)
    cloud = dark + (litc - dark) * np.clip(lit * 0.75, 0, 1.2)[..., None]
    col = col * (1 - dens[..., None] * 0.92) + cloud * (dens[..., None] * 0.92)

    # the moon: LRO albedo on a sphere seen face-on, blood red, limb-darkened, anti-aliased edge
    rad = math.radians(MOON_DEG / 2)
    ang = np.arccos(c)
    on = ang < rad * 1.02
    if on.any():
        dd = d[on]
        x = (dd @ MR) / math.sin(rad)
        y = (dd @ MU) / math.sin(rad)
        rr = np.clip(x * x + y * y, 0, 1)
        z = np.sqrt(1 - rr)
        u = (0.5 + np.arctan2(x, z) / (2 * math.pi)) % 1.0
        v = np.clip(0.5 - np.arcsin(np.clip(y, -1, 1)) / math.pi, 0, 1)
        tex = MOON[np.clip((v * _H).astype(int), 0, _H - 1), np.clip((u * _W).astype(int), 0, _W - 1)]
        tex = tex ** 1.35
        limb = 0.55 + 0.45 * z ** 0.6
        mc = tex * np.array([1.0, 0.30, 0.20]) * 1.25 * limb[..., None]
        edge = np.clip((rad - ang[on]) / (rad * 0.02), 0, 1)[..., None]
        col[on] = col[on] * (1 - edge) + mc * edge
    return col


def face_dirs(f, r, u, n):
    t = (np.arange(n) + 0.5) / n * 2 - 1
    gx, gy = np.meshgrid(t, -t)
    f, r, u = (np.array(v, float) for v in (f, r, u))
    d = f + gx[..., None] * r + gy[..., None] * u
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def save(img_lin, path):
    h, w = img_lin.shape[:2]
    img = to_srgb(img_lin)
    out = bpy.data.images.new(os.path.basename(path), w, h, alpha=False)
    out.pixels.foreach_set(np.dstack([img[::-1], np.ones((h, w))]).astype(np.float32).ravel())
    out.filepath_raw = path
    out.file_format = "PNG"
    out.save()


for name, (f, r, u) in FACES.items():
    save(sky(face_dirs(f, r, u, SIZE)), os.path.join(OUT, f"sky_{name}.png"))
    print("[sky_blood]", name)

if PREVIEW:  # a 70-degree view from the village toward the moon / Ravencrest, to judge before uploading
    W, H = 1280, 720
    fwd = np.array([0.42, 0.18, -0.91]); fwd /= np.linalg.norm(fwd)
    rgt = np.cross(fwd, [0, 1, 0]); rgt /= np.linalg.norm(rgt)
    up = np.cross(rgt, fwd)
    th = math.tan(math.radians(35))
    xs = (np.arange(W) + 0.5) / W * 2 - 1
    ys = -((np.arange(H) + 0.5) / H * 2 - 1) * H / W
    gx, gy = np.meshgrid(xs * th, ys * th)
    d = fwd + gx[..., None] * rgt + gy[..., None] * up
    save(sky(d / np.linalg.norm(d, axis=-1, keepdims=True)), os.path.join(OUT, "preview.png"))
    print("[sky_blood] preview")
