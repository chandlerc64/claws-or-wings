"""render_crypt.py - eye-level renders of a finished enemy in the Sunken Crypt's own lighting, next to the official
blocky R15 for scale (rest + attack poses).

  blender -b <SunkenCrypt.blend> -P render_crypt.py -- <Name> <r15_blocky_official.json> [x y yaw_deg]

Reads art/enemies/<Name>/<Name>.blend (the rig + actions), writes art/enemies/<Name>/crypt_<shot>.png.
"""
import bpy, sys, os, json, math
from mathutils import Vector, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
A = sys.argv[sys.argv.index("--") + 1:]
NAME, R15 = A[0], A[1]
X, Y = (float(A[2]), float(A[3])) if len(A) > 3 else (8.0, 26.0)
OUT = os.path.join(HERE, NAME)
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
hit, loc, *_ = sc.ray_cast(dg, Vector((X, Y, 4.0)), Vector((0, 0, -1)))
FZ = loc.z if hit else 0.0
print(f"[crypt] floor at z {FZ:.3f}")
# the creature
lib = os.path.join(OUT, f"{NAME}.blend")
with bpy.data.libraries.load(lib, link=False) as (src, dst):
    dst.collections = [NAME]
    dst.actions = list(src.actions)
col = dst.collections[0]
sc.collection.children.link(col)
root = col.objects["HumanoidRootPart"]
root.location = root.location + Vector((X, Y, FZ))
parts = [o for o in col.objects if o.type == "MESH" and o.name != "HumanoidRootPart"]
# the blocky R15 for scale: boxes from the official measurements, Roblox (x, y, z) -> Blender (x, -z, y)
R = json.load(open(R15))
grey = bpy.data.materials.new("r15"); grey.use_nodes = True
b = next(n for n in grey.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value = (0.16, 0.16, 0.17, 1); b.inputs["Roughness"].default_value = 0.6
for p in R["parts"]:
    if p["name"] == "HumanoidRootPart":
        continue
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object; o.name = "R15_" + p["name"]
    sx, sy, sz = p["size"]; px, py, pz = p["pos"]
    o.scale = (sx, sz, sy)
    o.location = (X + 3.2 + px, Y - 0.8 - pz, FZ + py)
    o.data.materials.append(grey)
# camera at a player's eye level, a few studs in front
cam = sc.camera
cam.data.lens = 32
def shot(tag, anim=None, t=0.0, cam_off=(-2.0, 10.5, 4.4), look=(1.4, 0, 2.9)):
    for o in parts:
        o.animation_data_clear()
        o.rotation_euler = (0, 0, 0)
        if anim:
            act = bpy.data.actions.get(f"{NAME}_{anim}_{o.name}")
            if act:
                o.animation_data_create(); o.animation_data.action = act
                if getattr(act, "slots", None) and len(act.slots):
                    o.animation_data.action_slot = act.slots[0]
    sc.frame_set(round(t * 30))
    c = Vector((X, Y, FZ))
    lift = float(os.environ.get("CRYPT_LIFT", "0"))                  # taller creatures: raise the view
    cam.location = c + Vector(cam_off) + Vector((0, 0, lift * 0.5))
    cam.rotation_euler = ((c + Vector(look) + Vector((0, 0, lift))) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, f"crypt_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("[crypt] wrote", sc.render.filepath)
sc.render.resolution_x, sc.render.resolution_y = 1400, 900
sc.render.resolution_percentage = 100
sc.cycles.samples = int(os.environ.get("CRYPT_SAMPLES", "96"))
sc.cycles.use_denoising = True
shots = os.environ.get("CRYPT_SHOTS", "rest,windup,attack").split(",")
POSES = json.load(open(os.path.join(OUT, f"{NAME}_anims.json")))
for s in shots:
    if s == "rest":
        shot("rest")
    elif s == "windup":
        shot("windup", "windup", POSES["windup"]["length"], cam_off=(-6.0, 8.0, 4.4), look=(0.8, 0.4, 3.2))
    elif s == "attack":
        mk = POSES["attack"]["markers"]
        shot("attack", "attack", mk[0]["t"] if mk else 0.15, cam_off=(-6.5, 6.0, 4.4), look=(0.8, 0.8, 2.8))
    elif s == "close":
        shot("close", None, 0, cam_off=(1.6, 4.2, 4.6), look=(0, 0.6, 4.0))
