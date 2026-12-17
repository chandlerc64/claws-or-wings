# package.py - turn a retargeted outfit (work/<Set>_fit.blend) into Roblox LAYERED ACCESSORIES and check them.
#   blender -b work/Ironbound_fit.blend --factory-startup --python-exit-code 1 -P package.py -- package Ironbound
#       -> export/<Set>/<Item>.fbx (armature + skinned mesh + _InnerCage/_OuterCage + _Att) and <Item>_{BC,N,R,M}.png
#   blender -b --factory-startup --python-exit-code 1 -P package.py -- validate Ironbound   -> export/<Set>/validate.json
#   blender -b --factory-startup --python-exit-code 1 -P package.py -- bodies Ironbound [quick]
#       -> renders/<Set>_on_<Body>.png : every item re-fitted by its cage onto Roblox's Rthro, Slender and Classic bodies
import os, sys, json, math, importlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "armor"))
sys.path.append(os.path.join(HERE, "..", "classes"))  # studio.py copy (Wizard/Rogue)
sys.path.insert(0, os.path.join(os.path.expanduser("~"), ".claude", "skills", "blender-texture-baking", "scripts"))
import bpy, bmesh
import numpy as np
from mathutils import Vector as V, Matrix
import fit_lib as F
import fit_armor as FA
import roblox_levels as RL

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STAGE, SET = (ARGS + ["", ""])[:2]
OUT = os.path.join(HERE, "export", SET)
TRI_BUDGET = 3950  # Roblox layered accessory cap is 4,000 triangles
TEX = 1024
ATT = {"Shirt": "BodyFront_Att", "Jacket": "BodyFront_Att", "Sweater": "BodyFront_Att", "TShirt": "BodyFront_Att",
       "Pants": "WaistCenter_Att", "Shorts": "WaistCenter_Att", "DressSkirt": "WaistCenter_Att",
       "Shoes": "WaistCenter_Att", "Hat": "Hat_Att"}


def select(obs, active=None):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in obs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or obs[0]


def join_copies(names, new_name):
    cps = []
    for n in names:
        src = bpy.data.objects[n]
        c = src.copy()
        c.data = src.data.copy()
        c.modifiers.clear()
        bpy.context.scene.collection.objects.link(c)
        cps.append(c)
    select(cps)
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = new_name
    return ob


