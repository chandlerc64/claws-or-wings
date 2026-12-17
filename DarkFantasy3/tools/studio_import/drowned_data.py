# Drowned Ossuary package (forge art/dungeon/drowned) -> Luau data module for drowned_import.luau.
#   python drowned_data.py <glb/source dir> <dungeon_colliders.json> <dungeon_lights.json> drowned_assets.json out.luau
import json, sys, os
src, colf, litf, idsf, out = sys.argv[1:6]
ids = json.load(open(idsf))["models"]
v = lambda a: "{%s}" % ",".join(repr(round(float(x), 4)) for x in a)
L = ["return {", "GLBS = {"]
for f in sorted(os.listdir(src)):
    if not f.endswith(".json"):
        continue
    m = json.load(open(os.path.join(src, f)))
    for g in m["files"]:
        name = g["file"][:-4]
        L.append("{name=%r,id=%d,mn=%s,mx=%s}," % (name, ids[name], v(g["min"]), v(g["max"])))
L.append("},")
L.append("COLS = {")
for c in json.load(open(colf))["colliders"]:
    L.append("{p=%s,s=%s,y=%r,k=%r,w=%s,r=%r}," % (v(c["pos"]), v(c["size"]), float(c.get("yaw_deg", 0)), c["part"], "true" if c.get("walk") else "false", c["room"]))
L.append("},")
L.append("LIGHTS = {")
for l in json.load(open(litf))["lights"]:
    L.append("{p=%s,c=%s,r=%r,b=%r,k=%r,room=%r}," % (v(l["pos"]), v(l["color"]), float(l["range"]), float(l["brightness"]), l["kind"], l["room"]))
L.append("},")
L.append("}")
open(out, "w", encoding="utf8").write("\n".join(L))
print(out, len(L))
