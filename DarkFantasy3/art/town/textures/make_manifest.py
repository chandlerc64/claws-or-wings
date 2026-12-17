"""Write ../materials.json: for every material suffix used by the kit and tavern MeshParts,
the texture files (SurfaceAppearance) or the plain Roblox setup (Neon / Glass / Metal).
Run with normal Python (no Blender): python textures/make_manifest.py"""
import os, json, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "lib"))

# read STUDS / PLAIN / ATLAS from hm.py without importing bpy
src = open(os.path.join(ROOT, "lib", "hm.py"), encoding="utf-8").read()
ns = {}
for key in ("ATLAS", "STUDS", "PLAIN"):
    m = re.search(rf"^{key} = (\{{.*?\n?\}})\n", src, re.S | re.M)
    exec(f"{key} = {m.group(1)}", ns)

out = {"_about": "MeshPart names end in _<Material>[_<chunk>]. Give each MeshPart a SurfaceAppearance "
                  "with the files below (ColorMap/NormalMap/RoughnessMap/MetalnessMap), or the plain setup. "
                  "Tiling materials repeat every 'studs_per_tile' studs (UVs already scaled); atlas materials are "
                  "4x4 cells, one stone or shingle per cell.",
       "materials": {}}
for f in sorted(os.listdir(HERE)):
    m = re.match(r"(.+)_(Color|Normal|Roughness|Metalness)\.png$", f)
    if not m:
        continue
    e = out["materials"].setdefault(m.group(1), {"kind": "atlas" if m.group(1) in ns["ATLAS"] else "tiling"})
    e[m.group(2) + "Map"] = "textures/" + f
    if m.group(1) in ns["STUDS"]:
        e["studs_per_tile"] = ns["STUDS"][m.group(1)]
for name, (rgb, em, setup) in ns["PLAIN"].items():
    out["materials"][name] = {"kind": "plain", "roblox": setup, "rgb": rgb, "blender_emission": em}
json.dump(out, open(os.path.join(ROOT, "materials.json"), "w"), indent=1)
print(len(out["materials"]), "materials")
