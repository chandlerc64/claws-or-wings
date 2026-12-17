"""fetch_scans.py - download the CC0 scanned surface textures (Poly Haven) the town materials are built from.
Only SURFACE textures (no models).  Raw downloads land in textures/src/ (git-ignored); make_textures.py turns
them into the game's own sets (per-stone atlases with moss rims, levelled tiling sets, AO multiplied in).
usage: python fetch_scans.py
"""
import os, json, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
SCANS = {
    "lichen_rock": "stone faces (fieldstone walls)",
    "rock_pitted_mossy": "stone faces, mossy variant",
    "mossy_rock": "mortar joints full of moss",
    "gray_rocks": "cobble faces",
    "medieval_wood": "structural timber (beams, posts)",
    "fine_grained_wood": "furniture wood",
    "dark_wooden_planks": "floor boards",
    "weathered_brown_planks": "doors, shutters",
    "clay_plaster": "timber-frame infill plaster",
    "clay_floor_001": "terracotta shingle faces",
    "slate_floor": "slate shingle faces",
    "rusty_metal_02": "iron straps, lanterns, chandeliers",
    "dirt_floor": "cobble bed / ground",
    # photoreal pass (2026-12-17): natural stone, mud-and-moss joints, weathered timber and plaster, ground
    "rock_face_03": "fieldstone faces, natural grey-brown",
    "brown_mud_leaves_01": "mortar joints: mud with moss",
    "old_planks_02": "weathered structural timber",
    "worn_mossy_plasterwall": "stained timber-frame plaster",
    "forest_ground_04": "street dirt / ground",
    "rock_face": "fungal skin base (mushroom cap)",
    "bark_brown_02": "logs in the hearth",
}
HDRIS = {"qwantani_night_puresky": "night sky with moon (graded violet in the renders)"}
MAPS = {"Diffuse": "col", "nor_gl": "nrm", "Rough": "rgh", "AO": "ao"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "town-kit-texture-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


if __name__ == "__main__":
    os.makedirs(SRC, exist_ok=True)
    credits = {}
    for sid, use in SCANS.items():
        files = json.loads(get(f"https://api.polyhaven.com/files/{sid}"))
        d = os.path.join(SRC, sid); os.makedirs(d, exist_ok=True)
        for key, short in MAPS.items():
            if key not in files:
                continue
            res = files[key].get("2k") or files[key].get("1k")
            fmt = "jpg" if "jpg" in res else "png"
            url = res[fmt]["url"]
            out = os.path.join(d, f"{short}.{fmt}")
            if not os.path.exists(out):
                open(out, "wb").write(get(url))
        credits[sid] = dict(use=use, source=f"https://polyhaven.com/a/{sid}", license="CC0")
        print("ok", sid)
    for hid, use in HDRIS.items():
        files = json.loads(get(f"https://api.polyhaven.com/files/{hid}"))
        out = os.path.join(SRC, f"{hid}.hdr")
        if not os.path.exists(out):
            open(out, "wb").write(get(files["hdri"]["2k"]["hdr"]["url"]))
        credits[hid] = dict(use=use, source=f"https://polyhaven.com/a/{hid}", license="CC0")
        print("ok", hid)
    json.dump(credits, open(os.path.join(HERE, "SCANS_CC0.json"), "w"), indent=1)
