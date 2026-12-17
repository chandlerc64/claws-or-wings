"""make_window_dark.py - WindowDark: the leaded glass of an unlit room at night (plain Python 3 + numpy + Pillow).
Derived from AmberGlass (run make_textures.py first): colour darkened to a smoky blue-black with a trace of the old
amber, roughness lowered (glossy old glass that catches the moon), the same normal map (the lead and the ripples)."""
import os
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
c = np.asarray(Image.open(os.path.join(HERE, "AmberGlass_Color.png")).convert("RGB")).astype(np.float32) / 255.0
lum = c.mean(-1, keepdims=True)
dark = lum * np.array([0.16, 0.17, 0.2]) + c * 0.05
Image.fromarray((np.clip(dark, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(HERE, "WindowDark_Color.png"))
Image.open(os.path.join(HERE, "AmberGlass_Normal.png")).save(os.path.join(HERE, "WindowDark_Normal.png"))
r = np.asarray(Image.open(os.path.join(HERE, "AmberGlass_Roughness.png")).convert("L")).astype(np.float32) / 255.0
r2 = 0.24 + (r - r.mean()) * 3.0 + 0.06 * np.sin(np.linspace(0, 40, r.shape[0]))[:, None] * np.sin(np.linspace(0, 23, r.shape[1]))[None, :]      # old glass: smeared, uneven
Image.fromarray((np.clip(r2, 0, 1) * 255).astype(np.uint8), "L").save(os.path.join(HERE, "WindowDark_Roughness.png"))
print("WindowDark lum", round(float(dark.mean()), 3), "rough", round(float(r2.mean()), 3), "sd", round(float(r2.std()), 3))
# WindowDarkMatte (dormers, polish round): the same dark leaded glass, but dusty and weathered - roughness ~0.65,
# so an unlit dormer high on the roof never throws a white moon highlight.
Image.fromarray((np.clip(dark, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(HERE, "WindowDarkMatte_Color.png"))
Image.open(os.path.join(HERE, "AmberGlass_Normal.png")).save(os.path.join(HERE, "WindowDarkMatte_Normal.png"))
r3 = 0.65 + (r - r.mean()) * 1.5
Image.fromarray((np.clip(r3, 0, 1) * 255).astype(np.uint8), "L").save(os.path.join(HERE, "WindowDarkMatte_Roughness.png"))
print("WindowDarkMatte rough", round(float(np.clip(r3, 0, 1).mean()), 3))
