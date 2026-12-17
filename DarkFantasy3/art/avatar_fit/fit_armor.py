# fit_armor.py - move a Dark Fantasy 3 outfit onto Roblox's template body and ship it as layered accessories.
#   blender -b --factory-startup --python-exit-code 1 -P fit_armor.py -- retarget Ironbound   -> work/Ironbound_fit.blend
#   blender -b work/Ironbound_fit.blend --factory-startup -P fit_armor.py -- render Ironbound [quick]
# Source: ../armor/ArmorSets.blend (collections Ironbound / Voidcrystal on the custom 5.8-stud body, rig "R15").
import os, sys, json, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "armor"))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "classes"))  # studio.py copy (Wizard/Rogue)
import bpy
import numpy as np
from mathutils import Vector as V, Matrix
import fit_lib as F
importlib.reload(F)

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work")
RENDERS = os.path.join(HERE, "renders")
SRC_BLEND = os.path.join(HERE, "..", "armor", "ArmorSets.blend")
# which source .blend holds each set (all on the same custom body + "R15" rig, collection named after the set)
SOURCES = {"Wizard": os.path.join(HERE, "..", "classes", "ClassSets.blend"),
           "Rogue": os.path.join(HERE, "..", "classes", "ClassSets.blend")}
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STAGE, SET = (ARGS + ["", ""])[:2]
LIFT = 3.0  # template LowerTorso sits at z = 0, feet at -2.99: lift onto the render stage floor
for d in (WORK, RENDERS):
    os.makedirs(d, exist_ok=True)

# Which garments make one layered accessory, and its Roblox type / layer order (low = closer to the skin).
GROUPS = {
    "Ironbound": [
        ("IB_Gambeson", "Shirt", 2, ["IB_ArmingSuit"]),
        ("IB_LegPlate", "Pants", 5, ["IB_TassetL", "IB_TassetR", "IB_GreaveL", "IB_GreaveR"]),
        ("IB_Cuirass", "Jacket", 8, ["IB_Chest", "IB_Belt", "IB_PauldronL", "IB_PauldronR"]),
        ("IB_Arms", "Sweater", 9, ["IB_VambraceL", "IB_VambraceR", "IB_GauntletL", "IB_GauntletR"]),
        ("IB_Sabatons", "Shoes", 10, ["IB_SabatonL", "IB_SabatonR"]),
        ("IB_Helm", "Hat", 12, ["IB_Helm"]),
    ],
    # Atlas's class sets (art/classes). The staff, knives and dagger blades stay out: weapons become Tools.
    "Wizard": [
        ("WZ_Robe", "Shirt", 3, ["WZ_Robe", "WZ_SleeveLeft", "WZ_SleeveRight"]),
        ("WZ_BeltKit", "Pants", 6, ["WZ_Belt", "WZ_Buckle", "WZ_Pouch0", "WZ_PouchStud1", "WZ_Pouch2", "WZ_PouchStud3",
                                     "WZ_Pouch4", "WZ_PouchStud5", "WZ_Vial0", "WZ_Cork0", "WZ_Vial1", "WZ_Cork1",
                                     "WZ_Vial2", "WZ_Cork2", "WZ_ScrollCase", "WZ_Grimoire", "WZ_GrimoireIron", "WZ_Chain"]),
        ("WZ_Mantle", "Jacket", 8, ["WZ_Mantle", "WZ_Stole"]),
        ("WZ_Gloves", "Sweater", 9, ["WZ_GloveLeftPalm", "WZ_GloveLeftFingers", "WZ_GloveRightPalm", "WZ_GloveRightFingers"]),
        ("WZ_Boots", "Shoes", 10, ["WZ_BootShaftLeft", "WZ_BootFootLeft", "WZ_BootShaftRight", "WZ_BootFootRight"]),
        ("WZ_Hood", "Hat", 12, ["WZ_Hood"]),
    ],
    "Rogue": [
        ("RG_Underlayer", "Shirt", 2, ["RG_Shirt", "RG_SleeveLeft", "RG_SleeveRight", "RG_TrouserLeft", "RG_TrouserRight"]),
        ("RG_Jerkin", "Jacket", 7, ["RG_Jerkin", "RG_Belt", "RG_ThighPouch"]),
        ("RG_Gear", "Jacket", 8, ["RG_Pauldron", "RG_PauldronLame0", "RG_PauldronLame1", "RG_PauldronRivets",
                                  "RG_Baldric", "RG_Knives", "RG_BackDagger"]),
        ("RG_Arms", "Sweater", 9, ["RG_BracerLeft", "RG_GloveLeftPalm", "RG_GloveLeftFingers", "RG_GloveLeftPlates",
                                   "RG_BracerRight", "RG_GloveRightPalm", "RG_GloveRightFingers", "RG_GloveRightPlates"]),
        ("RG_Boots", "Shoes", 10, ["RG_BootShaftLeft", "RG_BootFootLeft", "RG_BootShaftRight", "RG_BootFootRight"]),
        ("RG_Hood", "Hat", 12, ["RG_Hood", "RG_Cape", "RG_Mask"]),
    ],
}
# base layers: cloth worn against the skin keeps the under-suit gap (folds kept: no snap, just pushed clear)
BASE_LAYER = ("RG_Shirt", "RG_SleeveLeft", "RG_SleeveRight", "RG_TrouserLeft", "RG_TrouserRight")
SKIN_TIGHT = 0.012  # under-suits (smooth-skinned, *ArmingSuit) hug the template cage at this gap
CLEAR = 0.03  # every rigid plate keeps at least this gap


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_source(set_name):
    with bpy.data.libraries.load(SOURCES.get(set_name, SRC_BLEND), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("Body", "R15")]
        dst.collections = [set_name]
    rig = next(o for o in dst.objects if o.name == "R15")
    body = next(o for o in dst.objects if o.name == "Body")
    return body, rig, dst.collections[0]


