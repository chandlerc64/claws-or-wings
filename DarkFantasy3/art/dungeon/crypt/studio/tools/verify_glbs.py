# Re-import handoff GLBs into an empty scene, check every material has its maps and the GLB bbox matches the json,
# draw colliders (red wire), doorway probes (green) and spawn/entrance (yellow), render Workbench texture previews.
#   blender -b --factory-startup -P verify_glbs.py -- <handoff.json> <glbdir> <outprefix>
import bpy, sys, json, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
H = json.load(open(a[0])); D = a[1]; OUTP = a[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
B = lambda r: Vector((r[0], -r[2], r[1]))           # Roblox-local -> Blender
bad = 0
files = [g["file"] for g in H["glbs"]] + sorted(f for f in os.listdir(D) if f.startswith("door_") and f.endswith(".glb"))
for f in files:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(D, f))
    new = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    lo = [1e9] * 3; hi = [-1e9] * 3
    for o in new:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co; r = (w.x, w.z, -w.y)
            for k in range(3): lo[k] = min(lo[k], r[k]); hi[k] = max(hi[k], r[k])
    g = next((g for g in H["glbs"] if g["file"] == f), None)
    err = max(max(abs(lo[k] - g["min"][k]), abs(hi[k] - g["max"][k])) for k in range(3)) if g else 0.0
    nomap = sorted({m.name for o in new for m in o.data.materials if m and not any(n.type == "TEX_IMAGE" and n.image for n in m.node_tree.nodes)})
    sizes = sorted({tuple(n.image.size) for o in new for m in o.data.materials if m for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image})
    bad += err > 0.01
    print(f"[verify] {f}: {len(new)} meshes, bbox err {err:.3f}, map sizes {sizes}, plain (no map) materials {nomap}")
red = bpy.data.materials.new("col"); red.diffuse_color = (1, 0.05, 0.05, 1)
grn = bpy.data.materials.new("door"); grn.diffuse_color = (0.1, 1, 0.2, 1)
yel = bpy.data.materials.new("pt"); yel.diffuse_color = (1, 0.9, 0.1, 1)
def cube(c, s, yaw, mat, wire=True):
    bpy.ops.mesh.primitive_cube_add(size=1, location=B(c), rotation=(0, 0, math.radians(yaw)))
    o = bpy.context.object; o.scale = (s[0], s[2], s[1]); o.data.materials.append(mat)
    if wire: m = o.modifiers.new("w", "WIREFRAME"); m.thickness = 0.15
    o.show_in_front = True
    return o
for c in H["colliders"]: cube(c["pos"], c["size"], -c.get("yaw_deg", 0), red)
for d in H["doorways"]:
    lo, hi = d["probe_min"], d["probe_max"]
    cube([(lo[k] + hi[k]) / 2 for k in range(3)], [hi[k] - lo[k] for k in range(3)], 0, grn, wire=False)
for k in ("spawn", "entrance"):
    if k in H: cube(H[k]["pos"], [1.5, 1.5, 1.5], 0, yel, wire=False)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading
sh.light = "STUDIO"; sh.color_type = "TEXTURE"; sh.show_xray = False
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
lo = [min(g["min"][k] for g in H["glbs"]) for k in range(3)]; hi = [max(g["max"][k] for g in H["glbs"]) for k in range(3)]
ctr = B([(lo[k] + hi[k]) / 2 for k in range(3)]); size = max(hi[k] - lo[k] for k in range(3))
def shot(name, direction, ortho=False, cut=None):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = ctr + Vector(direction).normalized() * size * 1.4
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
    if ortho: cam.data.type = "ORTHO"; cam.data.ortho_scale = size * 1.1
    cam.data.clip_end = size * 10
    if cut is not None: cam.data.clip_start = cut
    sc.render.filepath = f"{OUTP}_{name}.png"; bpy.ops.render.render(write_still=True)
    print("[verify] render", sc.render.filepath)
shot("iso", (1.0, -1.2, 1.0))
if hi[2] - lo[2] > hi[0] - lo[0]: sc.render.resolution_x, sc.render.resolution_y = 1000, 1600
shot("plan", (0, 0, 1), ortho=True, cut=size * 1.4 - (hi[1] - (lo[1] + hi[1]) / 2) + 1.0 + (hi[1] - lo[1]) * 0.55)
print("[verify] bbox mismatches:", bad)
