# build_classes.py - Dark Fantasy 3 class sets (Wizard "Ashen Magus", Rogue "Gravewarden") on Rook's realistic R15 body.
# Body, rig and helpers come from Rook's armour build (armor_lib.py, body.py, studio.py, copied here unchanged), so every
# class fits the same skeleton as the Knight sets (Ironbound / Voidcrystal in art/armor/).
# Run (Blender 5.3):
#   blender -b --factory-startup --python-exit-code 1 -P build_classes.py -- build          -> ClassSets.blend
#   blender -b ClassSets.blend --python-exit-code 1 -P build_classes.py -- render [quick] [Wizard|Rogue] [views]
#   blender -b ClassSets.blend --python-exit-code 1 -P build_classes.py -- fp | pose | lineup | export
import os, sys, json, math, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V, Matrix
import armor_lib as AL
import body as B
import studio as ST
import classlib as CL
import garments as G
import stage as SG

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STAGE = ARGS[0] if ARGS else "build"
QUICK = "quick" in ARGS
RENDERS = os.path.join(HERE, "renders")
os.makedirs(RENDERS, exist_ok=True)
SETS = ["Wizard", "Rogue"]


def build():
    AL.clear_scene()
    base = AL.collection("Base")
    body = B.build_body(base)
    body.data.materials.append(AL.mat_skin("Skin"))
    rig = B.build_rig(base)
    B.skin_body(body, rig)
    import wizard
    wizard.build(body, rig)
    if "wizonly" not in ARGS:
        import rogue
        rogue.build(body, rig)
    SG.build_stage()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ClassSets.blend"))
    for c in SETS:
        col = bpy.data.collections.get(c)
        if col:
            print("@@", c, "pieces", len(col.objects), "tris", sum(AL.tris(o) for o in col.objects if o.type == "MESH"))


def show_only(name):
    for c in bpy.data.collections:
        if c.name in SETS:
            c.hide_render = c.name != name
            c.hide_viewport = c.name != name


VIEWS = {
    "front": ((0, -15.5, 3.6), (0, 0, 3.15), 55),
    "side": ((15.5, 0, 3.6), (0, 0, 3.15), 55),
    "back": ((0, 11.5, 3.6), (0, 0, 3.15), 65),
    "3q": ((9.5, -12.5, 4.3), (0, 0, 3.15), 55),
    "face": ((1.4, -4.2, 5.35), (0, 0, 5.05), 60),
    "belt": ((2.6, -4.6, 3.3), (0.2, 0, 2.9), 55),
}
TURN = ["front", "side", "back", "3q"]


def render_stage():
    w, h = (480, 720) if QUICK else (1000, 1500)
    spp = 32 if QUICK else 160
    sets = [a for a in ARGS[1:] if a in SETS] or SETS
    views = [a for a in ARGS[1:] if a in VIEWS] or TURN
    for s in sets:
        show_only(s)
        for v in views:
            loc, aim, lens = VIEWS[v]
            cam = ST.camera("Cam_" + v, loc, aim, lens)
            SG.render(cam, os.path.join(RENDERS, f"{s}_{v}.png"), w, h, spp)
            bpy.data.objects.remove(cam)


def turn(rig, bone, axis, deg):
    pb = rig.pose.bones[bone]
    hd = pb.head.copy()
    pb.matrix = Matrix.Translation(hd) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-hd) @ pb.matrix
    bpy.context.view_layer.update()


def pose(rig, moves):
    for b in rig.pose.bones:
        b.matrix_basis.identity()
    bpy.context.view_layer.update()
    for bone, axis, deg in moves:
        turn(rig, bone, axis, deg)


def fp_stage():
    rig = bpy.data.objects["R15"]
    moves = []
    for side, sg in (("Left", 1), ("Right", -1)):
        moves += [(side + "UpperArm", "X", -70), (side + "UpperArm", "Y", 34 * sg), (side + "LowerArm", "X", -34)]
    pose(rig, moves)
    # a warm practical near the hands (torch held off-screen) so the glove materials read; the moon stays the key
    import stage as _sg
    _sg._light("FPTorch", "POINT", (-1.2, -2.2, 4.6), (0, -2.0, 4.0), (1.0, 0.58, 0.28), 60, 0.2)
    for s in [a for a in ARGS[1:] if a in SETS] or SETS:
        show_only(s)
        hide = [o for o in bpy.data.collections[s].objects if o.name in ("WZ_Hood", "RG_Hood", "RG_Mask", "WZ_Staff")]
        for o in hide:
            o.hide_render = True
        cam = ST.camera("Cam_fp", (0, -0.30, 5.40), (0, -3.0, 3.55), 34)
        cam.data.clip_start = 0.30
        SG.render(cam, os.path.join(RENDERS, f"{s}_firstperson.png"), 1280, 720, 32 if QUICK else 128)
        bpy.data.objects.remove(cam)
        for o in hide:
            o.hide_render = False