def unbind(ob):
    mw = ob.matrix_world.copy()
    for m in list(ob.modifiers):
        if m.type == "ARMATURE":
            ob.modifiers.remove(m)
    ob.parent = None
    ob.matrix_world = mw
    ob.data.transform(mw)
    ob.matrix_world = Matrix.Identity(4)


def retarget(set_name):
    clear_scene()
    F.ensure_templates()
    body, rig, coll = load_source(set_name)
    bpy.context.scene.collection.children.link(coll)
    base = F.collection("Roblox")
    arm, cage = F.append_template(base)
    # 1. fit Roblox's cage onto OUR body (same vertices, same UVs), 2. bind every garment to that cage,
    # 3. move the cage back onto the Roblox template body: the garments ride along, exactly like a WrapLayer does
    tb, sb = F.bone_table(arm), F.bone_table(rig)
    R = F.Retarget(F.bake_surface_points(cage), tb, F.mesh_co(body), sb)
    X = F.fit_cage_to_body(cage, tb, body, sb, R)
    garments = [o for o in coll.objects if o.type == "MESH"]
    W = {o.name: F.weights_of(o) for o in garments}
    for ob in garments:
        unbind(ob)
    Tc = F.cage_tris(cage)
    F.wrap_to(garments, X, F.world_cage_coords(cage), Tc, F.tri_labels(F.world_cage_coords(cage), Tc, tb))
    bvh = F.bvh_world(cage)
    report = {}
    for ob in garments:
        if ob.name.endswith("ArmingSuit"):
            F.snap_to_surface(ob, bvh, SKIN_TIGHT)
        tight = ob.name.endswith("ArmingSuit") or ob.name in BASE_LAYER
        worst = F.push_clear(ob, bvh, SKIN_TIGHT if tight else CLEAR)
        report[ob.name] = {"bones": sorted(W[ob.name]), "min_clearance": round(worst, 4)}
        print("@@", ob.name, report[ob.name])
    # the visual body for renders: Roblox's Rthro mannequin, wrapped from its own cage onto the template cage
    body_on_template(base, cage)
    for o in (body, rig):
        bpy.data.objects.remove(o)
    with open(os.path.join(WORK, f"{set_name}_retarget.json"), "w") as fh:
        json.dump(report, fh, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, f"{set_name}_fit.blend"))


