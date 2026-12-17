# bake_export.py - turn ArmorBlocky.blend (rigid pieces on the blocky R15 body) into Studio-ready game meshes.
#   blender -b ArmorBlocky.blend --factory-startup --python-exit-code 1 -P bake_export.py -- bake [Ironbound|Voidcrystal]
#       -> export/<Set>/<Set>_<Part>_<n>.glb (+ textures/T_<mesh>_{BC,N,R,M}.png) and export/<Set>/parts.json
#   blender -b export/<Set>/Baked_<Set>.blend --factory-startup -P bake_export.py -- look <Set>
#       -> renders/<Set>_baked_{front,3q}.png : the baked meshes only, i.e. what Roblox gets
#
# One game mesh = the pieces of one set that ride one body part, packed greedily up to MESH_TRIS triangles, so a part
# usually needs 1-2 MeshParts. No decimation: every triangle of the souls pass is kept. Each mesh gets one fresh UV atlas
# and a 1024 PBR set baked from its own procedural materials (the scan bump goes into the normal map).
#
# Frame: every GLB is in its body part's own space in ROBLOX axes (origin = part centre, +X = avatar right, +Y up,
# -Z = the way the avatar faces). In Studio: weld the MeshPart to that body part with an identity offset.
import os, sys, json, math
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STAGE = (ARGS + [""])[0]
SETS = ("Ironbound", "Voidcrystal")
MESH_TRIS = 19500   # Roblox MeshPart cap is 20,000
TEX = 1024
SAMPLES = 8
# armour pass 3 (ARMOR_CRITIQUE X1): an ambient-occlusion pass multiplied into the base colour, so overlaps (a mantle on
# a torso, a belt on a robe, a strap on a bracer) get a dark contact line instead of reading as one painted surface
AO_SAMPLES, AO_DIST, AO_MIX = 16, 0.15, 0.6
BODY_COLLS = ("Body", "BlockyBody")
PART_ORDER = ["Head", "UpperTorso", "LowerTorso", "LeftUpperArm", "RightUpperArm", "LeftLowerArm", "RightLowerArm",
              "LeftHand", "RightHand", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg", "LeftFoot",
              "RightFoot"]


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def select(obs, active):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in obs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = active


def use_gpu():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type != "CPU" for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type != "CPU"
            sc.cycles.device = "GPU"
            return
    sc.cycles.device = "CPU"


def groups(set_name):
    """[(part, [objects])] packed up to MESH_TRIS per group, biggest pieces first"""
    by = {}
    for o in bpy.data.collections[set_name].objects:
        if o.type == "MESH":
            by.setdefault(o["part"], []).append(o)
    out = []
    for part in PART_ORDER:
        bins = []
        for o in sorted(by.get(part, []), key=tris, reverse=True):
            n = tris(o)
            b = next((b for b in bins if b[0] + n <= MESH_TRIS), None)
            if b is None:
                b = [0, []]
                bins.append(b)
            b[0] += n
            b[1].append(o)
        out += [(part, b[1]) for b in bins]
    return out


def join(obs, name):
    cps = []
    for o in obs:
        c = o.copy()
        c.data = o.data.copy()
        bpy.context.scene.collection.objects.link(c)
        cps.append(c)
    select(cps, cps[0])
    if len(cps) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    return ob


def uv_atlas(ob):
    me = ob.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    select([ob], ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.003, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(margin=0.003, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def _principled(mat):
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _output(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)


def _lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 0), 1 / 2.4) - 0.055)


