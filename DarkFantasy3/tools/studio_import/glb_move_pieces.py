# glb_move_pieces.py - move whole loose pieces (connected triangle islands) of a GLB that sit inside given boxes.
# For fixing a prop placement in a merged-by-material export without Blender (e.g. the Gilded Raven card table
# that the stage move should have carried to mid-hall). Boxes and offset are in the GLB's world frame
# (glTF coords == the building's Roblox-local frame for Forge's town packages).
#
#   python glb_move_pieces.py in.glb out.glb '<json: {"boxes": [[minx,miny,minz,maxx,maxy,maxz], ...], "offset": [dx,dy,dz]}>' [--dry]
import json, struct, sys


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


def apply(m, v):
    return [sum(m[r][k] * v[k] for k in range(3)) + m[r][3] for r in range(3)]


def inv3(m):  # inverse of the 3x3 linear part
    a = [row[:3] for row in m[:3]]
    det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
           + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    c = [[(a[(j + 1) % 3][(i + 1) % 3] * a[(j + 2) % 3][(i + 2) % 3] - a[(j + 1) % 3][(i + 2) % 3] * a[(j + 2) % 3][(i + 1) % 3]) / det
          for j in range(3)] for i in range(3)]
    return c


src, dst, spec = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
dry = "--dry" in sys.argv
boxes, off = spec["boxes"], spec["offset"]

b = bytearray(open(src, "rb").read())
jl, = struct.unpack_from("<I", b, 12)
js = json.loads(b[20:20 + jl])
bin_off = 20 + jl + 8  # BIN chunk data start
views, accs = js["bufferViews"], js["accessors"]
CT = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4)}

# world matrix per mesh index
mesh_mats = {}


def walk(i, parent):
    n = js["nodes"][i]
    m = mul(parent, node_matrix(n))
    if "mesh" in n:
        mesh_mats.setdefault(n["mesh"], []).append(m)
    for ch in n.get("children", []):
        walk(ch, m)


eye = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
for r in js["scenes"][js.get("scene", 0)]["nodes"]:
    walk(r, eye)


excludes = spec.get("exclude", [])  # [{"box": [...6], "names": ["Wood", ...]}]: pieces of those meshes to keep


def within(lo, hi, bx):
    return all(lo[k] >= bx[k] - 1e-3 and hi[k] <= bx[k + 3] + 1e-3 for k in range(3))


def inside(lo, hi, mesh_name=""):
    for ex in excludes:
        if within(lo, hi, ex["box"]) and any(nm in mesh_name for nm in ex.get("names", [""])):
            return False
    return any(within(lo, hi, bx) for bx in boxes)


moved_total = 0
for mi, mesh in enumerate(js["meshes"]):
    mats = mesh_mats.get(mi, [])
    if len(mats) != 1:
        continue
    M = mats[0]
    Linv = inv3(M)
    local_off = [sum(Linv[r][k] * off[k] for k in range(3)) for r in range(3)]
    for prim in mesh["primitives"]:
        pa = accs[prim["attributes"]["POSITION"]]
        pv = views[pa["bufferView"]]
        pbase = bin_off + pv.get("byteOffset", 0) + pa.get("byteOffset", 0)
        stride = pv.get("byteStride", 12)
        n = pa["count"]
        pos = [list(struct.unpack_from("<3f", b, pbase + i * stride)) for i in range(n)]
        ia = accs[prim["indices"]]
        iv = views[ia["bufferView"]]
        fmt, sz = CT[ia["componentType"]]
        ibase = bin_off + iv.get("byteOffset", 0) + ia.get("byteOffset", 0)
        idx = struct.unpack_from("<%d%s" % (ia["count"], fmt), b, ibase)
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for t in range(0, len(idx), 3):
            a_, b_, c_ = find(idx[t]), find(idx[t + 1]), find(idx[t + 2])
            parent[b_] = a_
            parent[find(c_)] = a_
        # also merge vertices at the same position (UV seams split islands)
        key = {}
        for i, p in enumerate(pos):
            k = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
            if k in key:
                ra, rb = find(key[k]), find(i)
                parent[rb] = ra
            else:
                key[k] = i
        comps = {}
        for i in range(n):
            comps.setdefault(find(i), []).append(i)
        for root, verts in comps.items():
            w = [apply(M, pos[i]) for i in verts]
            lo = [min(v[k] for v in w) for k in range(3)]
            hi = [max(v[k] for v in w) for k in range(3)]
            if inside(lo, hi, mesh.get("name", "")):
                moved_total += len(verts)
                print(f"  {mesh.get('name')} piece {len(verts)} verts box {[round(x, 2) for x in lo]}..{[round(x, 2) for x in hi]}")
                if not dry:
                    for i in verts:
                        p = pos[i]
                        p2 = [p[k] + local_off[k] for k in range(3)]
                        struct.pack_into("<3f", b, pbase + i * stride, *p2)
                        pos[i] = p2
        if not dry:
            pa["min"] = [min(p[k] for p in pos) for k in range(3)]
            pa["max"] = [max(p[k] for p in pos) for k in range(3)]

if not dry:
    nj = json.dumps(js, separators=(",", ":")).encode()
    nj += b" " * ((4 - len(nj) % 4) % 4)
    rest = bytes(b[20 + jl:])
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(nj) + len(rest)) + struct.pack("<II", len(nj), 0x4E4F534A) + nj + rest
    open(dst, "wb").write(out)
print(f"moved {moved_total} verts{' (dry run)' if dry else ''}")
