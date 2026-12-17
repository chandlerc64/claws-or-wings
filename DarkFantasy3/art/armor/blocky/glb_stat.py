# glb_stat.py - measure the baked base colour of game GLBs the way ARMOR_CRITIQUE.md does: over the texels the mesh's
# UVs actually cover (bake margins excluded), report BC mean rgb, luminance p50 -> p90, roughness and metal means.
#   py glb_stat.py <export_dir/Set> [...]  ->  one line per GLB, plus --json <out.json>
# Plain python: numpy + PIL, no Blender.
import io, json, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw


def read_glb(path):
    b = open(path, "rb").read()
    assert b[:4] == b"glTF"
    off, js, binc = 12, None, None
    while off < len(b):
        ln, typ = struct.unpack_from("<II", b, off)
        chunk = b[off + 8: off + 8 + ln]
        if typ == 0x4E4F534A:
            js = json.loads(chunk)
        elif typ == 0x004E4942:
            binc = chunk
        off += 8 + ln
    return js, binc


def accessor(js, binc, i):
    a = js["accessors"][i]
    bv = js["bufferViews"][a["bufferView"]]
    comp = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a["componentType"]]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    arr = np.frombuffer(binc, comp, a["count"] * n, start)
    return arr.reshape(a["count"], n) if n > 1 else arr


def image(js, binc, tex_index):
    src = js["textures"][tex_index]["source"]
    bv = js["bufferViews"][js["images"][src]["bufferView"]]
    data = binc[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
    return Image.open(io.BytesIO(data))


def stat(path):
    js, binc = read_glb(path)
    mat = js["materials"][0]["pbrMetallicRoughness"]
    bc = np.asarray(image(js, binc, mat["baseColorTexture"]["index"]).convert("RGB"), np.float32)
    mr = np.asarray(image(js, binc, mat["metallicRoughnessTexture"]["index"]).convert("RGB"), np.float32)
    h, w = bc.shape[:2]
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    for prim in (p for m in js["meshes"] for p in m["primitives"]):
        uv = accessor(js, binc, prim["attributes"]["TEXCOORD_0"])
        idx = accessor(js, binc, prim["indices"]).reshape(-1, 3)
        px = np.stack([uv[:, 0] * w, uv[:, 1] * h], 1)  # glTF UV origin is top-left, like PIL
        for t in idx:
            d.polygon([tuple(px[k]) for k in t], fill=255)
    m = np.asarray(mask) > 0
    rgb = bc[m]
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    return {"bc_mean": [round(float(x)) for x in rgb.mean(0)], "lum_p50": round(float(np.percentile(lum, 50))),
            "lum_p90": round(float(np.percentile(lum, 90))),
            "spread": round(float(np.percentile(lum, 90) - np.percentile(lum, 50))),
            "rough": round(float(mr[m][:, 1].mean())), "metal": round(float(mr[m][:, 2].mean())),
            "coverage": round(float(m.mean()), 3)}


if __name__ == "__main__":
    args = sys.argv[1:]
    out = None
    if "--json" in args:
        out = args[args.index("--json") + 1]
        args = args[:args.index("--json")]
    res = {}
    for d in args:
        for f in sorted(os.listdir(d)):
            if f.endswith(".glb"):
                s = stat(os.path.join(d, f))
                res[f[:-4]] = s
                print(f"{f[:-4]:<30} bc {s['bc_mean']}  lum p50->p90 {s['lum_p50']:>3} -> {s['lum_p90']:>3} "
                      f"(spread {s['spread']:>3})  rough {s['rough']:>3}  metal {s['metal']:>3}  uv {s['coverage']}")
    if out:
        json.dump(res, open(out, "w"), indent=1)