def bake_ao(ob, name, set_name, srcs):
    """AO of this game mesh against the rest of its set and the body (its own source pieces, other sets and the game
    meshes already made are hidden: they sit exactly where it does). Returns a TEX x TEX float array, 1 = open."""
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new("AOWorld")
    sc.world.light_settings.distance = AO_DIST
    keep = {o.name for o in bpy.data.collections[set_name].objects} - {o.name for o in srcs}
    for c in BODY_COLLS:
        if c in bpy.data.collections:
            keep |= {o.name for o in bpy.data.collections[c].all_objects}
    hidden = []
    for o in sc.objects:
        if o is not ob and o.type == "MESH" and o.name not in keep and not o.hide_render:
            o.hide_render = True
            hidden.append(o)
    img = bpy.data.images.new(f"T_{name}_AO", TEX, TEX, alpha=False, is_data=True)
    img.colorspace_settings.name = "Non-Color"
    tgt = []
    for m in [s.material for s in ob.material_slots if s.material]:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = img
        m.node_tree.nodes.active = t
        tgt.append((m.node_tree, t))
    sc.cycles.samples = AO_SAMPLES
    select([ob], ob)
    r = bpy.ops.object.bake(type="AO")
    assert r == {"FINISHED"}, (name, "AO")
    sc.cycles.samples = SAMPLES
    for nt, t in tgt:
        nt.nodes.remove(t)
    for o in hidden:
        o.hide_render = False
    ao = np.array(img.pixels[:], dtype=np.float32).reshape(TEX, TEX, 4)[:, :, 0]
    bpy.data.images.remove(img)
    return ao


def bake_maps(ob, out_dir, name, ao=None):
    sc = bpy.context.scene
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = False
    bk = sc.render.bake
    bk.use_selected_to_active = False
    bk.margin, bk.margin_type = 6, "EXTEND"
    bk.target = "IMAGE_TEXTURES"
    bk.normal_space = "TANGENT"
    bk.normal_r, bk.normal_g, bk.normal_b = "POS_X", "POS_Y", "POS_Z"  # OpenGL, what Roblox reads
    mats = [s.material for s in ob.material_slots if s.material]
    paths = {}
    for key, sock, data in (("BC", "Base Color", False), ("R", "Roughness", True), ("M", "Metallic", True),
                            ("N", None, True)):
        img = bpy.data.images.new(f"T_{name}_{key}", TEX, TEX, alpha=False, is_data=data)
        img.colorspace_settings.name = "Non-Color" if data else "sRGB"
        if key == "N":
            img.generated_color = (0.5, 0.5, 1, 1)
        tgt, undo = [], []
        for m in mats:
            nt = m.node_tree
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = img
            nt.nodes.active = t
            tgt.append((nt, t))
            if sock:
                out = _output(m)
                prev = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].is_linked else None
                em = nt.nodes.new("ShaderNodeEmission")
                p = _principled(m)
                if p is None:  # an emission-only material (slits, glow): dark, rough, not metal
                    em.inputs["Color"].default_value = {"BC": (0.02, 0.02, 0.02, 1), "R": (0.8,) * 3 + (1,),
                                                        "M": (0, 0, 0, 1)}[key]
                elif p.inputs[sock].is_linked:
                    nt.links.new(p.inputs[sock].links[0].from_socket, em.inputs["Color"])
                else:
                    v = p.inputs[sock].default_value
                    em.inputs["Color"].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
                nt.links.new(em.outputs[0], out.inputs["Surface"])
                undo.append((nt, em, out, prev))
        select([ob], ob)
        r = bpy.ops.object.bake(type="EMIT" if sock else "NORMAL")
        assert r == {"FINISHED"}, (name, key)
        for nt, em, out, prev in undo:
            nt.nodes.remove(em)
            if prev is not None:
                nt.links.new(prev, out.inputs["Surface"])
        for nt, t in tgt:
            nt.nodes.remove(t)
        if key == "BC" and ao is not None:  # multiply the AO in (in linear light), at AO_MIX strength
            px = np.array(img.pixels[:], dtype=np.float32).reshape(TEX, TEX, 4)
            f = 1.0 - AO_MIX * (1.0 - np.clip(ao, 0, 1))
            px[:, :, :3] = np.clip(_srgb(_lin(px[:, :, :3]) * f[:, :, None]), 0, 1)
            img.pixels.foreach_set(px.ravel())
        path = os.path.join(out_dir, f"T_{name}_{key}.png")
        img.filepath_raw, img.file_format = path, "PNG"
        img.save()
        paths[key] = path
    return paths


