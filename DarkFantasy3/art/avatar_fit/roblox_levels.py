# roblox_levels.py - make a baked colour map read in Roblox the way the Blender render reads.
#
# Why the bakes looked black in game (Ironbound, Wizard, Rogue, 2026-12-16):
#   1. Metal texels were baked at ~0.26 sRGB albedo with metalness ~0.95. In Cycles that plate still reads as steel
#      because it mirrors a bright HDRI and lamps; Roblox metal shows almost no diffuse light and the DF3 night sky
#      gives it little to mirror, so it went black. Real worn iron/steel albedo (= F0) is ~0.5-0.6 sRGB.
#   2. AO was multiplied into the colour at 50% (Roblox has no AO slot) on top of Roblox's own shadowing.
#   3. Charcoal cloth sat at 0.08-0.13 sRGB (Wizard/Rogue), under the ~0.2 floor a dark fabric needs to show its
#      folds and normal map in a dark scene.
# Fix, applied once to every baked colour map (package.py bake() calls it; `py roblox_levels.py <dir>` re-levels
# maps that were already exported):
#   - AO folds in at AO_WEIGHT (25%) instead of 50%.
#   - metal texels (blended by the metalness map) are lifted into the steel F0 range, keeping their own variation.
#   - dielectric darks are lifted toward the 0.2 sRGB floor; anything already brighter than ~0.5 sRGB is untouched.
#   Hue is kept: every texel is scaled by new/old luminance.
import numpy as np

AO_WEIGHT = 0.25  # share of the baked AO multiplied into the colour
METAL_BASE = 0.12  # linear luminance a metal texel starts from (0.12 = sRGB 0.38)
METAL_GAIN = 0.8  # how much of the baked metal luminance is kept on top of the base
METAL_MAX = 0.45  # linear cap for metal (sRGB 0.70); 0.22/0.75 read cream-white under DF3 lamps
DARK_LIFT = 0.035  # linear lift added to a black dielectric texel (black -> sRGB 0.2)
DARK_END = 0.2  # linear luminance where the lift has faded to zero (sRGB 0.48)


def to_linear(s):
    return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)


def to_srgb(l):
    l = np.clip(l, 0, 1)
    return np.where(l <= 0.0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - 0.055)


def levels(bc_srgb, metal, ao=None):
    """bc_srgb: (N,3) sRGB 0-1, metal: (N,) 0-1, ao: (N,) 0-1 or None (already folded) -> (N,3) sRGB"""
    lin = to_linear(bc_srgb)
    if ao is not None:
        lin = lin * (1 - AO_WEIGHT + AO_WEIGHT * ao)[:, None]
    lum = np.maximum(lin @ np.array([0.2126, 0.7152, 0.0722]), 1e-5)
    lum_metal = np.minimum(METAL_BASE + METAL_GAIN * lum, METAL_MAX)
    lum_diel = lum + DARK_LIFT * np.clip(1 - lum / DARK_END, 0, 1)
    new = metal * lum_metal + (1 - metal) * lum_diel
    return to_srgb(lin * (new / lum)[:, None])


def relevel_dir(folder):
    """re-level every T_*_BC.png in an export folder in place (maps whose AO is already folded in)"""
    import glob, os
    from PIL import Image
    for path in sorted(glob.glob(os.path.join(folder, "T_*_BC.png"))):
        bc = np.asarray(Image.open(path).convert("RGB"), np.float64) / 255
        m = np.asarray(Image.open(path.replace("_BC.png", "_M.png")).convert("L"), np.float64) / 255
        h, w, _ = bc.shape
        out = levels(bc.reshape(-1, 3), m.reshape(-1))
        Image.fromarray((out.reshape(h, w, 3) * 255 + 0.5).astype(np.uint8)).save(path)
        print(os.path.basename(path), "mean sRGB", bc.reshape(-1, 3).mean(0).round(3), "->", out.mean(0).round(3))


if __name__ == "__main__":
    import sys
    for d in sys.argv[1:]:
        relevel_dir(d)
