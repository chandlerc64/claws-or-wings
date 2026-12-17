# build_armor.py - Dark Fantasy 3 armour: a realistic R15 body base, the endgame "Voidcrystal Knight" set and the
# starter "Ironbound" set, every piece rigid-skinned to its R15 bone. Reproducible from scratch.
# Run (Blender 5.3):
#   blender -b --factory-startup --python-exit-code 1 -P build_armor.py -- build        -> ArmorSets.blend
#   blender -b ArmorSets.blend --python-exit-code 1 -P build_armor.py -- render [quick] -> renders/*.png
#   blender -b ArmorSets.blend --python-exit-code 1 -P build_armor.py -- export         -> export/*.fbx, *.glb, parts.json
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib
import bpy
from mathutils import Vector as V, Quaternion, Euler
import armor_lib as AL
import body as B
import studio as ST
for mod in (AL, B, ST):
    importlib.reload(mod)

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STAGE = ARGS[0] if ARGS else "build"
RENDERS = os.path.join(HERE, "renders")
os.makedirs(RENDERS, exist_ok=True)


def build():
    AL.clear_scene()
    base = AL.collection("Base")
    body = B.build_body(base)
    body.data.materials.append(AL.mat_skin("Skin"))
    rig = B.build_rig(base)
    B.skin_body(body, rig)
    import sets
    importlib.reload(sets)
    sets.build_all(body, rig)
    ST.build_studio()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ArmorSets.blend"))
    print("@@ body tris", AL.tris(body))


def show_only(set_name):
    """set_name: 'Body', 'Ironbound' or 'Voidcrystal'"""
    for c in bpy.data.collections:
        if c.name in ("Ironbound", "Voidcrystal"):
            c.hide_render = c.name != set_name
            c.hide_viewport = c.name != set_name


VIEWS = {  # name: (camera location, aim, lens)
    "front": ((0, -17.0, 3.4), (0, 0, 3.25), 60),
    "side": ((17.0, 0, 3.4), (0, 0, 3.25), 60),
    "back": ((0, 17.0, 3.4), (0, 0, 3.25), 60),
    "3q": ((10.5, -13.5, 4.6), (0, 0, 3.25), 60),
    "legs": ((4.5, -7.5, 1.5), (0, 0, 1.25), 60),  # close-ups for review, not part of the turnaround
    "torso": ((2.6, -7.0, 4.9), (0, 0, 4.55), 60),
    "crystal": ((3.2, -3.4, 5.6), (0.55, 0.2, 5.1), 70),
}
TURNAROUND = ["front", "side", "back", "3q"]


def render_stage(quick=False):
    sc = bpy.context.scene
    w, h = (480, 720) if quick else (900, 1350)
    samples = 48 if quick else 192
    sets = [a for a in ARGS[1:] if a in ("Body", "Ironbound", "Voidcrystal")] or ["Body", "Ironbound", "Voidcrystal"]
    views = [a for a in ARGS[1:] if a in VIEWS] or TURNAROUND
    for s in sets:
        show_only(s)
        for v in views:
            loc, aim, lens = VIEWS[v]
            cam = ST.camera("Cam_" + v, loc, aim, lens)
            ST.render(cam, os.path.join(RENDERS, f"{s}_{v}.png"), w, h, samples)
            bpy.data.objects.remove(cam)


def turn(rig, bone, axis, deg):
    """rotate a pose bone about its own head, around an armature-space axis (posed parents first)"""
    from mathutils import Matrix
    pb = rig.pose.bones[bone]
    h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()


def pose(rig, moves):
    """moves: [(bone, axis, deg)]; a 'Left' bone is mirrored onto 'Right' when the name has {side}"""
    for b in rig.pose.bones:
        b.matrix_basis.identity()
    bpy.context.view_layer.update()
    for bone, axis, deg in moves:
        turn(rig, bone, axis, deg)


def fp_stage():
    """first-person guard pose: wrists measured at x +-0.46, 1.1 studs ahead of the eye; a 26 mm camera pitched ~18 deg
    down frames both gauntlets like an FPS view model. The near clip hides the inside of the head."""
    rig = bpy.data.objects["R15"]
    moves = []
    for side, sg in (("Left", 1), ("Right", -1)):
        moves += [(side + "UpperArm", "X", -75), (side + "UpperArm", "Y", 50 * sg), (side + "LowerArm", "X", -55)]
    pose(rig, moves)
    # first person reads the gauntlet itself: a cool moon key over the shoulder, the torch moved beside the player
    # (front right, low) so its warm light rims the plates, the violet rim kept from behind
    key = bpy.data.lights.new("FPKey", "AREA")
    key.energy, key.size, key.color = 160, 3.0, (0.74, 0.74, 1.0)
    ko = bpy.data.objects.new("FPKey", key)
    bpy.context.scene.collection.objects.link(ko)
    ko.location = (1.6, 0.8, 7.0)
    ko.rotation_euler = (V((0, -1.6, 3.6)) - V(ko.location)).to_track_quat("-Z", "Y").to_euler()
    torch = bpy.data.objects["Torch"]
    torch.location = (2.6, -3.0, 5.6)
    torch.data.energy = 40
    for s in ("Voidcrystal", "Ironbound"):
        show_only(s)
        for n in ("VC_HaloA", "VC_HaloB", "VC_Shards"):
            if n in bpy.data.objects:
                bpy.data.objects[n].hide_render = True
        cam = ST.camera("Cam_fp", (0, -0.30, 5.40), (0, -3.0, 4.52), 26, fstop=2.0, focus=1.25)
        cam.data.clip_start = 0.32
        ST.render(cam, os.path.join(RENDERS, f"{s}_firstperson.png"), 1600, 900, 384 if "quick" not in ARGS else 48)
        bpy.data.objects.remove(cam)


def pose_stage():
    """rig test: a stride with a raised sword arm, the head turned; every piece must stay on its bone"""
    rig = bpy.data.objects["R15"]
    pose(rig, [("LeftUpperLeg", "X", -38), ("LeftLowerLeg", "X", 60), ("LeftFoot", "X", -15),
               ("RightUpperLeg", "X", 20), ("RightLowerLeg", "X", 22),
               ("LowerTorso", "Z", 10), ("UpperTorso", "Z", -14), ("UpperTorso", "X", 6),
               ("RightUpperArm", "X", -150), ("RightUpperArm", "Y", 20), ("RightLowerArm", "X", -40),
               ("LeftUpperArm", "X", -50), ("LeftUpperArm", "Y", -25), ("LeftLowerArm", "X", -70),
               ("Head", "Z", 25), ("Head", "X", 8)])
    w, h = (480, 720) if "quick" in ARGS else (900, 1350)
    for s in ("Body", "Ironbound", "Voidcrystal"):
        show_only(s)
        cam = ST.camera("Cam_pose", (10.5, -13.5, 4.6), (0, 0, 3.25), 60)
        ST.render(cam, os.path.join(RENDERS, f"{s}_posetest.png"), w, h, 48 if "quick" in ARGS else 256)
        bpy.data.objects.remove(cam)


if STAGE == "build":
    build()
elif STAGE == "render":
    render_stage(quick="quick" in ARGS)
elif STAGE == "fp":
    fp_stage()
elif STAGE == "pose":
    pose_stage()
elif STAGE == "export":
    import sets
    sets.export_all()