def game_material(ob, name, paths):
    mat = bpy.data.materials.new("M_" + name)
    nt = mat.node_tree
    p = _principled(mat)
    for key, sock in (("BC", "Base Color"), ("R", "Roughness"), ("M", "Metallic")):
        img = bpy.data.images.load(paths[key], check_existing=True)
        if key != "BC":
            img.colorspace_settings.name = "Non-Color"
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nt.links.new(t.outputs["Color"], p.inputs[sock])
    img = bpy.data.images.load(paths["N"], check_existing=True)
    img.colorspace_settings.name = "Non-Color"
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(t.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for poly in ob.data.polygons:
        poly.material_index = 0


def part_centres():
    import fit_blocky as FB
    return FB.load_blocky()


def bake_set(set_name):
    sys.path.insert(0, HERE)
    use_gpu()
    out_dir = os.path.join(HERE, "export", set_name)
    tex_dir = os.path.join(out_dir, "textures")
    os.makedirs(tex_dir, exist_ok=True)
    centres = part_centres()
    coll = bpy.data.collections.new(set_name + "_Game")
    bpy.context.scene.collection.children.link(coll)
    meta = {"set": set_name, "frame": "each GLB is in its body part's space, Roblox axes (+X avatar right, +Y up, "
            "-Z forward), origin = part centre: weld to that part with an identity offset", "meshes": {}}
    counter = {}
    for part, obs in groups(set_name):
        counter[part] = counter.get(part, 0) + 1
        name = f"{set_name}_{part}_{counter[part]}"
        ob = join(obs, name)
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        coll.objects.link(ob)
        uv_atlas(ob)
        paths = bake_maps(ob, tex_dir, name, ao=bake_ao(ob, name, set_name, obs))
        game_material(ob, name, paths)
        # into the part's own space, Roblox axes: translate to the part centre, then turn 180 deg about Z so that the
        # glTF exporter's Y-up conversion (x, y, z) -> (x, z, -y) lands exactly on Roblox (-x, z, y)
        ob.data.transform(Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation(-centres[part]["c"]))
        ob.data.update()
        select([ob], ob)
        bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, name + ".glb"), use_selection=True,
                                  export_format="GLB", export_yup=True, export_apply=True,
                                  export_image_format="AUTO", export_materials="EXPORT")
        ob.data.transform(Matrix.Translation(centres[part]["c"]) @ Matrix.Rotation(math.pi, 4, "Z"))
        ob.data.update()
        meta["meshes"][name] = {"part": part, "tris": tris(ob), "pieces": [o.name for o in obs],
                                "maps": {k: os.path.relpath(v, out_dir).replace("\\", "/") for k, v in paths.items()}}
        print("@@", name, part, tris(ob), [o.name for o in obs])
    with open(os.path.join(out_dir, "parts.json"), "w") as fh:
        json.dump(meta, fh, indent=1)
    # keep only the baked game meshes + body for the look check
    for s in SETS:
        sc = bpy.data.collections.get(s)
        if sc:
            for o in list(sc.objects):
                bpy.data.objects.remove(o)
            bpy.data.collections.remove(sc)
    for c in [c for c in bpy.data.collections if c.name.endswith("_Game") and c.name != coll.name]:
        for o in list(c.objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(c)
    bpy.ops.file.make_paths_absolute()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, f"Baked_{set_name}.blend"), relative_remap=False)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    bad = [im.name for im in bpy.data.images if im.source == "FILE" and not os.path.isfile(bpy.path.abspath(im.filepath))]
    assert not bad, f"unresolved textures in the baked file: {bad}"


def look(set_name):
    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.join(HERE, ".."))
    sys.path.insert(0, os.path.join(HERE, "..", "souls"))
    import fit_blocky as FB
    import souls_stage as ST
    ST.use_gpu()
    for v in ("front", "3q"):
        loc, aim, lens = FB.VIEWS[v]
        cam = ST.camera("Cam_" + v, loc, aim, lens)
        ST.render(cam, os.path.join(FB.RENDERS, f"{set_name}_baked_{v}.png"), 720, 1080, 64)
        bpy.data.objects.remove(cam)


if STAGE == "bake":
    # works on any file that follows the contract (a collection per set, meshes with a "part" property), e.g.
    #   blender -b ../../classes/blocky/ClassesBlocky.blend -P bake_export.py -- bake Wizard Rogue
    src = bpy.data.filepath
    names = ARGS[1:] or [s for s in SETS if s in bpy.data.collections]
    for s in names:
        bpy.ops.wm.open_mainfile(filepath=src)
        SETS = tuple(c.name for c in bpy.data.collections if any("part" in o for o in c.objects))
        bake_set(s)
elif STAGE == "look":
    look(ARGS[1])