def pose_stage():
    rig = bpy.data.objects["R15"]
    pose(rig, [("LeftUpperLeg", "X", -36), ("LeftLowerLeg", "X", 55), ("LeftFoot", "X", -12),
               ("RightUpperLeg", "X", 22), ("RightLowerLeg", "X", 20),
               ("LowerTorso", "Z", 10), ("UpperTorso", "Z", -12), ("UpperTorso", "X", 6),
               ("RightUpperArm", "X", -120), ("RightUpperArm", "Y", 15), ("RightLowerArm", "X", -45),
               ("LeftUpperArm", "X", -45), ("LeftUpperArm", "Y", -20), ("LeftLowerArm", "X", -65),
               ("Head", "Z", 22), ("Head", "X", 8)])
    w, h = (480, 720) if QUICK else (1000, 1500)
    for s in [a for a in ARGS[1:] if a in SETS] or SETS:
        show_only(s)
        cam = ST.camera("Cam_pose", (9.5, -12.5, 4.3), (0, 0, 3.15), 55)
        SG.render(cam, os.path.join(RENDERS, f"{s}_posetest.png"), w, h, 32 if QUICK else 128)
        bpy.data.objects.remove(cam)


def export_all():
    out = os.path.join(HERE, "export")
    os.makedirs(out, exist_ok=True)
    rig = bpy.data.objects["R15"]
    body = bpy.data.objects["Body"]
    report = {}
    for s in SETS:
        col = bpy.data.collections.get(s)
        if not col:
            continue
        meshes = [o for o in col.objects if o.type == "MESH"]
        bpy.ops.object.select_all(action="DESELECT")
        for o in meshes + [rig, body]:
            o.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.export_scene.fbx(filepath=os.path.join(out, f"{s}.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"},
                                 add_leaf_bones=False, bake_anim=False, apply_scale_options="FBX_SCALE_UNITS",
                                 mesh_smooth_type="FACE", use_armature_deform_only=True)
        report[s] = {o.name: AL.tris(o) for o in meshes}
    json.dump(report, open(os.path.join(out, "parts.json"), "w"), indent=1)
    print("@@ export", {k: sum(v.values()) for k, v in report.items()})


def lineup_stage():
    """both sets side by side (the same body is duplicated per set for the shot)"""
    rig = bpy.data.objects["R15"]
    w, h = (900, 600) if QUICK else (2000, 1300)
    offs = {"Wizard": V((1.6, 0, 0)), "Rogue": V((-1.6, 0, 0))}
    base = bpy.data.objects["Body"]
    for c in bpy.data.collections:
        if c.name in SETS:
            c.hide_render = False
    # duplicate rig + body + set per set
    for s, off in offs.items():
        new_rig = rig.copy()
        new_rig.data = rig.data
        bpy.context.scene.collection.objects.link(new_rig)
        new_rig.location = off
        nb = base.copy()
        bpy.context.scene.collection.objects.link(nb)
        nb.parent = new_rig
        nb.modifiers["Armature"].object = new_rig
        for o in bpy.data.collections[s].objects:
            o.parent = new_rig
            if "Armature" in o.modifiers:
                o.modifiers["Armature"].object = new_rig
    base.hide_render = True
    rig.hide_render = True
    cam = ST.camera("Cam_line", (2.0, -17.5, 4.0), (0, 0, 3.0), 50)
    SG.render(cam, os.path.join(RENDERS, "Classes_lineup.png"), w, h, 32 if QUICK else 160)


if STAGE == "build":
    build()
elif STAGE == "render":
    render_stage()
elif STAGE == "fp":
    fp_stage()
elif STAGE == "pose":
    pose_stage()
elif STAGE == "lineup":
    lineup_stage()
elif STAGE == "export":
    export_all()