def import_mannequin(fname, coll_name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(F.TEMPLATES, fname))
    bpy.context.view_layer.update()  # fresh matrix_world before flattening the FBX hierarchy
    new = [o for o in bpy.data.objects if o not in before]
    coll = F.collection(coll_name)
    for o in new:
        for c in o.users_collection:
            c.objects.unlink(o)
        coll.objects.link(o)
    geo = [o for o in new if o.name.endswith("_Geo") or "_Geo." in o.name]
    cage = next(o for o in new if o.type == "MESH" and "InnerCage" in o.name)
    junk = [o for o in new if o not in geo and o is not cage and o.type == "MESH"]
    for o in geo:  # flatten the FBX's 100x / 0.01 parenting into plain world-space meshes
        mw = o.matrix_world.copy()
        o.animation_data_clear()  # the Slender FBX carries keys that put the parts back at render time
        o.data = o.data.copy()  # mirrored parts can share one mesh: transform each copy once
        if o.data.shape_keys:  # renders use the shape-key basis, which mesh.transform() leaves behind
            o.shape_key_clear()
        for m in list(o.modifiers):
            o.modifiers.remove(m)
        o.parent = None
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)
    mw = cage.matrix_world.copy()
    cage.parent = None
    cage.data.transform(mw)
    cage.matrix_world = Matrix.Identity(4)
    for o in junk + [o for o in new if o.type != "MESH"]:
        bpy.data.objects.remove(o)
    return geo, cage


def skin_mat():
    m = bpy.data.materials.get("MannequinSkin") or bpy.data.materials.new("MannequinSkin")
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (0.42, 0.33, 0.28, 1)
    p.inputs["Roughness"].default_value = 0.6
    return m


def body_on_template(base, tcage):
    geo, mcage = import_mannequin("RthroMannequin_With-Cages.fbx", "Mannequin")
    idx, miss = F.match_cages(mcage, tcage)
    print("@@ rthro->template cage match, uv misses:", miss)
    T = F.world_cage_coords(tcage)
    F.wrap_to(geo, F.world_cage_coords(mcage), T[idx], F.cage_tris(mcage))
    bpy.data.objects.remove(mcage)
    for o in geo:
        o.data.materials.clear()
        o.data.materials.append(skin_mat())
        o.name = "MQ_" + o.name


def lift_all(dz):
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.parent is None and not o.name.startswith(("Floor", "Backdrop")):
            o.location.z += dz


VIEWS = {"front": ((0, -17.0, 3.2), (0, 0, 3.0), 60), "side": ((17.0, 0, 3.2), (0, 0, 3.0), 60),
         "back": ((0, 17.0, 3.2), (0, 0, 3.0), 60), "3q": ((10.5, -13.5, 4.4), (0, 0, 3.0), 60)}


def render(set_name, quick):
    import studio as ST
    for o in bpy.data.objects:
        if o.name.endswith("_Att") or o.name.startswith("Template_Cage") or o.type == "ARMATURE":
            o.hide_render = True
    lift_all(LIFT)
    ST.build_studio()
    w, h, s = (480, 720, 24) if quick else (900, 1350, 96)
    tag = ARGS[2] if len(ARGS) > 2 and ARGS[2] != "quick" else "template"
    for v, (loc, aim, lens) in VIEWS.items():
        cam = ST.camera("Cam_" + v, loc, aim, lens)
        ST.render(cam, os.path.join(RENDERS, f"{set_name}_{tag}_{v}.png"), w, h, s)
        bpy.data.objects.remove(cam)


if STAGE == "retarget":
    retarget(SET)
elif STAGE == "render":
    render(SET, "quick" in ARGS)
