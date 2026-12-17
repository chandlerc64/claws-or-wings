"""render_ossuary.py - eye-level renders of a finished Ossuary enemy in the Drowned Ossuary's own lighting, next to the
official blocky R15 for scale (rest, windup end, attack at its strike marker).

  blender -b <dungeon/drowned/build/drowned_scene.blend> -P render_ossuary.py -- <Name> <r15_blocky_official.json>

drowned_scene.blend comes from `build_drowned.py -- scene` (gitignored, rebuild it there).
Reads art/enemies/<Name>/<Name>.blend (the rig + actions), writes art/enemies/<Name>/ossuary_<shot>.png.
The thrall and crawler stand in the first Straight looking north up the corridor; the Bellwarden stands on the
Sanctum's fight floor with the fallen bell behind it.  Fills, exposure and fire strength copy build_drowned's
corridor / arena shots so the creature sits in the same light as the kit renders.
"""
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
A = sys.argv[sys.argv.index("--") + 1:]
NAME, R15 = A[0], A[1]
OUT = os.path.join(HERE, NAME)
sc = bpy.context.scene

# where each creature stands: (x, y, yaw facing the camera, room look, eye lift for tall creatures)
SPOT = {
    "DrownedThrall": dict(xy=(8.0, 14.0), room="corridor", lift=0.6, back=10.5),
    "OssuaryCrawler": dict(xy=(8.0, 14.0), room="corridor", lift=-0.8, back=10.0),
    "Bellwarden": dict(xy=(8.0, 118.0), room="arena", lift=1.6, back=19.0),
}[NAME]
X, Y = SPOT["xy"]
YAW = math.pi                                            # the creature faces south, toward a camera at its south
RZ = Matrix.Rotation(YAW, 4, "Z")
FZ = 0.0
C = Vector((X, Y, FZ))


def world(v):
    """creature-local (+Y forward, Z up, ground origin) -> world."""
    return C + (RZ @ Vector(v))


# render-only fills: the same violet Ambient stand-ins as build_drowned.render()
ROOM = {
    "corridor": dict(exp=0.9, warm=11.0, fills=[((8, 8, 15), (12, 12), 1400), ((8, 24, 15), (12, 12), 1100),
                                               ((8, 40, 15), (12, 12), 1100), ((8, 56, 15), (12, 12), 1100)]),
    "arena": dict(exp=0.8, warm=18.0, fills=[((8, 112, 26), (40, 30), 9000), ((8, 135, 26), (40, 18), 5000)]),
}[SPOT["room"]]


def fill(loc, size, energy, colour=(0.6, 0.27, 1.0), rot=(0, 0, 0)):
    l = bpy.data.lights.new("Fill", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = energy; l.color = colour
    o = bpy.data.objects.new("Fill", l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot


for c, s, e in ROOM["fills"]:
    fill(c, s, e)
    # the upward bounce sits just above the floor: at z 4 (build_drowned's value) it hung inside the creatures and
    # lit their heads and chests from a few studs away while their legs stayed dark below it
    fill((c[0], c[1], 0.08), s, e * 0.6, rot=(math.pi, 0, 0))
sc.view_settings.exposure = float(os.environ.get("OS_EXP", ROOM["exp"]))
for ld in bpy.data.lights:
    if "fire_w" in ld.keys():
        ld.energy = ld["fire_w"] * float(os.environ.get("OS_WARM", ROOM["warm"]))

# the creature, parented under a yaw pivot at its ground point
lib = os.path.join(OUT, f"{NAME}.blend")
with bpy.data.libraries.load(lib, link=False) as (src, dst):
    dst.collections = [NAME]
    dst.actions = list(src.actions)
col = dst.collections[0]
sc.collection.children.link(col)
piv = bpy.data.objects.new("Pivot", None); sc.collection.objects.link(piv)
piv.location = C; piv.rotation_euler = (0, 0, YAW)
root = col.objects["HumanoidRootPart"]
root.parent = piv
parts = [o for o in col.objects if o.type == "MESH" and o.name != "HumanoidRootPart"]

# the blocky R15 for scale, beside the creature: Roblox (x, y, z) -> Blender (x, -z, y)
R = json.load(open(R15))
grey = bpy.data.materials.new("r15"); grey.use_nodes = True
b = next(n for n in grey.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value = (0.16, 0.16, 0.17, 1); b.inputs["Roughness"].default_value = 0.6
side = {"DrownedThrall": 3.2, "OssuaryCrawler": 3.6, "Bellwarden": 4.6}[NAME]
for p in R["parts"]:
    if p["name"] == "HumanoidRootPart":
        continue
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object; o.name = "R15_" + p["name"]
    sx, sy, sz = p["size"]; px, py, pz = p["pos"]
    o.scale = (sx, sz, sy)
    o.location = world((-side + px, -1.6 - pz, py))      # the creature's left (frame right in the camera)
    o.rotation_euler = (0, 0, YAW)
    o.data.materials.append(grey)

cd = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam)
sc.camera = cam
cd.lens = 30
cd.clip_start = 0.1


def shot(tag, anim=None, t=0.0, cam_off=(-2.0, 10.5, 4.4), look=(-1.2, 0, 2.9), lift=None, lens=30):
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
    lift = SPOT["lift"] if lift is None else lift
    cd.lens = lens
    cam.location = world(Vector(cam_off) + Vector((0, 0, lift * 0.5)))
    tgt = world(Vector(look) + Vector((0, 0, lift)))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    if "Clapper" in col.objects:
        o = col.objects["Clapper"]; dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg)
        print(f"[ossuary] {tag}: Clapper lowest z {min((oe.matrix_world @ v.co).z for v in oe.data.vertices):.3f} at t {t:.3f}")
    sc.render.filepath = os.path.join(OUT, f"ossuary_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("[ossuary] wrote", sc.render.filepath)


sc.render.resolution_x, sc.render.resolution_y = 1400, 900
sc.render.resolution_percentage = 100
sc.cycles.samples = int(os.environ.get("OS_SAMPLES", "96"))
sc.cycles.use_denoising = True
POSES = json.load(open(os.path.join(OUT, f"{NAME}_anims.json")))
bk = SPOT["back"]
for s in os.environ.get("OS_SHOTS", "rest,windup,attack").split(","):
    if s == "rest":
        shot("rest", None, 0, cam_off=(2.0, bk, 4.4))
    elif s == "windup":
        shot("windup", "windup", POSES["windup"]["length"], cam_off=(-5.5, bk * 0.85, 4.4), look=(-0.6, 0.8, 3.0))
    elif s == "attack":
        mk = POSES["attack"]["markers"]
        shot("attack", "attack", mk[0]["t"] if mk else 0.15, cam_off=(-6.0, bk * 0.8, 4.4), look=(-0.6, 1.4, 2.4))
    elif s == "close":                                   # the face and shoulder, close, from the front-left
        shot("close", None, 0, cam_off=(-1.9, 4.8, 6.2), look=(-0.35, 0.55, 5.45), lift=0.0, lens=40)