def make_low(high, name, cage_bvh, cage):
    low = high.copy()
    low.data = high.data.copy()
    low.name = name
    bpy.context.scene.collection.objects.link(low)
    n = F.tris(low)
    if n > TRI_BUDGET:
        m = low.modifiers.new("Budget", "DECIMATE")
        m.ratio = TRI_BUDGET / n * 0.98
        m.use_collapse_triangulate = True
    low.modifiers.new("Tri", "TRIANGULATE")
    select([low])
    for m in list(low.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    assert F.tris(low) <= 4000, (name, F.tris(low))
    F.push_clear(low, cage_bvh, 0.006)  # decimation pulls some vertices back into the body
    F.lift_off_cage(low, cage)
    # one fresh UV atlas, one material
    while low.data.uv_layers:
        low.data.uv_layers.remove(low.data.uv_layers[0])
    low.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    low.data.materials.clear()
    mat = bpy.data.materials.new("M_" + name)
    low.data.materials.append(mat)
    for p in low.data.polygons:
        p.material_index = 0
        p.use_smooth = True
    # skin: at most 4 bones a vertex, normalised (Roblox rule)
    bpy.ops.object.vertex_group_limit_total(limit=4)
    bpy.ops.object.vertex_group_normalize_all(lock_active=False)
    for g in list(low.vertex_groups):
        if g.name not in F.DEFORM_BONES:
            low.vertex_groups.remove(g)
    return low


def bake(low, high, name):
    import bake_maps
    importlib.reload(bake_maps)
    r = bake_maps.run(low=low.name, high=[high.name], maps=["basecolor", "roughness", "metallic", "normal", "ao"],
                      res=TEX, samples=16, margin_px=8, extrusion=0.03, out=OUT, name=name)
    # Roblox has no AO slot and lights metal very differently from Cycles: roblox_levels folds a little AO in and
    # lifts metal / dark cloth so the map reads in game like the Blender render (the "black bake" fix)
    bc = bpy.data.images.load(bpy.path.abspath(r["maps"]["basecolor"]), check_existing=True)
    ao = bpy.data.images.load(bpy.path.abspath(r["maps"]["ao"]), check_existing=True)
    me = bpy.data.images.load(bpy.path.abspath(r["maps"]["metallic"]), check_existing=True)
    a = np.empty(TEX * TEX * 4, np.float32)
    o = np.empty(TEX * TEX * 4, np.float32)
    m = np.empty(TEX * TEX * 4, np.float32)
    bc.pixels.foreach_get(a)
    ao.pixels.foreach_get(o)
    me.pixels.foreach_get(m)
    a = a.reshape(-1, 4)
    a[:, :3] = RL.levels(a[:, :3].astype(np.float64), m.reshape(-1, 4)[:, 0], o.reshape(-1, 4)[:, 0])
    bc.pixels.foreach_set(a.ravel())
    bc.save()
    os.remove(bpy.path.abspath(ao.filepath_raw))
    return r


def wire_material(low, name):
    """the baked maps on the low mesh: for the FBX (embedded) and for preview renders"""
    mat = low.data.materials[0]
    nt = mat.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for key, sock, data in (("BC", "Base Color", False), ("R", "Roughness", True), ("M", "Metallic", True)):
        img = bpy.data.images.load(os.path.join(OUT, f"T_{name}_{key}.png"), check_existing=True)
        if data:
            img.colorspace_settings.name = "Non-Color"
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nt.links.new(t.outputs["Color"], p.inputs[sock])
    img = bpy.data.images.load(os.path.join(OUT, f"T_{name}_N.png"), check_existing=True)
    img.colorspace_settings.name = "Non-Color"
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(t.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])


def package(set_name):
    os.makedirs(OUT, exist_ok=True)
    for o in bpy.data.objects:  # free the item names (an item may share its name with its only source piece)
        if o.type == "MESH" and o.name[:3] in ("IB_", "VC_", "WZ_", "RG_"):
            o.name = o.name + "_src"
    arm = bpy.data.objects["Roblox_R15"]
    cage = bpy.data.objects["Template_Cage"]
    items = {}
    for name, kind, order, parts in FA.GROUPS[set_name]:
        high = join_copies([p + "_src" for p in parts], name + "_High")
        low = make_low(high, name, F.bvh_world(cage), cage)
        r = bake(low, high, name)
        wire_material(low, name)
        bpy.data.objects.remove(high)
        # skin to the template armature
        mw = low.matrix_world.copy()
        low.parent = arm
        low.matrix_parent_inverse = arm.matrix_world.inverted()
        low.matrix_world = mw
        m = low.modifiers.new("Armature", "ARMATURE")
        m.object = arm
        # cages
        cp = bpy.data.objects.new(name + "_Cages", None)
        bpy.context.scene.collection.objects.link(cp)
        inner, outer, off = F.make_cage_pair(name, cage, [low], bpy.context.scene.collection)
        inner.parent = outer.parent = cp
        att = bpy.data.objects[ATT[kind]]  # the template's own marker (exact name: the importer keys on "_Att")
        att.hide_render = True
        items[name] = {"type": kind, "order": order, "parts": parts, "tris": F.tris(low),
                       "outer_cage_max_offset": round(float(off.max()), 3), "attachment": ATT[kind],
                       "maps": {k: os.path.basename(v) for k, v in r["maps"].items() if k != "ao"}}
        print("@@", name, items[name])
        select([arm, low, cp, inner, outer, att], active=arm)
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,
                                 object_types={"ARMATURE", "MESH", "EMPTY"}, apply_scale_options="FBX_SCALE_UNITS",
                                 path_mode="COPY", embed_textures=True, add_leaf_bones=False, bake_anim=False,
                                 mesh_smooth_type="FACE", use_tspace=False)
        low["item"] = True
    with open(os.path.join(OUT, "items.json"), "w") as fh:
        json.dump({"set": set_name, "units": "1 Blender unit = 1 stud; Roblox template body (Combined-Template.blend)",
                   "items": items}, fh, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(FA.WORK, f"{set_name}_packaged.blend"))


