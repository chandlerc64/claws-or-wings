# Sunken Crypt (assembled sample in SunkenCrypt.blend) -> Studio GLBs, maps embedded at <=1024 JPEG.
#   blender -b <SunkenCrypt.blend> -P crypt_to_glb.py -- <outdir> [maxtris=100000]
# Every mesh is split by material and named <Part>_<n>__<Material> (one MeshPart, one SurfaceAppearance each).
# Writes <outdir>/SunkenCrypt_glbs.json: per GLB its Roblox-local bbox (x,y,z) = Blender (x, z, -y).
import bpy, os, sys, json, re
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(a[0]); MAXT = int(a[1]) if len(a) > 1 else 100000
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    if o.type != "MESH" or any(m and m.name == "Dust" for m in o.data.materials):
        bpy.data.objects.remove(o, do_unlink=True)   # cameras, Cycles lights (exported as JSON instead), the mist volume
# downsize every texture to 1024 (SurfaceAppearance max) and keep alpha on the card maps
for im in bpy.data.images:
    if im.size[0] > 1024:
        im.scale(1024, 1024)
for m in bpy.data.materials:
    if m.name in ("Flame", "Smoke", "Taper", "Grime"):
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
# separate by material, bake transforms
bpy.ops.object.select_all(action="DESELECT")
objs = [o for o in bpy.data.objects if o.type == "MESH"]
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.object.make_single_user(object=True, obdata=True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in objs:
    if len(o.data.materials) > 1:
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.separate(type="MATERIAL"); bpy.ops.object.mode_set(mode="OBJECT")
count = {}
parts = []
for o in sorted([o for o in bpy.data.objects if o.type == "MESH"], key=lambda o: o.name):
    used = {p.material_index for p in o.data.polygons}
    if not o.data.polygons: bpy.data.objects.remove(o, do_unlink=True); continue
    mat = o.data.materials[min(used)].name if o.data.materials else "None"
    keep = [s for i, s in enumerate(o.data.materials) if i == min(used)]
    base = re.sub(r"\.\d+$", "", o.name)
    count[base] = count.get(base, 0) + 1
    o.name = f"{base}_{count[base]:02d}__{mat}"; o.data.name = o.name
    parts.append(o)
def rb(o):
    lo = [1e9] * 3; hi = [-1e9] * 3
    for v in o.data.vertices:
        r = (v.co.x, v.co.z, -v.co.y)
        for k in range(3): lo[k] = min(lo[k], r[k]); hi[k] = max(hi[k], r[k])
    return lo, hi
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
big = [(o.name, tri(o)) for o in parts if tri(o) > 10000]
assert not big, big
# group spatially (south to north, Roblox -Z) so each GLB is one stretch of the crypt
parts.sort(key=lambda o: (-(sum(rb(o)[0][2] + rb(o)[1][2] for _ in [0]) / 2), o.name))
groups, cur, ct = [], [], 0
for o in parts:
    t = tri(o)
    if cur and ct + t > MAXT: groups.append(cur); cur, ct = [], 0
    cur.append(o); ct += t
groups.append(cur)
info = {"files": [], "tris": sum(tri(o) for o in parts), "meshes": len(parts)}
for i, g in enumerate(groups):
    fn = os.path.join(OUT, f"sunkencrypt_{i:02d}.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for o in g: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=fn, export_format="GLB", use_selection=True, export_apply=True,
                              export_image_format="JPEG", export_materials="EXPORT", export_lights=False, export_cameras=False)
    lo = [min(rb(o)[0][k] for o in g) for k in range(3)]; hi = [max(rb(o)[1][k] for o in g) for k in range(3)]
    info["files"].append({"file": os.path.basename(fn), "tris": sum(tri(o) for o in g), "max_mesh_tris": max(tri(o) for o in g),
                          "mb": round(os.path.getsize(fn) / 1e6, 2), "min": [round(v, 3) for v in lo], "max": [round(v, 3) for v in hi],
                          "meshes": [o.name for o in g]})
    print("[glb]", info["files"][-1]["file"], info["files"][-1]["mb"], "MB", info["files"][-1]["tris"], "tris", len(g), "meshes")
json.dump(info, open(os.path.join(OUT, "SunkenCrypt_glbs.json"), "w"), indent=1)
print("[glb] total", info["tris"], "tris", info["meshes"], "meshes")
