# glb_carve_tile.py - cut one valley heightmap tile out of a terrain GLB and sink the vertices inside a world XZ
# rectangle (a pit for a stairwell, cellar or tunnel that goes below the valley floor).
#
# Why: the DF3 valley floor is Blender heightmap MeshParts (Workspace.Map.Terrain.terrain_NN.TH_i_j, 41x41 verts,
# 4-stud grid, glTF coords == Roblox world), not voxel Terrain, so "fill with Air" can't carve it. Sinking the grid
# vertices inside the box (padded to the grid) opens the hole in both the visual mesh and its collision; the slope to
# the untouched ring lands one grid step outside the box, so keep the box under geometry that hides it (a mound).
#
#   python glb_carve_tile.py <terrain_NN.glb> <TH_i_j> <out.glb> <xmin> <xmax> <zmin> <zmax> <y>
# Prints the new bbox (min/max) for fit_glb. Output = one node, its mesh, material and textures only.
import json, struct, sys

src, node_name, dst = sys.argv[1:4]
xmin, xmax, zmin, zmax, ynew = map(float, sys.argv[4:9])

b = open(src, "rb").read()
off, js, binc = 12, None, b""
while off < len(b):
    ln, typ = struct.unpack_from("<II", b, off)
    data = b[off + 8: off + 8 + ln]
    if typ == 0x4E4F534A:
        js = json.loads(data)
    else:
        binc = data
    off += 8 + ln

node = next(n for n in js["nodes"] if n.get("name") == node_name)
assert not any(k in node for k in ("matrix", "rotation", "scale", "translation")), "node has a transform"
mesh = js["meshes"][node["mesh"]]
assert len(mesh["primitives"]) == 1
prim = mesh["primitives"][0]

out = {"asset": js["asset"], "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": node_name, "mesh": 0}],
       "meshes": [], "accessors": [], "bufferViews": [], "materials": [], "textures": [], "images": [],
       "buffers": [{"byteLength": 0}]}
if "samplers" in js:
    out["samplers"] = js["samplers"]
blob = bytearray()


def add_view(vi, patch=None):
    v = js["bufferViews"][vi]
    data = bytearray(binc[v.get("byteOffset", 0): v.get("byteOffset", 0) + v["byteLength"]])
    if patch:
        patch(data)
    while len(blob) % 4:
        blob.append(0)
    nv = {k: v[k] for k in v if k not in ("byteOffset", "buffer")}
    nv.update(buffer=0, byteOffset=len(blob))
    blob.extend(data)
    out["bufferViews"].append(nv)
    return len(out["bufferViews"]) - 1


moved = []


def carve(data, acc):
    stride = js["bufferViews"][acc["bufferView"]].get("byteStride", 12)
    base = acc.get("byteOffset", 0)
    lo, hi = [1e9] * 3, [-1e9] * 3
    for i in range(acc["count"]):
        o = base + i * stride
        x, y, z = struct.unpack_from("<fff", data, o)
        if xmin <= x <= xmax and zmin <= z <= zmax:
            moved.append((x, y, z))
            y = ynew
            struct.pack_into("<f", data, o + 4, y)
        for k, c in enumerate((x, y, z)):
            lo[k], hi[k] = min(lo[k], c), max(hi[k], c)
    acc["min"], acc["max"] = lo, hi


def add_acc(ai, is_pos=False):
    a = dict(js["accessors"][ai])
    vi = add_view(a["bufferView"], (lambda d: carve(d, a)) if is_pos else None)
    a["bufferView"] = vi
    out["accessors"].append(a)
    return len(out["accessors"]) - 1


np = {"attributes": {k: add_acc(i, k == "POSITION") for k, i in prim["attributes"].items()},
      "indices": add_acc(prim["indices"]), "material": 0}
out["meshes"].append({"name": mesh.get("name", node_name), "primitives": [np]})

tex_map = {}


def remap(t):
    if t["index"] not in tex_map:
        tx = dict(js["textures"][t["index"]])
        img = dict(js["images"][tx["source"]])
        img["bufferView"] = add_view(img["bufferView"])
        out["images"].append(img)
        tx["source"] = len(out["images"]) - 1
        out["textures"].append(tx)
        tex_map[t["index"]] = len(out["textures"]) - 1
    return dict(t, index=tex_map[t["index"]])


mat = json.loads(json.dumps(js["materials"][prim["material"]]))
for key in ("normalTexture", "occlusionTexture", "emissiveTexture"):
    if key in mat:
        mat[key] = remap(mat[key])
pbr = mat.get("pbrMetallicRoughness", {})
for key in ("baseColorTexture", "metallicRoughnessTexture"):
    if key in pbr:
        pbr[key] = remap(pbr[key])
out["materials"].append(mat)
for k in ("textures", "images"):
    if not out[k]:
        del out[k]

while len(blob) % 4:
    blob.append(0)
out["buffers"][0]["byteLength"] = len(blob)
jb = json.dumps(out, separators=(",", ":")).encode()
while len(jb) % 4:
    jb += b" "
glb = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(jb) + 8 + len(blob))
glb += struct.pack("<II", len(jb), 0x4E4F534A) + jb + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob)
open(dst, "wb").write(glb)
pos = out["accessors"][np["attributes"]["POSITION"]]
print(f"{dst}: {len(moved)} verts sunk to y {ynew} (were y {min(m[1] for m in moved):.2f}..{max(m[1] for m in moved):.2f})")
print(json.dumps({"min": [round(c, 4) for c in pos["min"]], "max": [round(c, 4) for c in pos["max"]]}))
