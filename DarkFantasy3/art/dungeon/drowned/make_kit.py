"""make_kit.py - write kit.json (the generator contract, same shape of facts as ../crypt/kit.json) from the build
metadata (build/meta.json) and the GLB conversion reports (glb/source/*.json).  Run after package.sh."""
import json, glob, os
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
meta = json.load(open("build/meta.json"))
sample = json.load(open("sample.json"))

source_files = {}
for j in sorted(glob.glob("glb/source/*.json")):
    info = json.load(open(j))
    asset = os.path.basename(j)[:-5]
    source_files[asset] = [dict(file="glb/source/" + f["file"], tris=sum(t for n, t in info["meshes"] if n in f["meshes"]),
                                mb=f["mb"], min=[round(v, 3) for v in f["min"]], max=[round(v, 3) for v in f["max"]])
                           for f in info["files"]]
assert len(source_files) == len(sample["placements"]), (len(source_files), len(sample["placements"]))

kit = {
    "kit": "DrownedOssuary",
    "about": "The Drowned Ossuary: flooded bone vaults below the Sunken Crypt (Dark Fantasy 3, plan item 9). Same grid/port "
             "contract as ../crypt/kit.json: DungeonService only needs a second kit entry (see README, dungeon_config.luau).",
    "units": "1 Blender unit = 1 stud; Blender east +X, north +Y, up +Z; Roblox-local (x, y, z) = Blender (x, z, -y)",
    "cell": 16,
    "origin": "a cell runs (0,0)..(16,16) from its SW floor corner; part files keep that origin",
    "placement": "[x, y, z, q] = translate then q positive quarter turns about +Z; Roblox CFrame.new(x, z, -y) * "
                 "CFrame.Angles(0, q*math.pi/2, 0); children compose parent * child",
    "edges": {"S": [0, 0, 0, 0], "E": [16, 0, 0, 1], "N": [16, 16, 0, 2], "W": [0, 16, 0, 3],
              "note": "edge pieces are authored on the south edge, stone facing inward; corners in the SW corner"},
    "ports": {"Straight": "S N", "Moonwell": "S N", "Turn": "E N", "Tee": "S E W", "Cross": "S E N W", "Shrine": "S",
              "Tomb": "S", "Descent": "S high (Z 0), N low (Z -12)", "Sanctum": "S at X=24 (3x3 cells)",
              "Gate": "south boundary closure (Lancet + Doors)", "Portcullis": "south boundary closure (Lancet + Grille)"},
    "lane": meta["lane"],
    "heights": {"vault_springing": 11.0, "vault_crown": 19.3, "doorway_clear": "x 2..14, to Z 17.4 (lancet)",
                "sanctum_springing": 20.0, "sanctum_crown": 28.4},
    "parts": {n: dict(kind=p["kind"], triangles=p["triangles"], lights=p["lights"], colliders=p["colliders"],
                      file=f"parts/{n}.fbx") for n, p in meta["parts"].items()},
    "parts_note": "lights: [pos, cycles_watts, rgb, roblox_range, roblox_brightness, kind]; colliders: [centre, size, yaw_deg] "
                  "(Blender part frame). Part FBX are geometry only (mesh names <Part>_<Material>[_n]); maps: materials.json",
    "recipes": meta["recipes"],
    "variants": meta["variants"],
    "sample": sample["placements"],
    "closures": sample["closures"],
    "source": {
        "folder": "DrownedOssuary",
        "note": "glb/source holds the sample already placed (one model per placement, origin = the source origin, "
                "Roblox-local metres). Import them all at the source Origin: each mesh centre sits inside its own room's "
                "cells (layout.py checks it), so DungeonService's cell cut works as it does for SunkenCrypt.",
        "files": source_files,
        "colliders": "build_drowned.py writes them into build/meta.json source[*].colliders (Roblox-local pos/size/yaw_deg, "
                     "walk=true for floors/treads); dungeon_colliders.json is the same list for the import",
        "lights": "source[*].lights in dungeon_lights.json (Roblox-local pos, color 0-255, range, brightness, kind warm/cold)",
    },
    "materials": "materials.json (drowned StoneAtlas/Limestone/Mortar/Bone/Water + town/gothic sets); metal only on Iron",
}
json.dump(kit, open("kit.json", "w"), indent=1)
cols = [dict(c, asset=s["asset"], room=s["room"]) for s in meta["source"] for c in s["colliders"]]
lights = [dict(L, asset=s["asset"], room=s["room"]) for s in meta["source"] for L in s["lights"]]
json.dump({"frame": "Roblox-local to the source Origin", "colliders": cols}, open("dungeon_colliders.json", "w"), indent=0)
json.dump({"frame": "Roblox-local to the source Origin", "lights": lights}, open("dungeon_lights.json", "w"), indent=1)
print("kit.json:", len(kit["parts"]), "parts,", len(kit["recipes"]), "recipes,", len(source_files), "source models,",
      sum(len(v) for v in source_files.values()), "GLBs;", len(cols), "colliders,", len(lights), "lights")
