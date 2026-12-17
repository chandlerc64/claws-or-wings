"""make_textures.py - texture sets for the Drowned Ossuary kit (system Python 3 + numpy + Pillow).

  py make_textures.py

Writes textures/<Mat>_{Color,Normal,Roughness}.png (1024):
  StoneAtlas, Limestone, Mortar  the town's CC0-scan sets (art/town/textures, art/gothic/textures) graded for a
                                 drowned vault: colder, darker, and wet (roughness pulled down, a darker tide band is
                                 painted by geometry decals, not here).  Same names as the town sets, so every kit
                                 builder (kit.stone_wall, gothic.worn_block ...) picks them up unchanged.
  Bone                           procedural: packed long-bone / skull ivory, grey-ochre, never white; pitted, stained.
  Water                          procedural: near-black teal-violet still water, mirror-smooth with a faint ripple.
All tileable (periodic FFT noise).  The maps feed Blender (hm.TEX_DIRS) and the GLBs (materials.json).
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(os.path.dirname(HERE))
TOWN = os.path.join(ART, "town", "textures")
GOTH = os.path.join(ART, "gothic", "textures")
OUT = os.path.join(HERE, "textures")
N = 1024
rng = np.random.default_rng(1207)


def load(path, mode="RGB"):
    return np.asarray(Image.open(path).convert(mode), dtype=np.float32) / 255.0


def save(a, name, mode="RGB"):
    a = np.clip(a, 0.0, 1.0)
    im = Image.fromarray((a * 255.0 + 0.5).astype(np.uint8), mode if a.ndim == 3 else "L")
    if im.size != (N, N):
        im = im.resize((N, N), Image.LANCZOS)
    im.save(os.path.join(OUT, name), optimize=True)


def srgb_to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def grade(src_dir, name, tint, dark, desat, rough_k, rough_floor):
    """cold wet grade of a scan set: tint/darken in linear light, pull saturation, wet roughness."""
    c = srgb_to_lin(load(os.path.join(src_dir, f"{name}_Color.png")))
    lum = (c * np.array([0.2126, 0.7152, 0.0722])).sum(-1, keepdims=True)
    c = lum + (c - lum) * (1.0 - desat)
    c = c * np.array(tint) * dark
    save(lin_to_srgb(c), f"{name}_Color.png")
    r = load(os.path.join(src_dir, f"{name}_Roughness.png"), "L")
    save(np.maximum(r * rough_k, rough_floor), f"{name}_Roughness.png")
    Image.open(os.path.join(src_dir, f"{name}_Normal.png")).convert("RGB").save(os.path.join(OUT, f"{name}_Normal.png"), optimize=True)


def fbm(beta, seed, size=N):
    """periodic 1/f^beta noise in 0..1 (tiles seamlessly)."""
    r = np.random.default_rng(seed)
    f = np.fft.fftfreq(size)
    k = np.sqrt(f[None, :] ** 2 + f[:, None] ** 2)
    k[0, 0] = 1.0
    spec = (r.normal(size=(size, size)) + 1j * r.normal(size=(size, size))) / k ** beta
    spec[0, 0] = 0
    a = np.real(np.fft.ifft2(spec))
    a -= a.min(); a /= a.max()
    return a.astype(np.float32)


def normal_from(h, strength):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength
    n = np.stack([-gx, gy, np.ones_like(h)], -1)          # OpenGL (+Y up) tangent space
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def bone():
    """packed bone: long rounded shafts and knuckled ends read from the geometry; the map adds the surface:
    grey-ochre ivory, darker in the pores and stains, waxy-matt, with fine cracks."""
    big = fbm(1.6, 11); mid = fbm(1.15, 12); fine = fbm(0.15, 13)
    stain = np.clip((fbm(1.9, 14) - 0.55) * 3.0, 0, 1)             # tea-brown tide stains
    pits = np.clip((fine - 0.66) * 7.0, 0, 1)                       # pores (white-ish noise: small, scattered)
    crack = np.clip(1.0 - np.abs(fbm(1.3, 15) - 0.5) * 120.0, 0, 1)  # thin ridged cracks
    base = np.array([0.37, 0.34, 0.28])                             # sRGB-ish ivory, well darkened (lit by torches only)
    col = base[None, None, :] * (0.72 + 0.38 * big[..., None] + 0.12 * (mid[..., None] - 0.5))
    col = col * (1 - 0.45 * stain[..., None]) + np.array([0.20, 0.15, 0.10]) * 0.45 * stain[..., None]
    col *= (1 - 0.4 * pits[..., None]) * (1 - 0.3 * crack[..., None])
    save(col, "Bone_Color.png")
    save(0.62 + 0.22 * mid - 0.25 * stain * 0.0 + 0.12 * pits, "Bone_Roughness.png", "L")
    h = 0.6 * big + 0.3 * mid - 0.5 * pits - 0.35 * crack
    save(normal_from(h, 6.0), "Bone_Normal.png")


def water():
    """still black water: almost no albedo (the look comes from reflections), very smooth, faint slow ripples."""
    rip = fbm(2.2, 21); fil = fbm(1.0, 22)
    col = np.array([0.018, 0.026, 0.034])[None, None, :] * (0.85 + 0.3 * fil[..., None])
    scum = np.clip((fbm(1.7, 23) - 0.8) * 1.5, 0, 1)                 # a little dust / scum drifting on it
    col = col * (1 - scum[..., None]) + np.array([0.06, 0.065, 0.06]) * scum[..., None]
    save(col * 4.2, "Water_Color.png")                               # sRGB ~ (20, 28, 37): black water, not crushed
    save(0.05 + 0.06 * fil + 0.35 * scum, "Water_Roughness.png", "L")
    save(normal_from(rip, 9.0), "Water_Normal.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    # drowned grade: blue-violet cold, ~10 % darker, half the saturation of the town scans, wet (glossy) stone
    # (a first pass at 25-35 % darker crushed the joints and water to pure black under the violet target light)
    grade(TOWN, "StoneAtlas", (0.86, 0.9, 1.06), 0.92, 0.45, 0.6, 0.16)
    grade(GOTH, "Limestone", (0.86, 0.9, 1.05), 0.92, 0.45, 0.65, 0.18)
    grade(TOWN, "Mortar", (0.85, 0.9, 1.0), 1.15, 0.5, 0.7, 0.25)
    bone()
    water()
    print("TEXTURES", sorted(os.listdir(OUT)))
