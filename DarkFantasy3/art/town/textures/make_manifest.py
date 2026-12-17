"""Write ../materials.json: for every material suffix used by the kit and tavern MeshParts, the texture files
(SurfaceAppearance) or the plain Roblox setup (Neon / Glass / Metal), plus emissive / alpha notes.
Run with normal Python (no Blender): python textures/make_manifest.py"""
import os, json, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# read the material tables from hm.py without importing bpy: exec the literal block between ATLAS and TRI_LIMIT
src = open(os.path.join(ROOT, "lib", "hm.py"), encoding="utf-8").read()
block = src[src.index("ATLAS = "):src.index("TRI_LIMIT = ")]
ns = {}
exec(block, ns)

files = {}
for f in sorted(os.listdir(HERE)):
    m = re.match(r"(.+)_(Color|Normal|Roughness|Metalness)\.png$", f)
    if m:
        files.setdefault(m.group(1), {})[m.group(2) + "Map"] = "textures/" + f
# gothic-set maps the village uses too (tiling Limestone for rock, carved relief and curved stone)
GOTHIC = os.path.join(ROOT, "..", "gothic", "textures")
for f in sorted(os.listdir(GOTHIC)):
    m = re.match(r"(Limestone)_(Color|Normal|Roughness)\.png$", f)
    if m:
        files.setdefault(m.group(1), {})[m.group(2) + "Map"] = "../gothic/textures/" + f

out = {"_about": "MeshPart names end in _<Material>[_<chunk>]. Give each MeshPart a SurfaceAppearance with the files "
                  "below (ColorMap/NormalMap/RoughnessMap/MetalnessMap), or the plain setup. Tiling materials repeat every "
                  "'studs_per_tile' studs (UVs already scaled); atlas materials are 4x4 cells, one stone or shingle per "
                  "cell (stone/cobble cells 12-15 = damp mossy base stones). 'emissive' = the colour map also glows "
                  "(Roblox: SurfaceAppearance emissive settings where available, else Neon + PointLight). 'alpha' = the "
                  "colour map carries alpha (SurfaceAppearance AlphaMode Transparency/Overlay, DoubleSided, CastShadow off).",
       "materials": {}}
names = set(files) | set(ns["TEX_ALIAS"])
for name in sorted(names):
    srcname = ns["TEX_ALIAS"].get(name, name)
    if srcname not in files:
        continue
    e = {"kind": "atlas" if name in ns["ATLAS"] else "tiling", **files[srcname]}
    if srcname != name:
        e["maps_from"] = srcname
    if name in ns["STUDS"]:
        e["studs_per_tile"] = ns["STUDS"][name]
    if name in ns["EMIT"]:
        e["emissive"] = True
    if name in ns["ALPHA_MATS"]:
        e["alpha"] = True
    if name in ns["ROBLOX_NOTE"]:
        e["roblox"] = ns["ROBLOX_NOTE"][name]
    out["materials"][name] = e
out["materials"].pop("AmberGlass", None)        # used through WindowGlow / LampGlass
for name, (rgb, em, setup) in ns["PLAIN"].items():
    out["materials"][name] = {"kind": "plain", "roblox": setup, "rgb": rgb, "blender_emission": em}
json.dump(out, open(os.path.join(ROOT, "materials.json"), "w"), indent=1)
print(len(out["materials"]), "materials")
