# bake_export.py - turn the Blender valley into Roblox-ready GLBs (realism lane: unique Cycles-baked maps per chunk).
#   DF3_NOFOG=1 blender -b --factory-startup --python-exit-code 1 -P bake_export.py -- <out_dir> [terrain|props|all] [chunk-filter]
# Writes <out>/export/*.glb + manifest.json (bbox of every GLB, pine / rock placements) for the Studio import.
# Axes: 1 Blender unit = 1 stud; glTF export is Y-up so Roblox (x, y, z) = Blender (x, z, -y).
import bpy, bmesh, math, os, sys, json, random
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("DF3_NOFOG", "1")
import valley_core as V
import build_valley as BV
import trees as TR

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else os.path.join(HERE, "out")
WHAT = argv[1] if len(argv) > 1 else "all"
ONLY = argv[2] if len(argv) > 2 else None
EXP = os.path.join(OUT, "export")
TEXD = os.path.join(EXP, "tex")
os.makedirs(TEXD, exist_ok=True)

HERO_CH = 160.0  # studs per hero chunk (1024 maps -> 6.4 px / stud)
HERO_SP = 4.0  # hero chunk grid spacing (UV corner limit: keep grids under ~56 x 56)
FAR_CH = (600.0, 650.0)
FAR_SP = 12.0
RES = int(os.environ.get("DF3_BAKE_RES", "1024"))
PER_GLB = int(os.environ.get("DF3_PER_GLB", "8"))


# ------------------------------------------------------------------ helpers
def only_visible(objs):
    keep = set(o.name for o in objs)
    for o in bpy.context.scene.objects:
        o.hide_render = o.name not in keep
        o.select_set(False)


def new_image(name, noncolor):
    im = bpy.data.images.new(name, RES, RES, alpha=False, float_buffer=False)
    if noncolor:
        im.colorspace_settings.name = "Non-Color"
    return im


def bake_into(ob, mat, img, kind, samples):
    nt = mat.node_tree
    node = nt.nodes.get("BakeTarget") or nt.nodes.new("ShaderNodeTexImage")
    node.name = "BakeTarget"
    node.image = img
    nt.nodes.active = node
    for n in nt.nodes:
        n.select = n == node
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    sc = bpy.context.scene
    sc.cycles.samples = samples
    kw = dict(type=kind, margin=6, use_clear=True)
    if kind == "DIFFUSE":
        kw["pass_filter"] = {"COLOR"}
    if kind == "NORMAL":
        kw["normal_space"] = "TANGENT"
    bpy.ops.object.bake(**kw)
    ob.select_set(False)


def px(img):
    a = np.empty(RES * RES * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(RES, RES, 4)


def save_png(img, path, arr=None):
    if arr is not None:
        img.pixels.foreach_set(arr.astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()


def export_material(name, color_png, rough_png, normal_png, alpha=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bs.outputs[0], out.inputs["Surface"])
    c = nt.nodes.new("ShaderNodeTexImage")
    c.image = bpy.data.images.load(color_png, check_existing=True)
    nt.links.new(c.outputs["Color"], bs.inputs["Base Color"])
    if alpha:
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = 0.5
        nt.links.new(c.outputs["Alpha"], gt.inputs[0])
        nt.links.new(gt.outputs[0], bs.inputs["Alpha"])
    if rough_png:
        r = nt.nodes.new("ShaderNodeTexImage")
        r.image = bpy.data.images.load(rough_png, check_existing=True)
        r.image.colorspace_settings.name = "Non-Color"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(r.outputs["Color"], sep.inputs[0])
        nt.links.new(sep.outputs[0], bs.inputs["Roughness"])
    else:
        bs.inputs["Roughness"].default_value = 0.85
    bs.inputs["Metallic"].default_value = 0.0
    if normal_png:
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(normal_png, check_existing=True)
        n.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], bs.inputs["Normal"])
    return m


def export_glb(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_render = False
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format="GLB", export_yup=True,
                              export_apply=True, export_image_format="JPEG", export_jpeg_quality=90,
                              export_materials="EXPORT", export_cameras=False, export_lights=False)
    mins = np.array([1e9] * 3); maxs = np.array([-1e9] * 3)
    for o in objs:
        co = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        mins = np.minimum(mins, co.min(0)); maxs = np.maximum(maxs, co.max(0))
    # Roblox bbox: (x, z, -y) of Blender
    rmin = [float(mins[0]), float(mins[2]), float(-maxs[1])]
    rmax = [float(maxs[0]), float(maxs[2]), float(-mins[1])]
    tris = int(sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs))
    print(f"[export] {os.path.basename(path)}: {len(objs)} meshes, {tris} tris, {os.path.getsize(path) / 1e6:.1f} MB")
    return {"file": os.path.basename(path), "min": rmin, "max": rmax, "meshes": [o.name for o in objs], "tris": tris}