# ------------------------------------------------------------------------------------------------ validate
def validate(set_name):
    """re-import every exported FBX into an empty scene and check it against Roblox's layered-accessory rules"""
    meta = json.load(open(os.path.join(OUT, "items.json")))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    F.ensure_templates()
    tarm, tcage = F.append_template(F.collection("Ref"))
    for o in list(bpy.data.objects):  # keep only the cage, so imported names stay exact
        if o is not tcage:
            bpy.data.objects.remove(o)
    tkey = F.uv_key(tcage)
    report, ok_all = {}, True
    for name, info in meta["items"].items():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"))
        new = {o.name: o for o in bpy.data.objects if o not in before}
        bpy.context.view_layer.update()
        mesh = next((o for n, o in new.items() if n == name), None)
        inner = next((o for n, o in new.items() if n.startswith(name + "_InnerCage")), None)
        outer = next((o for n, o in new.items() if n.startswith(name + "_OuterCage")), None)
        armo = next((o for o in new.values() if o.type == "ARMATURE"), None)
        att = [n for n in new if n.endswith("_Att")]
        c = {}
        c["mesh, cages, armature, attachment present"] = all([mesh, inner, outer, armo]) and bool(att)
        if all([mesh, inner, outer, armo]):
            P = F.mesh_co(mesh)
            c["tris <= 4000"] = F.tris(mesh) <= 4000
            c["one UV set, inside 0-1"] = len(mesh.data.uv_layers) == 1 and all(
                0 <= d.uv[0] <= 1 and 0 <= d.uv[1] <= 1 for d in mesh.data.uv_layers[0].data)
            c["<= 4 bones a vertex"] = max(len([g for g in v.groups if g.weight > 0]) for v in mesh.data.vertices) <= 4
            c["every vertex skinned"] = min(len(v.groups) for v in mesh.data.vertices) >= 1
            c["bones are R15 names"] = all(g.name in F.DEFORM_BONES for g in mesh.vertex_groups)
            c["inside 8x8x8 studs"] = bool((P.max(0) - P.min(0) <= 8).all())
            for cg, lab in ((inner, "inner"), (outer, "outer")):
                k = F.uv_key(cg)
                c[f"{lab} cage: template vertex count"] = len(cg.data.vertices) == len(tcage.data.vertices)
                c[f"{lab} cage: template UVs"] = sorted(k.values()) == sorted(tkey.values())
            Ci, Co = F.world_cage_coords(inner), F.world_cage_coords(outer)
            Ti = F.world_cage_coords(tcage)
            c["inner cage untouched"] = float(np.abs(np.sort(Ci, 0) - np.sort(Ti, 0)).max()) < 2e-3
            nrm = np.array([tuple(v.normal) for v in inner.data.vertices])
            c["outer cage never inside inner"] = bool((np.einsum("ij,ij->i", Co - Ci, nrm) >= -1e-4).all())
            h, top, _ = F.cage_heights(Ci, Co, [tuple(p.vertices) for p in inner.data.polygons], P)
            inside_outer = float((h <= top + 1e-3).mean())
            c["no vertex inside the body (inner cage)"] = float(h.min()) > -0.005  # 0.005: crease sign ties
            c["vertices inside the outer cage >= 97%"] = inside_outer >= 0.97
            nm = bmesh.new()
            nm.from_mesh(mesh.data)
            info["non_manifold_edges"] = sum(1 for e in nm.edges if not e.is_manifold)
            nm.free()
            info["inside_outer_pct"] = round(inside_outer * 100, 1)
            info["min_body_gap"] = round(float(h.min()), 4)
        ok = all(c.values())
        ok_all &= ok
        report[name] = {"pass": ok, "checks": c, **info}
        print("@@", name, "PASS" if ok else "FAIL", [k for k, v in c.items() if not v])
        for o in new.values():
            bpy.data.objects.remove(o)
    report["_all_pass"] = ok_all
    with open(os.path.join(OUT, "validate.json"), "w") as fh:
        json.dump(report, fh, indent=1, default=str)


