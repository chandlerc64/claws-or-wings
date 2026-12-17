# glb_zero_metal.py - make a GLB's non-metal materials import into Roblox as NON-metal.
#
# Why: Blender's glTF exporter packs roughness into the G channel of the metallicRoughness texture and, when a
# material has no metallic texture, fills B (metalness) with WHITE and relies on metallicFactor = 0. Roblox's
# importer ignores metallicFactor and turns B straight into the MetalnessMap, so every material arrives as polished
# metal (white MetalnessMap): stone/plaster/wood mirror the lights as a flat cream glare.
# Clearing MetalnessMap afterwards in Studio is NOT a fix: any edited SurfaceAppearance needs a new TexturePack and
# that upload fails in the DF3 place ("Referenced Asset NN is NOT found"), so the texture renders blank white.
# So fix it in the file, before upload: B := 0 for every material whose name doesn't match METAL.
#
#   python glb_zero_metal.py in.glb out.glb [metal_regex=Iron|Gold|Metal|Steel|Brass|Bronze|Chain]
import json, struct, sys, re, io
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
METAL = re.compile(sys.argv[3] if len(sys.argv) > 3 else r"Iron|Gold|Metal|Steel|Brass|Bronze|Chain", re.I)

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

views = js["bufferViews"]
chunks = [binc[v.get("byteOffset", 0): v.get("byteOffset", 0) + v["byteLength"]] for v in views]

# which images are metal-roughness maps of non-metal materials (and not shared with a metal one)
want, keep = set(), set()
for m in js.get("materials", []):
    t = m.get("pbrMetallicRoughness", {}).get("metallicRoughnessTexture")
    if not t:
        continue
    img = js["textures"][t["index"]]["source"]
    (keep if METAL.search(m.get("name", "")) else want).add(img)
fixed = []
for img in sorted(want - keep):
    I = js["images"][img]
    vi = I["bufferView"]
    im = Image.open(io.BytesIO(chunks[vi])).convert("RGB")
    r, g, _ = im.split()
    out = Image.merge("RGB", (r, g, Image.new("L", im.size, 0)))
    buf = io.BytesIO()
    if "png" in I.get("mimeType", ""):
        out.save(buf, "PNG")
    else:
        out.save(buf, "JPEG", quality=92)
    chunks[vi] = buf.getvalue()
    fixed.append(I.get("name", str(img)))

# rebuild the BIN chunk (4-byte aligned views)
newbin, pos = bytearray(), 0
for v, c in zip(views, chunks):
    pad = (-len(newbin)) % 4
    newbin += b"\0" * pad
    v["byteOffset"] = len(newbin)
    v["byteLength"] = len(c)
    newbin += c
newbin += b"\0" * ((-len(newbin)) % 4)
js["buffers"][0]["byteLength"] = len(newbin)
jb = json.dumps(js, separators=(",", ":")).encode()
jb += b" " * ((-len(jb)) % 4)
total = 12 + 8 + len(jb) + 8 + len(newbin)
with open(dst, "wb") as f:
    f.write(struct.pack("<III", 0x46546C67, 2, total))
    f.write(struct.pack("<II", len(jb), 0x4E4F534A)); f.write(jb)
    f.write(struct.pack("<II", len(newbin), 0x004E4942)); f.write(newbin)
print(f"[zero_metal] {src} -> {dst}: {len(fixed)} maps B=0, kept metal: {len(keep)}, {total/1e6:.2f} MB")
