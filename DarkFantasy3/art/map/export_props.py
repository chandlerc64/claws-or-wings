# export_props.py - the session 3-5 valley pieces for Roblox (the terrain itself is bake_export.py terrain).
#   DF3_TREES=0 DF3_COVER=0 DF3_NOFOG=1 blender -b --factory-startup --python-exit-code 1 -P export_props.py -- <out_dir> [what...]
#   what: castle hamlet cliffs lanterns place sky (default: all)
# Writes <out>/export/*.glb, tex/*.png, sky/*.png and props.json (Roblox coords) for the Studio assembly.
# Axes: 1 Blender unit = 1 stud; Roblox (x, y, z) = Blender (x, z, -y).
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(argv[0])
WHAT = set(argv[1:]) or {"castle", "hamlet", "cliffs", "lanterns", "place", "sky"}
sys.argv = [sys.argv[0], "--", OUT, "build"]  # build_valley / bake_export read argv at import
os.environ.setdefault("DF3_NOFOG", "1")
import valley_core as V
import build_valley as BV
import bake_export as BE

EXP, TEXD = BE.EXP, BE.TEXD
SKYD = os.path.join(EXP, "sky")
os.makedirs(SKYD, exist_ok=True)


def R(v):  # Blender world -> Roblox
    return [round(float(v.x), 2), round(float(v.z), 2), round(float(-v.y), 2)]


def select_only(objs, active=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


def joined_copy(objs, name):
    """Real (modifier-applied, transform-applied) copy of objs joined into one mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    mats = []
    for o in objs:
        me = o.evaluated_get(dg).to_mesh()
        me = me.copy()
        me.transform(o.matrix_world)
        remap = []
        for m in o.data.materials:
            if m not in mats:
                mats.append(m)
            remap.append(mats.index(m))
        for p in me.polygons:
            p.material_index = remap[p.material_index] if remap else 0
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def decimate(ob, max_tris):
    t = tri_count(ob)
    if t <= max_tris:
        return
    select_only([ob])
    d = ob.modifiers.new("dec", "DECIMATE")
    d.ratio = max_tris / t * 0.97
    bpy.ops.object.modifier_apply(modifier="dec")


def unwrap(ob, margin=0.004):
    select_only([ob])
    if not ob.data.uv_layers:
        ob.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake_all_mats(ob, img, kind, samples):
    """bake_export.bake_into for an object with several materials: the target image goes in every material."""
    for m in ob.data.materials:
        nt = m.node_tree
        node = nt.nodes.get("BakeTarget") or nt.nodes.new("ShaderNodeTexImage")
        node.name = "BakeTarget"
        node.image = img
        nt.nodes.active = node
    BE.only_visible([ob])
    select_only([ob])
    sc = bpy.context.scene
    sc.cycles.samples = samples
    kw = dict(type=kind, margin=8, use_clear=True)
    if kind == "DIFFUSE":
        kw["pass_filter"] = {"COLOR"}
    if kind == "NORMAL":
        kw["normal_space"] = "TANGENT"
    bpy.ops.object.bake(**kw)


def bake_atlas(ob, key, res, emit=False):
    """Colour x AO (+ emission for lit windows), normal and roughness into one atlas; swaps in the export material."""
    BE.RES = res
    alb = BE.new_image(key + "_alb", False); bake_all_mats(ob, alb, "DIFFUSE", 4)
    ao = BE.new_image(key + "_ao", True); bake_all_mats(ob, ao, "AO", 48)
    a = BE.px(alb); o = BE.px(ao)
    a[..., :3] = a[..., :3] * (0.45 + 0.55 * o[..., :3])
    if emit:
        em = BE.new_image(key + "_em", False); bake_all_mats(ob, em, "EMIT", 4)
        e = BE.px(em)
        a[..., :3] = np.clip(a[..., :3] + e[..., :3] * 0.35, 0, 1)  # lit glass reads warm, not blown out
    cp = os.path.join(TEXD, key + "_C.png"); BE.save_png(alb, cp, a)
    nrm = BE.new_image(key + "_nrm", True); bake_all_mats(ob, nrm, "NORMAL", 4)
    npth = os.path.join(TEXD, key + "_N.png"); BE.save_png(nrm, npth)
    rg = BE.new_image(key + "_rgh", True); bake_all_mats(ob, rg, "ROUGHNESS", 4)
    rp = os.path.join(TEXD, key + "_R.png"); BE.save_png(rg, rp)
    ob.data.materials.clear()
    ob.data.materials.append(BE.export_material(key, cp, rp, npth))
    return {"C": cp, "N": npth, "R": rp}


def split(ob, max_tris=9500, max_ext=1500.0):
    """Cut a mesh into pieces under Roblox's per-mesh limits by halving along its longest axis (by face centre)."""
    out, todo = [], [ob]
    while todo:
        o = todo.pop()
        co = np.array([v.co for v in o.data.vertices])
        ext = co.max(0) - co.min(0)
        if tri_count(o) <= max_tris and ext.max() <= max_ext:
            out.append(o)
            continue
        ax = int(np.argmax(ext))
        cen = np.array([p.center for p in o.data.polygons])
        cut = float(np.median(cen[:, ax]))
        halves = []
        for side in (0, 1):
            bm = bmesh.new(); bm.from_mesh(o.data)
            kill = [f for f in bm.faces if (f.calc_center_median()[ax] < cut) == bool(side)]
            bmesh.ops.delete(bm, geom=kill, context="FACES")
            me = bpy.data.meshes.new(f"{o.name}_{side}"); bm.to_mesh(me); bm.free()
            for m in o.data.materials:
                me.materials.append(m)
            h = bpy.data.objects.new(f"{o.name}_{side}", me)
            bpy.context.scene.collection.objects.link(h)
            halves.append(h)
        bpy.data.objects.remove(o)
        todo += [h for h in halves if len(h.data.polygons)]
    for i, o in enumerate(out):
        o.name = o.data.name = f"{ob_base(o.name)}_{i:02d}"
    return out


def ob_base(n):
    return n.split("_")[0]


def export_baked(name, objs, res, emit=False, max_tris=None):
    ob = joined_copy(objs, name)
    if max_tris:
        decimate(ob, max_tris)
    unwrap(ob)
    tex = bake_atlas(ob, name, res, emit)
    pieces = split(ob)
    m = BE.export_glb(pieces, os.path.join(EXP, f"{name.lower()}.glb"))
    m["tex"] = {k: os.path.basename(v) for k, v in tex.items()}
    return m


# ------------------------------------------------------------------ pieces
def ex_castle(man):
    objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("Ravencrest_", "CragRock"))]
    man["castle"] = export_baked("Ravencrest", objs, 2048, emit=True)
    man["castle_lights"] = [R(o.location) for o in bpy.data.objects if o.name.startswith("CastleGlow")]


