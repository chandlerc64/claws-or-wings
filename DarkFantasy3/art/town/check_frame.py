"""check_frame.py - measures a render against the numeric parts of ART_DIRECTION v2 section 8 (system Python + PIL).
usage: python check_frame.py [--legacy] <png> [<png> ...]
DEFAULT = the DF3 lighting target (Chandler 2026-12-16/17: saturated violet night, violet shadows never black, blood-red
moon, a few warm practicals).  Violet must now be PRESENT; the old cold-blue rules (violet < 5 %, moss 0.5-2 %,
B > R shadows) only apply with --legacy (the pre-target tavern street shots).
  violet target: violet >= 8 % of the frame, shadows tinted violet (mean R and B both above G in the shadows),
                 warm practicals present, shadow >= 55 %, black < 1 %.  red_moon (hue <= 12 or >= 345, s > 0.5,
                 v > 0.45) is reported; exterior shots with the moon in view should show > 0.02 %.
  shadow   share of pixels with luminance < 0.25 (sRGB 0..1)          target >= 60 %
  black    share of pixels with luminance < 0.01 (crushed)              target ~0 %  ("never pure black")
  violet   share of saturated pixels (s > 0.25, v > 0.08) with hue 255-330 deg (violet / magenta)   target < 5 %
  teal     share of pixels with hue 150-200 deg, s > 0.12 (moss / cool fill)     reported
  moss     share of moss-green pixels: hue 85-175 deg, s > 0.2, v > 0.05       target 0.5-2 % (Atlas, fix round)
  warm     share of bright warm pixels (hue 15-50, s > 0.45, v > 0.45): the practicals to walk toward   reported
  cool     mean B - mean R over the shadowed pixels (moonlight must read cool: > 0)
"""
import sys, colorsys
from PIL import Image


def measure(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((640, 640))
    px = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
    n = len(px)
    shadow = black = violet = teal = warm = moss = red = 0
    sr = sb = sg = 0.0
    for r, g, b in px:
        r, g, b = r / 255.0, g / 255.0, b / 255.0
        lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        hd = h * 360.0
        if lum < 0.25:
            shadow += 1; sr += r; sb += b; sg += g
        if lum < 0.01:
            black += 1
        if s > 0.25 and v > 0.08 and 255.0 <= hd <= 330.0:
            violet += 1
        if s > 0.12 and 150.0 <= hd <= 200.0:
            teal += 1
        if s > 0.2 and v > 0.05 and 85.0 <= hd <= 175.0:
            moss += 1
        if s > 0.45 and v > 0.45 and 15.0 <= hd <= 50.0:
            warm += 1
        if s > 0.5 and v > 0.45 and (hd <= 12.0 or hd >= 345.0):
            red += 1
    pct = lambda k: round(100.0 * k / n, 2)
    res = dict(shadow=pct(shadow), black=pct(black), violet=pct(violet), teal=pct(teal), moss=pct(moss), warm=pct(warm),
               cool=round((sb - sr) / max(shadow, 1), 4), red_moon=round(100.0 * red / n, 3),
               shadow_violet=round(min(sr, sb) / max(sg, 1e-6), 3))
    if not LEGACY:
        res["pass"] = dict(shadow_55=res["shadow"] >= 55.0, not_black=res["black"] < 1.0, violet_ge8=res["violet"] >= 8.0,
                           shadows_violet=res["shadow_violet"] > 1.0, warm_present=res["warm"] > 0.3)
        return res
    res["pass"] = dict(shadow_60=res["shadow"] >= 60.0, not_black=res["black"] < 1.0, violet_lt5=res["violet"] < 5.0,
                       warm_present=res["warm"] > 0.3, moss_05_2=0.5 <= res["moss"] <= 2.0, moon_cool=res["cool"] > 0.0)
    return res


LEGACY = "--legacy" in sys.argv

if __name__ == "__main__":
    ok = True
    for p in [a for a in sys.argv[1:] if not a.startswith("--")]:
        r = measure(p)
        ok = ok and all(r["pass"].values())
        print(p, r, "PASS" if all(r["pass"].values()) else "FAIL")
    sys.exit(0 if ok else 1)
