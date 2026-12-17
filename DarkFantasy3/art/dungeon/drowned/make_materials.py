"""make_materials.py - materials.json for fbx_to_glb: the drowned maps for the five kit-owned materials, every other
material borrowed from the town set (paths rewritten relative to this folder)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
TOWN = os.path.join(HERE, "..", "..", "town")
town = json.load(open(os.path.join(TOWN, "materials.json")))["materials"]
out = {}
for k, v in town.items():
    v = dict(v)
    for key in ("ColorMap", "NormalMap", "RoughnessMap", "MetalnessMap"):
        if v.get(key):
            p = os.path.normpath(os.path.join(TOWN, v[key]))
            if not os.path.exists(p):
                alt = os.path.normpath(os.path.join(TOWN, "..", "gothic", "textures", os.path.basename(v[key])))
                p = alt if os.path.exists(alt) else p
            v[key] = os.path.relpath(p, HERE).replace("\\", "/")
    out[k] = v
for k in ("Moss", "WaxOld"):                       # the gothic set's maps
    out[k] = {"kind": "tiling"}
    for key, suf in (("ColorMap", "Color"), ("NormalMap", "Normal"), ("RoughnessMap", "Roughness")):
        out[k][key] = f"../../gothic/textures/{k}_{suf}.png"
OWN = {"StoneAtlas": ("atlas", None), "Limestone": ("tiling", 4.0), "Mortar": ("tiling", 6.0), "Bone": ("tiling", 3.0),
       "Water": ("tiling", 12.0)}
for k, (kind, studs) in OWN.items():
    m = {"kind": kind}
    for key, suf in (("ColorMap", "Color"), ("NormalMap", "Normal"), ("RoughnessMap", "Roughness")):
        if os.path.exists(os.path.join(HERE, "textures", f"{k}_{suf}.png")):
            m[key] = f"textures/{k}_{suf}.png"
    if studs:
        m["studs_per_tile"] = studs
    out[k] = m
out["Water"]["roblox"] = "still black water: SurfaceAppearance as is (roughness 0.05-0.11), no Terrain water needed"
missing = [(k, key, v[key]) for k, v in out.items() for key in ("ColorMap", "NormalMap", "RoughnessMap", "MetalnessMap")
           if v.get(key) and not os.path.exists(os.path.join(HERE, v[key]))]
assert not missing, missing
json.dump({"_about": "Drowned Ossuary kit materials (paths relative to this file). Metal only on Iron (glb_zero_metal).",
           "materials": out}, open(os.path.join(HERE, "materials.json"), "w"), indent=1)
print("materials", len(out))
