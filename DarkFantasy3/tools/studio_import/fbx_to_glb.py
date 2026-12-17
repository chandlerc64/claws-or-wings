# fbx_to_glb.py - turn a town/gothic kit FBX (MeshParts named <Asset>_<Material>[_n]) into one GLB with its
# materials.json maps embedded (downsized to 1024), so a single Model upload brings every SurfaceAppearance.
#   blender -b --factory-startup -P fbx_to_glb.py -- <in.fbx> <materials.json> <out.glb> [max_px=1024]
# Writes <out>.json: {min, max} Roblox bbox (x, y, z) = Blender (x, z, -y), mesh names, tris, materials.
import bpy, os, sys, json, re

argv = sys.argv[sys.argv.index("--") + 1:]
FBX, MATS, OUT = (os.path.abspath(a) for a in argv[:3])
MAXPX = int(argv[3]) if len(argv) > 3 else 1024
ROOT = os.path.dirname(MATS)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
# bake every object transform into the mesh (FBX unit scale, axis fix) so the GLB carries plain geometry
for o in bpy.context.scene.objects:
    o.select_set(o.type == "MESH")
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o.type != "MESH":
        bpy.data.objects.remove(o)

mats = json.load(open(MATS))["materials"]
# not every material has maps: give the leftovers a dark grim plain colour (moss reads dark teal-green, not neon)
FALLBACK = {"Moss": [0.07, 0.12, 0.08]}
for k, rgb in FALLBACK.items():
    mats.setdefault(k, {"kind": "plain", "rgb": rgb})
_imgs = {}


def img(rel, data):
    if not rel:
        return None
    p = os.path.join(ROOT, rel)
    if p in _imgs:
        return _imgs[p]
    im = bpy.data.images.load(p)
    if max(im.size) > MAXPX:
        k = MAXPX / max(im.size)
        im.scale(max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k)))
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    im.pack()
    _imgs[p] = im
    return im


def make(name):
    spec = mats.get(name, {})
    src = mats.get(spec.get("maps_from"), spec) if spec.get("maps_from") else spec
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    if spec.get("kind") == "plain":
        r, g, bl = spec.get("rgb", [0.5, 0.5, 0.5])
        b.inputs["Base Color"].default_value = (r, g, bl, 1)
        return m
    c = img(src.get("ColorMap"), False)
    if c:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = c
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if spec.get("alpha"):
            nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
            m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    rmap = img(src.get("RoughnessMap"), True)
    if rmap:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = rmap
        nt.links.new(t.outputs["Color"], b.inputs["Roughness"])
    mmap = img(src.get("MetalnessMap"), True)
    if mmap:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = mmap
        nt.links.new(t.outputs["Color"], b.inputs["Metallic"])
    n = img(src.get("NormalMap"), True)
    if n:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = n
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


cache, info = {}, {"meshes": [], "tris": 0, "missing": []}
lo = [1e9] * 3; hi = [-1e9] * 3
for o in objs:
    mname = re.sub(r"_\d+$", "", o.name.split("_", 1)[1]) if "_" in o.name else o.name
    mname = mname.split(".")[0]
    if mname not in mats and "_" in mname:
        # door / sub-asset meshes: GildedRaven_FrontDoor_DoorPlanks -> DoorPlanks (last segment)
        mname = mname.rsplit("_", 1)[1]
    if mname not in mats:
        info["missing"].append(o.name)
    if mname not in cache:
        cache[mname] = make(mname)
    o.data.materials.clear()
    o.data.materials.append(cache[mname])
    t = sum(len(p.vertices) - 2 for p in o.data.polygons)
    info["tris"] += t
    info["meshes"].append([o.name, t])
    for v in o.data.vertices:
        r = (v.co.x, v.co.z, -v.co.y)
        for i in range(3):
            lo[i] = min(lo[i], r[i]); hi[i] = max(hi[i], r[i])
info["min"], info["max"] = lo, hi
info["materials"] = sorted(cache)

# split into several GLBs (each Model upload stays well under the size cap); group by material so maps aren't repeated
MAXTRIS = int(os.environ.get("GLB_MAXTRIS", "100000"))
order = sorted(objs, key=lambda o: o.data.materials[0].name)
groups, cur, ct = [], [], 0
for o in order:
    t = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if cur and ct + t > MAXTRIS:
        groups.append(cur); cur, ct = [], 0
    cur.append(o); ct += t
groups.append(cur)
info["files"] = []
for i, g in enumerate(groups):
    fn = OUT[:-4] + f"_{i:02d}.glb"
    for o in bpy.context.scene.objects:
        o.select_set(o in g)
    bpy.ops.export_scene.gltf(filepath=fn, export_format="GLB", use_selection=True, export_apply=True,
                              export_image_format="JPEG", export_materials="EXPORT")
    glo = [1e9] * 3; ghi = [-1e9] * 3
    for o in g:
        for v in o.data.vertices:
            r = (v.co.x, v.co.z, -v.co.y)
            for k in range(3):
                glo[k] = min(glo[k], r[k]); ghi[k] = max(ghi[k], r[k])
    info["files"].append({"file": os.path.basename(fn), "meshes": [o.name for o in g], "min": glo, "max": ghi,
                          "mb": round(os.path.getsize(fn) / 1e6, 2)})
    print("[glb]", fn, info["files"][-1]["mb"], "MB", len(g), "meshes")
json.dump(info, open(OUT[:-4] + ".json", "w"), indent=1)
print("[glb] total", info["tris"], "tris", len(objs), "meshes", "missing:", info["missing"],
      "bbox", [round(x, 2) for x in lo], [round(x, 2) for x in hi])