# ------------------------------------------------------------------ terrain chunks
def chunk_list():
    x0, x1, z0, z1 = BV.HERO
    out = []
    nx, nz = int(round((x1 - x0) / HERO_CH)), int(round((z1 - z0) / HERO_CH))
    for j in range(nz):
        for i in range(nx):
            out.append(("H", i, j, x0 + i * HERO_CH, x0 + (i + 1) * HERO_CH, z0 + j * HERO_CH, z0 + (j + 1) * HERO_CH, HERO_SP))
    fx0, fx1, fz0, fz1 = BV.FAR
    cw, chh = FAR_CH
    nx, nz = int(round((fx1 - fx0) / cw)), int(round((fz1 - fz0) / chh))
    for j in range(nz):
        for i in range(nx):
            cx0, cx1, cz0, cz1 = fx0 + i * cw, fx0 + (i + 1) * cw, fz0 + j * chh, fz0 + (j + 1) * chh
            if cx0 >= x0 and cx1 <= x1 and cz0 >= z0 and cz1 <= z1:
                continue  # fully under the hero area
            out.append(("F", i, j, cx0, cx1, cz0, cz1, FAR_SP))
    return out


def chunk_mesh(tag, i, j, cx0, cx1, cz0, cz1, sp, mat):
    X, Z = V.grid(cx0, cx1, cz0, cz1, sp)
    detail = tag == "H"
    H = V.height(X, Z, detail=detail)
    if tag == "F":
        x0, x1, z0, z1 = BV.HERO
        inset = np.minimum.reduce([X - x0, x1 - X, Z - z0, z1 - Z])
        # sink the coarse far grid well under the hero area (6 studs let it poke through the hero ground on steep slopes)
        H = H - np.clip(inset / 16.0, 0, 1) * 60.0
    U = (X - cx0) / (cx1 - cx0)
    W = 1.0 - (Z - cz0) / (cz1 - cz0)
    ob = BV.grid_mesh(f"T{tag}_{i}_{j}", X, Z, H, [mat], BV.mask_attrs(X, Z, H, sp), uv=(U, W))
    return ob


def bake_terrain(tmat):
    manifest = []
    chunks = chunk_list()
    if ONLY:
        chunks = [c for c in chunks if f"{c[0]}_{c[1]}_{c[2]}".startswith(ONLY)]
    done = []
    for c in chunks:
        tag, i, j = c[0], c[1], c[2]
        ob = chunk_mesh(*c, tmat)
        only_visible([ob])
        key = f"T{tag}_{i}_{j}"
        alb = new_image(key + "_alb", False)
        bake_into(ob, tmat, alb, "DIFFUSE", 4)
        ao = new_image(key + "_ao", True)
        bake_into(ob, tmat, ao, "AO", 48)
        a = px(alb); o = px(ao)
        a[..., :3] = a[..., :3] * (0.45 + 0.55 * o[..., :3])
        cp = os.path.join(TEXD, key + "_C.png"); save_png(alb, cp, a)
        nrm = new_image(key + "_nrm", True)
        bake_into(ob, tmat, nrm, "NORMAL", 4)
        npth = os.path.join(TEXD, key + "_N.png"); save_png(nrm, npth)
        rg = new_image(key + "_rgh", True)
        bake_into(ob, tmat, rg, "ROUGHNESS", 4)
        rp = os.path.join(TEXD, key + "_R.png"); save_png(rg, rp)
        ob.data.materials.clear()
        ob.data.materials.append(export_material(key, cp, rp, npth))
        done.append(ob)
        print(f"[bake] {key} ok")
    # group into GLBs
    for g in range(0, len(done), PER_GLB):
        grp = done[g:g + PER_GLB]
        pre = f"terrain_{ONLY}_" if ONLY else "terrain_"  # a filtered rebake must not overwrite the other GLBs
        manifest.append(export_glb(grp, os.path.join(EXP, f"{pre}{g // PER_GLB:02d}.glb")))
    return manifest