# ------------------------------------------------------------------------------------------------ other bodies
BODIES = {"Rthro": "RthroMannequin_With-Cages.fbx", "Slender": "RthroSlenderMannequin_With-Cages.fbx",
          "Classic": "ClassicMannequin_With-Cages.fbx"}


def bodies(set_name, quick):
    """every shipped item, re-fitted cage-to-cage onto other Roblox bodies: the WrapLayer preview"""
    import studio as ST
    for body, fname in BODIES.items():
        bpy.ops.wm.open_mainfile(filepath=os.path.join(FA.WORK, f"{set_name}_packaged.blend"))
        tcage = bpy.data.objects["Template_Cage"]
        T = F.world_cage_coords(tcage)
        Tt = F.cage_tris(tcage)
        tlab = F.tri_labels(T, Tt, F.bone_table(bpy.data.objects["Roblox_R15"]))
        for o in list(bpy.data.objects):
            if o.name.startswith("MQ_") or (o.type == "MESH" and not o.get("item") and not o.name.endswith("_Att")
                                            and o.name != "Template_Cage"):
                bpy.data.objects.remove(o)
        geo, mcage = FA.import_mannequin(fname, "Mannequin")
        idx, miss = F.match_cages(tcage, mcage)  # template vertex -> this body's cage vertex
        M = F.world_cage_coords(mcage)[idx]
        items = [o for o in bpy.data.objects if o.get("item")]
        F.wrap_to(items, T, M, Tt, tlab)
        bpy.data.objects.remove(mcage)
        for o in geo:
            o.data.materials.clear()
            o.data.materials.append(FA.skin_mat())
        for o in bpy.data.objects:
            if o.name.endswith("_Att") or o.type == "ARMATURE" or "Cage" in o.name:
                o.hide_render = True
        zmin = min(F.mesh_co(o)[:, 2].min() for o in geo)
        FA.lift_all(-zmin)
        ST.build_studio()
        if os.environ.get("FIT_DEBUG"):
            dg = bpy.context.evaluated_depsgraph_get()
            for inst in dg.object_instances:
                o = inst.object
                if o.type == "MESH" and not o.original.hide_render:
                    me = o.to_mesh()
                    zs = [(inst.matrix_world @ v.co).z for v in me.vertices]
                    print("@@inst", body, o.name, round(min(zs), 2), round(max(zs), 2), len(zs))
                    o.to_mesh_clear()
        w, h, s = (480, 720, 24) if quick else (720, 1080, 64)
        top = max(F.mesh_co(o)[:, 2].max() for o in geo)
        for v, (loc, aim, lens) in (("front", ((0, -17.0, top * 0.55), (0, 0, top * 0.5), 60)),
                                    ("3q", ((10.5, -13.5, top * 0.75), (0, 0, top * 0.5), 60))):
            cam = ST.camera("Cam_" + v, loc, aim, lens)
            ST.render(cam, os.path.join(FA.RENDERS, f"{set_name}_on_{body}_{v}.png"), w, h, s)
            bpy.data.objects.remove(cam)
        print("@@ body", body, "uv misses", miss)


if STAGE == "package":
    package(SET)
elif STAGE == "validate":
    validate(SET)
elif STAGE == "bodies":
    bodies(SET, "quick" in ARGS)
