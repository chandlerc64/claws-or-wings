"""glb_bbox.py - true bbox (centre, size) of every GLB in a folder, in the file's own axes (glTF Y-up = Roblox axes
for the blocky armour export). Used to check what the Roblox mesh importer did to a piece (offset, yaw flip).
  python glb_bbox.py <folder> [<folder> ...]   -> prints JSON {name: {"c": [x,y,z], "s": [x,y,z]}}
"""
import json, os, struct, sys

def bbox(path):
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:20 + n])
    lo = [1e9] * 3; hi = [-1e9] * 3
    nodes = gltf.get("nodes", [])
    # assume node transforms are identity/translation-only (export_apply=True); apply translation if present
    for node in nodes:
        if "mesh" not in node:
            continue
        t = node.get("translation", [0, 0, 0])
        if "rotation" in node and node["rotation"] != [0, 0, 0, 1]:
            raise SystemExit(f"{path}: node has rotation {node['rotation']}")
        for prim in gltf["meshes"][node["mesh"]]["primitives"]:
            acc = gltf["accessors"][prim["attributes"]["POSITION"]]
            s = node.get("scale", [1, 1, 1])
            for i in range(3):
                lo[i] = min(lo[i], acc["min"][i] * s[i] + t[i]); hi[i] = max(hi[i], acc["max"][i] * s[i] + t[i])
    return {"c": [round((a + b) / 2, 4) for a, b in zip(lo, hi)], "s": [round(b - a, 4) for a, b in zip(lo, hi)]}

out = {}
for d in sys.argv[1:]:
    for name in sorted(os.listdir(d)):
        if name.endswith(".glb"):
            out[name[:-4]] = bbox(os.path.join(d, name))
print(json.dumps(out, indent=1))