# ------------------------------------------------------------------ pines
def needle_texture(path, size=512, seed=3):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size] / (size - 1.0)
    u, v = x, y
    vc = np.abs(v - 0.5)
    nz = V.Noise(seed)
    rag = (nz(u * 9 * 6, v * 9 * 6) * 0.07)
    env = (1 - u ** 1.6) * 0.5 + rag
    inside = vc < env
    s = u * 46 + vc * 22
    stripe = np.abs(np.mod(s, 1.0) - 0.5)
    needles = stripe < 0.23
    twig = vc < 0.035
    alpha = (inside & (needles | twig)).astype(np.float32)
    var = (nz(u * 7, v * 7) * 0.5 + 0.5)
    dark = np.array([0.020, 0.042, 0.022]); light = np.array([0.060, 0.100, 0.045])
    col = dark + (light - dark) * var[..., None]
    old = np.clip((0.12 - vc) / 0.12, 0, 1)[..., None] * 0.45
    col = col * (1 - old) + np.array([0.06, 0.045, 0.025]) * old
    col = np.where(twig[..., None], np.array([0.07, 0.045, 0.03]), col)
    srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(col, 1 / 2.4) - 0.055)
    img = np.dstack([srgb, alpha])
    im = bpy.data.images.new("needles", size, size, alpha=True)
    im.colorspace_settings.name = "sRGB"
    im.pixels.foreach_set(img.astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    return path


def bark_texture(path):
    import shutil
    src = os.path.join(BV.TEX, "pine_bark", "Diffuse.jpg")
    shutil.copy(src, path)
    return path


def export_pines(manifest_extra):
    ndl_png = needle_texture(os.path.join(TEXD, "pine_needles.png"))
    bark_png = bark_texture(os.path.join(TEXD, "pine_bark.jpg"))
    bark_rough = os.path.join(BV.TEX, "pine_bark", "Rough.jpg")
    bark_nrm = os.path.join(BV.TEX, "pine_bark", "nor_gl.jpg")
    mb = export_material("PineBark", bark_png, bark_rough, bark_nrm)
    mn = export_material("PineNeedles", ndl_png, None, None, alpha=True)
    objs = []
    H = 60.0  # export height; Studio scales each clone by s / 60
    for k in range(6):
        me = TR.pine_mesh(500 + k, mb, mn)  # same seeds as the render
        # trunk UVs: around x along, height y; bark repeats every 3 studs at H = 60
        bm = bmesh.new(); bm.from_mesh(me)
        uvl = bm.loops.layers.uv.active
        for f in bm.faces:
            if f.material_index == 0:
                for lp in f.loops:
                    p = lp.vert.co
                    a = math.atan2(p.y, p.x) / (2 * math.pi) + 0.5
                    lp[uvl].uv = (a * 2.0, p.z * H / 3.0)
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(f"Pine{k}", me)
        ob.scale = (H, H, H)
        ob.location = (k * 40.0, 0, 0)  # laid out in a row; Studio splits by name
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    m = export_glb(objs, os.path.join(EXP, "pines.glb"))
    m["export_height"] = H
    # placements (same scatter as the render)
    coll = bpy.data.collections.get("Pines")
    place = []
    if coll:
        for o in coll.objects:
            k = int(o.data.name.split("_")[1]) - 500
            x, y, z = o.location
            place.append([k, round(x, 1), round(z, 1), round(-y, 1), round(o.rotation_euler.z, 3), round(o.scale.z, 1)])
    manifest_extra["pines"] = place
    return m


def export_rocks(manifest_extra):
    coll = bpy.data.collections.get("Rocks")
    rmat = bpy.data.materials["Boulder"]
    meshes = sorted({o.data for o in coll.objects}, key=lambda m: m.name)
    objs = []
    S = 6.0
    for k, me in enumerate(meshes):
        ob = bpy.data.objects.new(f"Rock{k}", me.copy())
        ob.data.name = f"RockMesh{k}"
        bpy.context.scene.collection.objects.link(ob)
        ob.scale = (S, S, S)
        ob.location = (0, 0, -500 - k * 30)
        # decimate to ~2k tris, unwrap
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.scene.objects:
            o.select_set(o == ob)
        dec = ob.modifiers.new("dec", "DECIMATE"); dec.ratio = 0.1
        bpy.ops.object.modifier_apply(modifier="dec")
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.01)
        bpy.ops.object.mode_set(mode="OBJECT")
        only_visible([ob])
        key = f"Rock{k}"
        alb = new_image(key + "_alb", False); bake_into(ob, rmat, alb, "DIFFUSE", 4)
        ao = new_image(key + "_ao", True); bake_into(ob, rmat, ao, "AO", 48)
        a = px(alb); o = px(ao); a[..., :3] *= (0.4 + 0.6 * o[..., :3])
        cp = os.path.join(TEXD, key + "_C.png"); save_png(alb, cp, a)
        nrm = new_image(key + "_nrm", True); bake_into(ob, rmat, nrm, "NORMAL", 4)
        npth = os.path.join(TEXD, key + "_N.png"); save_png(nrm, npth)
        rg = new_image(key + "_rgh", True); bake_into(ob, rmat, rg, "ROUGHNESS", 4)
        rp = os.path.join(TEXD, key + "_R.png"); save_png(rg, rp)
        ob.data.materials.clear()
        ob.data.materials.append(export_material(key, cp, rp, npth))
        ob.location = (k * 20.0, 0, 0)
        objs.append(ob)
    m = export_glb(objs, os.path.join(EXP, "rocks.glb"))
    m["export_scale"] = S
    names = [me.name for me in meshes]
    place = []
    for o in coll.objects:
        k = names.index(o.data.name)
        x, y, z = o.location
        e = o.rotation_euler
        place.append([k, round(x, 2), round(z, 2), round(-y, 2), round(e.x, 3), round(e.y, 3), round(e.z, 3), round(o.scale.z, 2)])
    manifest_extra["rocks"] = place
    return m


