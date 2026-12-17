# village_data.py - turn Forge's building packages (<Name>_studio.json + GLBs) into one Luau data module for
# village_import.luau. Door GLB boxes come from the GLB itself (glTF coords == the building's Roblox-local frame).
#
#   python village_data.py <town_dir> <assets.json> <out.luau>
#   town_dir = a checkout of forge/town-photoreal art/town (has village/<Name>/studio and tavern/studio)
import json, struct, sys, os


def q2m(q):
    x, y, z, w = q
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def node_matrix(n):
    if "matrix" in n:
        m = n["matrix"]
        return [[m[j * 4 + i] for j in range(4)] for i in range(4)]
    r, s, t = q2m(n.get("rotation", [0, 0, 0, 1])), n.get("scale", [1, 1, 1]), n.get("translation", [0, 0, 0])
    return [[r[i][0] * s[0], r[i][1] * s[1], r[i][2] * s[2], t[i]] for i in range(3)] + [[0, 0, 0, 1]]


def glb_bbox(path):
    b = open(path, "rb").read()
    ln, = struct.unpack_from("<I", b, 12)
    js = json.loads(b[20:20 + ln])
    lo, hi = [1e9] * 3, [-1e9] * 3

    def walk(i, parent):
        n = js["nodes"][i]
        m = mul(parent, node_matrix(n))
        if "mesh" in n:
            for p in js["meshes"][n["mesh"]]["primitives"]:
                a = js["accessors"][p["attributes"]["POSITION"]]
                for c in range(8):
                    v = [a["max"][k] if c >> k & 1 else a["min"][k] for k in range(3)] + [1]
                    w = [sum(m[r][k] * v[k] for k in range(4)) for r in range(3)]
                    for r in range(3):
                        lo[r], hi[r] = min(lo[r], w[r]), max(hi[r], w[r])
        for ch in n.get("children", []):
            walk(ch, m)

    eye = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
    for r in js["scenes"][js.get("scene", 0)]["nodes"]:
        walk(r, eye)
    return [round(x, 4) for x in lo], [round(x, 4) for x in hi]


def lua(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(round(v, 4)) if isinstance(v, float) else str(v)
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, list):
        return "{" + ",".join(lua(x) for x in v) + "}"
    if isinstance(v, dict):
        return "{" + ",".join(f"{k}={lua(x)}" for k, x in v.items()) + "}"
    raise TypeError(v)


town, assets_path, out = sys.argv[1:4]
assets = json.load(open(assets_path))
buildings = []
for name, ids in assets["buildings"].items():
    folder = os.path.join(town, "tavern" if name == "GildedRaven" else os.path.join("village", name), "studio")
    j = json.load(open(os.path.join(folder, f"{name}_studio.json")))
    place = j.get("placement") or assets["placements"][name]
    glbs = []
    for g in j["glbs"]:
        if g["file"] in ids:
            glbs.append({"file": g["file"], "id": ids[g["file"]], "min": g["min"], "max": g["max"]})
    doors = []
    for d in j.get("doors", []):
        f = f"door_{d['name']}_00.glb"
        if f not in ids:
            continue
        lo, hi = glb_bbox(os.path.join(folder, f))
        planks = [m for m in d["meshes"] if m.endswith("_DoorPlanks")][0]
        doors.append({"name": d["name"], "id": ids[f], "min": lo, "max": hi, "hinge": d["hinge"],
                      "openYaw": d["open_yaw_deg"], "startOpen": d.get("start_open", False), "planks": planks})
    colliders = [{"p": list(c["pos"]), "s": c["size"], "y": c.get("yaw_deg", 0)} for c in j["colliders"]]
    for c, src in zip(colliders, j["colliders"]):  # named volumes (PortalTrigger, GateArrival): markers, not walls
        if src.get("name"):
            c["n"], c["cc"] = src["name"], src.get("can_collide", True)
    lights = [{"p": list(l["pos"]), "c": l["color"], "r": l["range"], "b": l["brightness"], "k": l["kind"]}
              for l in j["lights"]]
    # same move as glb_move_pieces.py applied to the GLBs (assets.json "fix"): colliders/lights inside the boxes
    fix = assets.get("fix", {}).get(name)
    if fix:
        def inbox(lo, hi, bx):
            return all(lo[k] >= bx[k] - 1e-3 and hi[k] <= bx[k + 3] + 1e-3 for k in range(3))

        def moves(lo, hi):
            if any(inbox(lo, hi, ex["box"]) for ex in fix.get("exclude", [])):
                return False
            return any(inbox(lo, hi, bx) for bx in fix["boxes"])

        n = 0
        for c in colliders:
            half = [s / 2 for s in c["s"]]  # yaw 0 for every collider this applies to
            lo = [c["p"][k] - half[k] for k in range(3)]
            hi = [c["p"][k] + half[k] for k in range(3)]
            if c["y"] == 0 and moves(lo, hi):
                c["p"] = [c["p"][k] + fix["offset"][k] for k in range(3)]
                n += 1
        for l in lights:
            if moves(l["p"], l["p"]):
                l["p"] = [l["p"][k] + fix["offset"][k] for k in range(3)]
                n += 1
        print(f"{name}: fix moved {n} colliders/lights")
    buildings.append({
        "name": name, "origin": place["origin"], "yaw": place["yaw_deg"], "glbs": glbs, "doors": doors,
        "colliders": colliders, "lights": lights,
    })
src = "-- generated by tools/studio_import/village_data.py - do not edit\nreturn " + lua(buildings) + "\n"
open(out, "w", encoding="utf8", newline="\n").write(src)
print(out, len(src), [(b["name"], len(b["glbs"]), len(b["doors"]), len(b["colliders"]), len(b["lights"])) for b in buildings])