def ex_hamlet(man):
    man["hamlet"] = export_baked("Hamlet", [bpy.data.objects["Hamlet"]], 2048, emit=True)
    man["hamlet_lights"] = [R(o.location) for o in bpy.data.objects if o.name.startswith("HamletWin_")]


def ex_cliffs(man):
    """The hamlet cliff scans: one decimated template per unique scan, then every placement."""
    col = bpy.data.collections["HamletCliffs"]
    uniq = sorted({o.data for o in col.objects}, key=lambda m: m.name)
    temps = []
    for k, me in enumerate(uniq):
        src = next(o for o in col.objects if o.data == me)
        t = bpy.data.objects.new(f"Cliff{k}", me.copy())
        bpy.context.scene.collection.objects.link(t)
        decimate(t, 9000)
        t.location = (k * 200.0, 0, -900)
        temps.append(t)
    m = {"glb": None, "templates": [], "place": []}
    for k, t in enumerate(temps):
        # its own scan maps carry over (UVs kept by the decimate); bake them to 1024 so the import is self-contained
        unwrap_keep = t.data.uv_layers.active is not None
        if not unwrap_keep:
            unwrap(t)
        t.location = (0, 0, 0)
        tex = bake_atlas(t, f"Cliff{k}", 1024)
        t.location = (k * 200.0, 0, 0)
        co = np.array([v.co for v in t.data.vertices])
        m["templates"].append({"name": t.name, "tex": {a: os.path.basename(b) for a, b in tex.items()},
                               "size": [float(x) for x in (co.max(0) - co.min(0))]})
    m["glb"] = BE.export_glb(temps, os.path.join(EXP, "cliffs.glb"))
    for o in col.objects:
        k = uniq.index(o.data)
        e = o.matrix_world.to_euler("XYZ")
        s = o.matrix_world.to_scale()
        m["place"].append([k, *R(o.matrix_world.translation), round(e.x, 4), round(e.y, 4), round(e.z, 4),
                           round(s.x, 4), round(s.y, 4), round(s.z, 4)])
    man["cliffs"] = m