def falls_texture(path, w=256, h=1024):
    y, x = np.mgrid[0:h, 0:w] / np.array([h - 1.0, w - 1.0])[:, None, None]
    nz = V.Noise(21)
    streak = nz(x * 40, y * 3) * 0.6 + nz(x * 90, y * 7) * 0.4
    a = np.clip((streak + 0.15) * 2.2, 0, 1)
    col = np.dstack([0.82 + 0 * a, 0.88 + 0 * a, 0.95 + 0 * a, 0.35 + 0.6 * a])
    im = bpy.data.images.new("falls", w, h, alpha=True)
    im.pixels.foreach_set(col.astype(np.float32).ravel())
    im.filepath_raw = path; im.file_format = "PNG"; im.save()
    return path


def export_water():
    river = bpy.data.objects["River"]
    falls = bpy.data.objects["Falls"]
    rm = bpy.data.materials.new("RiverWater"); rm.use_nodes = True
    river.data.materials.clear(); river.data.materials.append(rm)
    # falls: UV u across, v down
    me = falls.data
    lay = me.uv_layers.new(name="UVMap")
    nverts = len(me.vertices)
    co = np.array([v.co for v in me.vertices])
    ncol = 40
    nrow = nverts // ncol
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            r, c = divmod(vi, ncol)
            lay.data[li].uv = (c / (ncol - 1), 1 - r / (nrow - 1))
    fp = falls_texture(os.path.join(TEXD, "falls.png"))
    falls.data.materials.clear(); falls.data.materials.append(export_material("FallsWater", fp, None, None, alpha=True))
    # Roblox caps a MeshPart at 2048 studs and then shrinks the WHOLE import to fit: cut the 3600-stud river into sections
    pieces = []
    xs = [v.co.x for v in river.data.vertices]
    lo, hi = min(xs), max(xs)
    n = 3
    for i in range(n):
        a, b = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
        bm = bmesh.new(); bm.from_mesh(river.data)
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=(a, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(b, 0, 0), plane_no=(1, 0, 0), clear_outer=True)
        me2 = bpy.data.meshes.new(f"River{i}"); bm.to_mesh(me2); bm.free()
        ob = bpy.data.objects.new(f"River{i}", me2)
        ob.matrix_world = river.matrix_world
        me2.materials.append(rm)
        bpy.context.scene.collection.objects.link(ob)
        pieces.append(ob)
    return export_glb(pieces + [falls], os.path.join(EXP, "water.glb"))


if __name__ == "__main__":
    sc = BV.build()
    sc.cycles.use_denoising = False
    sc.render.bake.use_selected_to_active = False
    mpath = os.path.join(EXP, "manifest.json")
    man = json.load(open(mpath)) if os.path.exists(mpath) else {}
    if WHAT in ("terrain", "all"):
        new = bake_terrain(bpy.data.materials["Terrain"])
        if ONLY:  # keep the GLBs whose chunks were not rebaked
            keep = [e for e in man.get("terrain", []) if not all(n.startswith("T" + ONLY) for n in e["meshes"])]
            new = keep + new
        man["terrain"] = new
    if WHAT in ("props", "all"):
        extra = {}
        man["pines_glb"] = export_pines(extra)
        man["rocks_glb"] = export_rocks(extra)
        man["water_glb"] = export_water()
        man.update(extra)
    if WHAT == "water":
        man["water_glb"] = export_water()
    json.dump(man, open(mpath, "w"))
    print("[export] manifest", mpath)