def ex_lanterns(man):
    col = bpy.data.collections["Lanterns"]
    lam = next(o for o in col.objects if o.type == "MESH")
    me = lam.data
    parts = []
    for mi, mat in enumerate(me.materials):
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != mi], context="FACES")
        m2 = bpy.data.meshes.new("Lantern" + mat.name.replace("Lantern", "")); bm.to_mesh(m2); bm.free()
        o = bpy.data.objects.new(m2.name, m2)
        bpy.context.scene.collection.objects.link(o)
        parts.append(o)
    man["lantern_glb"] = BE.export_glb(parts, os.path.join(EXP, "lantern.glb"))
    man["lanterns"] = [[*R(o.location), round(o.rotation_euler.z, 4)] for o in col.objects if o.type == "MESH"]
    man["lantern_lights"] = [R(o.location) for o in col.objects if o.type == "LIGHT"]


def ex_place(man):
    """Pine and rock placements on the CURRENT ground (the templates already in Studio are reused)."""
    import trees as TR
    from build_valley import NT, texset, fog_out
    mb = TR.bark_material(NT, texset, fog_out)
    mn = TR.needle_material(NT, fog_out)
    meshes = [TR.pine_mesh(500 + k, mb, mn) for k in range(6)]
    TR.scatter_pines(meshes, BV.HERO, BV.FAR, 3200)
    hx, hz, _, hr = V.HAMLET
    place = []
    for o in bpy.data.collections["Pines"].objects:
        x, y, z = o.location
        rx, rz = x, -y
        if math.hypot(rx - hx, (rz - hz) * 1.35) < hr + 14 or math.hypot(rx - 950, rz + 1050) < 260:
            continue  # off the hamlet promontory and Ravencrest's crag
        k = int(o.data.name.split("_")[1]) - 500
        place.append([k, round(rx, 1), round(z, 1), round(rz, 1), round(o.rotation_euler.z, 3), round(o.scale.z, 1)])
    man["pines"] = place
    names = sorted({o.data.name for o in bpy.data.collections["Rocks"].objects})
    man["rocks"] = []
    for o in bpy.data.collections["Rocks"].objects:
        x, y, z = o.location
        e = o.rotation_euler
        man["rocks"].append([names.index(o.data.name), round(x, 2), round(z, 2), round(-y, 2),
                             round(e.x, 3), round(e.y, 3), round(e.z, 3), round(o.scale.z, 2)])
    man["rock_mesh_names"] = names


def ex_sky(man, size=1024):
    """Render the six Roblox skybox faces straight from the cold-night world shader (no objects, no moon disc:
    Roblox's Sky draws the moon itself)."""
    sc = bpy.context.scene
    for o in sc.objects:
        o.hide_render = True
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 64
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = float(os.environ.get("DF3_SKY_EXP", "0.6"))
    cd = bpy.data.cameras.new("SkyCam"); cd.type = "PERSP"; cd.angle = math.radians(90); cd.clip_end = 1e6
    cam = bpy.data.objects.new("SkyCam", cd); sc.collection.objects.link(cam); sc.camera = cam
    faces = {  # Roblox (forward, image-right, image-up), measured in realism.md
        "Ft": ((0, 0, -1), (1, 0, 0), (0, 1, 0)), "Bk": ((0, 0, 1), (-1, 0, 0), (0, 1, 0)),
        "Lf": ((1, 0, 0), (0, 0, 1), (0, 1, 0)), "Rt": ((-1, 0, 0), (0, 0, -1), (0, 1, 0)),
        "Up": ((0, 1, 0), (0, 0, -1), (1, 0, 0)), "Dn": ((0, -1, 0), (0, 0, 1), (1, 0, 0)),
    }
    B = lambda v: Vector((v[0], -v[2], v[1]))
    for name, (f, r, u) in faces.items():
        f, r, u = B(f), B(r), B(u)
        # camera looks down -Z with +X right, +Y up
        cam.matrix_world = Matrix((
            (r.x, u.x, -f.x, 0), (r.y, u.y, -f.y, 0), (r.z, u.z, -f.z, 0), (0, 0, 0, 1)))
        sc.render.filepath = os.path.join(SKYD, f"sky_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("[sky]", name)
    man["sky"] = {k: f"sky/sky_{k}.png" for k in faces}


if __name__ == "__main__":
    sc = BV.build()
    sc.cycles.use_denoising = False
    sc.render.bake.use_selected_to_active = False
    mpath = os.path.join(EXP, "props.json")
    man = json.load(open(mpath)) if os.path.exists(mpath) else {}
    for key, fn in (("castle", ex_castle), ("hamlet", ex_hamlet), ("cliffs", ex_cliffs),
                    ("lanterns", ex_lanterns), ("place", ex_place), ("sky", ex_sky)):
        if key in WHAT:
            fn(man)
            json.dump(man, open(mpath, "w"), indent=1)
            print("[props] done", key)
    print("[props] manifest", mpath)
