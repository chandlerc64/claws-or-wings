# hood_shadow.py - a near-black cowl-interior insert for the Wizard and Rogue hoods, so the hood opening reads as
# darkness instead of the player's Roblox face (the classic smiley) and pale head skin.
#
#   blender -b --factory-startup --python-exit-code 1 -P hood_shadow.py -- build [Wizard Rogue]
#       -> export/<Set>/<Set>_Head_2.glb (+ textures/T_<Set>_Head_2_{BC,N,R,M}.png), entry in export/<Set>/parts.json
#   blender -b --factory-startup --python-exit-code 1 -P hood_shadow.py -- preview
#       -> renders/HoodShadow_preview.png (front + 3/4, before/after, night palette) and renders/hood_shadow_check.json
#
# How the insert is shaped: the blocky head box is sampled on its front, left, right and bottom faces. A cell gets
# covered when, from any of a fan of viewing directions (yaw up to 65 deg, pitch -20..35 deg), a ray leaving that bit of
# skin escapes past the hood (Set_Head_1) and the hood drape (Set_UpperTorso_1) - i.e. when a player could see skin
# there. Covered cells (plus a 1-cell margin where the hood leaves room) become a thin panel just off the skin, so it
# sits recessed inside the hood. Where the hood presses close to the face the panel gap shrinks to stay behind the
# hood. Matte, near-black, cold-violet lining with a faint fold pattern; no glow, no eyes (dark fantasy, not Halloween).
#
# Frame: like every blocky export, the GLB is in the Head's own space in Roblox axes (origin = head centre, +X avatar
# right, +Y up, -Z forward). Built in the frame Blender's glTF importer gives those files (x, -z, y), so the export
# round-trips exactly onto Set_Head_1.glb. Weld to Head with the same offset rule as the other pieces.
import os, sys, json, math
import bpy, bmesh
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STAGE = (ARGS + ["build"])[0]
SETS = [a for a in ARGS[1:] if a in ("Wizard", "Rogue")] or ["Wizard", "Rogue"]
REF = os.path.join(HERE, "..", "..", "avatar_fit", "reference", "r15_blocky_official.json")
BODY = {p["name"]: p for p in json.load(open(REF))["parts"]}
HX, HY, HZ = (s / 2 for s in (BODY["Head"]["size"][0], BODY["Head"]["size"][2], BODY["Head"]["size"][1]))  # blender x, y(depth), z
CELL = 0.046          # panel grid (studs)
GAP = 0.012           # panel height off the skin where the hood leaves room
TEX = 512
NIGHT = (20 / 255, 16 / 255, 30 / 255)


def bl(p):
    """Roblox (x, y, z) -> Blender (x, -z, y), the glTF importer's mapping."""
    return V((p[0], -p[2], p[1]))


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_glb(path, at=V((0, 0, 0))):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    for o in new:
        o.matrix_world = Matrix.Translation(at) @ o.matrix_world
    return new


def head_offset(part):
    """Blender translation of a body part's centre relative to the Head centre."""
    return bl(BODY[part]["pos"]) - bl(BODY["Head"]["pos"])


def occluders(set_name):
    d = os.path.join(HERE, "export", set_name)
    obs = import_glb(os.path.join(d, f"{set_name}_Head_1.glb"))
    for f in sorted(os.listdir(d)):
        if f.startswith(f"{set_name}_UpperTorso_") and f.endswith(".glb"):
            obs += import_glb(os.path.join(d, f), head_offset("UpperTorso"))
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for o in obs:
        m = o.evaluated_get(dg).to_mesh()
        m2 = m.copy(); m2.transform(o.matrix_world)
        bm.from_mesh(m2)
        bpy.data.meshes.remove(m2)
        o.evaluated_get(dg).to_mesh_clear()
    return obs, BVHTree.FromBMesh(bm)


# the head box faces the insert may need: (name, origin corner fn, axis u, axis v, outward normal)
FACES = {
    "front": (V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1)), (HX, HZ), HY),
    "right": (V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), (HY, HZ), HX),
    "left": (V((-1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), (HY, HZ), HX),
    "bottom": (V((0, 0, -1)), V((1, 0, 0)), V((0, 1, 0)), (HX, HY), HZ),
}


def views():
    out = []
    for yaw in range(-70, 71, 10):
        for pitch in (-25, -12, 0, 12, 24, 36):
            y, p = math.radians(yaw), math.radians(pitch)
            out.append(V((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))))   # toward the camera
    return out


def visible_cells(bvh):
    """{face: bool grid} - True where skin on that face can be seen from some view."""
    vis, clear_gap = {}, {}
    vs = views()
    for name, (n, u, v, (hu, hv), off) in FACES.items():
        nu, nv = max(2, round(2 * hu / CELL)), max(2, round(2 * hv / CELL))
        g = np.zeros((nv, nu), bool)
        gap = np.full((nv, nu), 9.0)
        for i in range(nv):
            for j in range(nu):
                p = n * off + u * (-hu + (j + 0.5) * 2 * hu / nu) + v * (-hv + (i + 0.5) * 2 * hv / nv)
                o = p + n * 0.0015
                h = bvh.ray_cast(o, n, 3.0)
                if h[0] is not None:
                    gap[i, j] = h[3]
                # the centre and four inset corners of the cell, so slivers at the opening's edge are caught
                du, dv = u * (0.45 * 2 * hu / nu), v * (0.45 * 2 * hv / nv)
                for q in (o, o + du + dv, o + du - dv, o - du + dv, o - du - dv):
                    for d in vs:
                        if d.dot(n) <= 0.05:
                            continue
                        if bvh.ray_cast(q, d, 6.0)[0] is None:
                            g[i, j] = True
                            break
                    if g[i, j]:
                        break
        vis[name], clear_gap[name] = g, gap
    return vis, clear_gap


def dilate(g, gap, need=0.004):
    out = g.copy()
    nv, nu = g.shape
    for i in range(nv):
        for j in range(nu):
            if g[i, j]:
                continue
            nb = g[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any()
            if nb and gap[i, j] >= need:
                out[i, j] = True
    return out


def build_insert(set_name, bvh):
    vis, gaps = visible_cells(bvh)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    stats = {}
    # atlas: front in the left 56%, left / right / bottom in strips
    atlas = {"front": (0.0, 0.0, 0.56, 1.0), "left": (0.58, 0.0, 0.78, 1.0), "right": (0.80, 0.0, 1.0, 1.0),
             "bottom": (0.58, 0.0, 0.58, 0.0)}
    bottom_used = vis["bottom"].any()
    if bottom_used:
        atlas["left"] = (0.58, 0.36, 0.78, 1.0)
        atlas["right"] = (0.80, 0.36, 1.0, 1.0)
        atlas["bottom"] = (0.58, 0.0, 1.0, 0.34)
    for name, (n, u, v, (hu, hv), off) in FACES.items():
        g = dilate(vis[name], gaps[name])
        stats[name] = int(vis[name].sum())
        if not g.any():
            continue
        nv, nu = g.shape
        a0u, a0v, a1u, a1v = atlas[name]
        vert = {}

        def corner(i, j):
            if (i, j) in vert:
                return vert[(i, j)]
            # the panel sits GAP off the skin, but never closer than ~40% of the hood's own gap, so it stays behind it
            ii, jj = min(i, nv - 1), min(j, nu - 1)
            local = [gaps[name][a, b] for a in (max(0, ii - 1), ii) for b in (max(0, jj - 1), jj)]
            h = max(0.005, min(GAP, 0.45 * min(local)))
            # edges of the face: run past the box edge by the gap so neighbouring face panels overlap at the corner
            su = -hu - (h if j == 0 else 0) + j * 2 * hu / nu + (h if j == nu else 0)
            sv = -hv - (h if i == 0 else 0) + i * 2 * hv / nv + (h if i == nv else 0)
            p = n * (off + h) + u * su + v * sv
            vert[(i, j)] = (bm.verts.new(p), (a0u + (a1u - a0u) * j / nu, a0v + (a1v - a0v) * i / nv))
            return vert[(i, j)]

        for i in range(nv):
            for j in range(nu):
                if not g[i, j]:
                    continue
                cs = [corner(i, j), corner(i, j + 1), corner(i + 1, j + 1), corner(i + 1, j)]
                f = bm.faces.new([c[0] for c in cs])
                for loop, c in zip(f.loops, cs):
                    loop[uv_layer].uv = c[1]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # make every face point away from the head centre (outward), so single-sided rendering shows it
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median()) < 0:
            f.normal_flip()
    me = bpy.data.meshes.new(f"{set_name}_Head_2")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f"{set_name}_Head_2", me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = False
    return ob, stats, atlas


def noise(h, w, cells, octaves, seed):
    """Fractal value noise 0..1 with numpy only (bilinear upsampling of random grids)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w)); amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = cells * 2 ** o
        g = rng.random((c + 1, c + 1))
        ys = np.linspace(0, c, h); xs = np.linspace(0, c, w)
        y0 = np.floor(ys).astype(int).clip(0, c - 1); x0 = np.floor(xs).astype(int).clip(0, c - 1)
        fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
        fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
        a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; cc = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
        out += amp * (a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + cc * (1 - fx) * fy + d * fx * fy)
        tot += amp; amp *= 0.5
    return out / tot


def make_maps(set_name, out_dir, atlas):
    """BC / R / M / N for the lining. Dark cold violet-brown, a touch lighter at the panel rims (where the hood lip
    would catch a little light) and darkest in the middle of the face, with soft vertical folds."""
    os.makedirs(out_dir, exist_ok=True)
    t = TEX
    vv, uu = np.mgrid[0:t, 0:t] / (t - 1)          # image rows go top->bottom; UV v = 1 - row
    vv = 1 - vv
    base = np.array((0.011, 0.009, 0.013)) if set_name == "Wizard" else np.array((0.012, 0.0095, 0.009))
    shade = np.ones((t, t))
    for name, (a0u, a0v, a1u, a1v) in atlas.items():
        if a1u <= a0u or a1v <= a0v:
            continue
        m = (uu >= a0u) & (uu <= a1u) & (vv >= a0v) & (vv <= a1v)
        lu = (uu - a0u) / (a1u - a0u); lv = (vv - a0v) / (a1v - a0v)
        if name == "front":
            r = np.sqrt(((lu - 0.5) / 0.5) ** 2 + ((lv - 0.62) / 0.62) ** 2)
            s = 0.32 + 0.75 * np.clip(r, 0, 1) ** 2.5      # near-black deep in the cowl, a little lift toward the lip
        elif name in ("left", "right"):
            front_edge = lu if name == "right" else lu
            s = 0.45 + 0.55 * np.clip(front_edge, 0, 1) ** 2
        else:
            s = np.full_like(lu, 0.4)
        shade = np.where(m, s, shade)
    folds = noise(t, t, 3, 3, 7)
    vert_folds = 0.5 + 0.5 * np.sin(uu * 2 * math.pi * 9 + folds * 5)  # soft vertical cloth folds
    grain = noise(t, t, 24, 3, 11)
    shade = shade * (0.85 + 0.2 * vert_folds) * (0.9 + 0.2 * grain)
    bc = np.clip(base[None, None, :] * shade[:, :, None], 0, 1)
    # roughness high (cloth), a little lower in the fold valleys; metal 0
    rough = np.clip(0.94 + 0.06 * grain - 0.03 * (1 - vert_folds), 0, 1)
    # normal from the fold height field (OpenGL convention, what Roblox reads)
    hgt = 0.6 * vert_folds + 0.4 * folds + 0.25 * grain
    dy, dx = np.gradient(hgt)
    k = 3.0
    nx, ny, nz = -dx * k, dy * k, np.ones_like(hgt)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nrm = np.dstack([nx / ln, ny / ln, nz / ln]) * 0.5 + 0.5
    paths = {}

    def save(key, arr, data):
        img = bpy.data.images.new(f"T_{set_name}_Head_2_{key}", t, t, alpha=False, is_data=data)
        img.colorspace_settings.name = "Non-Color" if data else "sRGB"
        if arr.ndim == 2:
            arr = np.dstack([arr, arr, arr])
        if not data:
            arr = np.where(arr <= 0.0031308, arr * 12.92, 1.055 * np.power(arr, 1 / 2.4) - 0.055)  # linear -> sRGB
        rgba = np.dstack([arr, np.ones((t, t))])[::-1].astype(np.float32)   # Blender pixels start bottom-left
        img.pixels.foreach_set(rgba.ravel())
        path = os.path.join(out_dir, f"T_{set_name}_Head_2_{key}.png")
        img.filepath_raw, img.file_format = path, "PNG"
        img.save()
        paths[key] = path
        return img

    save("BC", bc, False)
    save("R", rough, True)
    save("M", np.zeros((t, t)), True)
    save("N", nrm, True)
    return paths


def game_material(ob, name, paths):
    mat = bpy.data.materials.new("M_" + name)
    mat.use_nodes = True
    nt = mat.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for key, sock in (("BC", "Base Color"), ("R", "Roughness"), ("M", "Metallic")):
        img = bpy.data.images.load(paths[key], check_existing=True)
        if key != "BC":
            img.colorspace_settings.name = "Non-Color"
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img
        nt.links.new(tx.outputs["Color"], p.inputs[sock])
    img = bpy.data.images.load(paths["N"], check_existing=True)
    img.colorspace_settings.name = "Non-Color"
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tx.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    ob.data.materials.clear()
    ob.data.materials.append(mat)


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def build(set_name):
    clear()
    obs, bvh = occluders(set_name)
    ins, stats, atlas = build_insert(set_name, bvh)
    out_dir = os.path.join(HERE, "export", set_name)
    name = f"{set_name}_Head_2"
    paths = make_maps(set_name, os.path.join(out_dir, "textures"), atlas)
    game_material(ins, name, paths)
    for o in obs:
        bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="DESELECT")
    ins.select_set(True)
    bpy.context.view_layer.objects.active = ins
    glb = os.path.join(out_dir, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_format="GLB", export_yup=True,
                              export_apply=True, export_image_format="AUTO", export_materials="EXPORT")
    # bbox in Roblox axes (the same c / s the uploader records): blender (x, y, z) -> roblox (x, z, -y)
    ws = [ins.matrix_world @ v.co for v in ins.data.vertices]
    rx = [w.x for w in ws]; ry = [w.z for w in ws]; rz = [-w.y for w in ws]
    c = [round((max(a) + min(a)) / 2, 4) for a in (rx, ry, rz)]
    s = [round(max(a) - min(a), 4) for a in (rx, ry, rz)]
    pj = os.path.join(out_dir, "parts.json")
    meta = json.load(open(pj))
    meta["meshes"][name] = {"part": "Head", "tris": tris(ins), "pieces": [f"{'WZ' if set_name == 'Wizard' else 'RG'}_HoodShadow"],
                            "maps": {k: os.path.relpath(v, out_dir).replace("\\", "/") for k, v in paths.items()},
                            "c": c, "s": s,
                            "note": "hood-shadow insert (hood_shadow.py): near-black cowl lining over the skin the hood "
                                    "opening shows; weld to Head like Head_1"}
    with open(pj, "w") as fh:
        json.dump(meta, fh, indent=1)
    print("@@", name, "tris", tris(ins), "visible skin cells per face", stats, "c", c, "s", s)
    return tris(ins), stats


# ---------------------------------------------------------------- preview + skin test
def face_image():
    """The classic Roblox face on pale skin, for the head box's front (the thing the hood must hide)."""
    t = 256
    yy, xx = np.mgrid[0:t, 0:t] / (t - 1)
    skin = np.array((0.95, 0.82, 0.70))
    img = np.ones((t, t, 3)) * skin
    for ex in (0.38, 0.62):
        m = ((xx - ex) / 0.045) ** 2 + ((yy - 0.40) / 0.085) ** 2 < 1
        img[m] = 0.02
    r = np.sqrt((xx - 0.5) ** 2 + (yy - 0.50) ** 2)
    m = (np.abs(r - 0.2) < 0.018) & (yy > 0.56)
    img[m] = 0.02
    return img


def mat_rgb(name, rgb, rough=0.6, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    if emit is not None:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = 1.0
    return m


def body_boxes(skin_mat, face_mat):
    obs = []
    for name, p in BODY.items():
        if name == "HumanoidRootPart":
            continue
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.object
        o.name = "Body_" + name
        sx, sy, sz = p["size"]
        o.scale = (sx, sz, sy)
        o.location = bl(p["pos"]) - bl(BODY["Head"]["pos"])
        o.data.materials.append(skin_mat)
        if name == "Head":
            o.data.materials.append(face_mat)
            bpy.ops.object.transform_apply(scale=True)
            me = o.data
            uvl = me.uv_layers.active.data
            for poly in me.polygons:
                if poly.normal.y > 0.9:      # the front face: the face decal
                    poly.material_index = 1
                    for li in poly.loop_indices:
                        co = me.vertices[me.loops[li].vertex_index].co
                        uvl[li].uv = ((co.x / (2 * HX)) + 0.5, (co.z / (2 * HZ)) + 0.5)
        obs.append(o)
    return obs


def setup_scene():
    sc = bpy.context.scene
    try:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE"
    w = bpy.data.worlds.new("Night"); sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*[c ** 2.2 for c in NIGHT], 1)
    bg.inputs["Strength"].default_value = 1.0
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in type(sc.view_settings).bl_rna.properties["view_transform"].enum_items] else "Filmic"
    sc.view_settings.look = "None"
    sc.render.resolution_x, sc.render.resolution_y = 640, 720
    # DF3 night: violet key from above-front-left, teal moon rim from behind-right, a faint warm fill low
    for name, typ, loc, rot, col, e in (("Key", "AREA", (-3.0, 5.0, 4.5), None, (0.62, 0.48, 1.0), 900),
                                        ("Rim", "AREA", (3.5, -4.0, 3.0), None, (0.45, 0.85, 1.0), 700),
                                        ("Warm", "POINT", (1.8, 4.0, -1.5), None, (1.0, 0.55, 0.25), 120)):
        ld = bpy.data.lights.new(name, typ); ld.color = col; ld.energy = e
        if typ == "AREA":
            ld.size = 3.0
        o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (V((0, 0, 0)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("Cam"); cd.lens = 70
    cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam


def aim(cam, yaw, pitch, dist=6.5, look=V((0, 0, -0.35))):
    y, p = math.radians(yaw), math.radians(pitch)
    cam.location = look + V((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))) * dist
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()


SHOTS = (("front", 0, 5), ("3/4", 38, 8), ("3/4 left high", -38, 22), ("3/4 low", 30, -8))


def skin_count(sc, cam, skin_objs, others, hide, label=""):
    """Render each shot with skin pure magenta emission and everything else black; count magenta pixels."""
    saved = {}
    mag = mat_rgb("MaskSkin", (0, 0, 0), emit=(1, 0, 1))
    blk = mat_rgb("MaskBlack", (0, 0, 0), rough=1.0)
    for o in skin_objs + others:
        saved[o.name] = [s.material for s in o.material_slots]
        for s in o.material_slots:
            s.material = mag if o in skin_objs else blk
    lights = [o for o in sc.objects if o.type == "LIGHT"]
    for l in lights:
        l.hide_render = True
    w = sc.world.node_tree.nodes["Background"].inputs["Strength"]; ws = w.default_value; w.default_value = 0
    vt = sc.view_settings.view_transform; sc.view_settings.view_transform = "Standard"
    for o in hide:
        o.hide_render = True
    counts = {}
    for tag, yaw, pitch in SHOTS:
        aim(cam, yaw, pitch)
        sc.render.filepath = os.path.join(HERE, "renders", "_tmp", f"mask_{label}_{tag.replace('/', '').replace(' ', '_')}.png")
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(sc.render.filepath)
        px = np.array(img.pixels[:]).reshape(-1, 4)
        counts[tag] = int(((px[:, 0] > 0.5) & (px[:, 2] > 0.5) & (px[:, 1] < 0.3)).sum())
        bpy.data.images.remove(img)
    for o in hide:
        o.hide_render = False
    for o in skin_objs + others:
        for s, m in zip(o.material_slots, saved[o.name]):
            s.material = m
    for l in lights:
        l.hide_render = False
    w.default_value = ws
    sc.view_settings.view_transform = vt
    return counts


def preview():
    clear()
    sc, cam = setup_scene()
    skin = mat_rgb("Skin", (0.92, 0.78, 0.66), rough=0.5)
    fm = bpy.data.materials.new("Face"); fm.use_nodes = True
    fi = face_image()
    img = bpy.data.images.new("FaceImg", fi.shape[1], fi.shape[0], alpha=False)
    img.pixels.foreach_set(np.dstack([fi[::-1] ** 2.2, np.ones(fi.shape[:2])]).astype(np.float32).ravel())
    p = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    tx = fm.node_tree.nodes.new("ShaderNodeTexImage"); tx.image = img
    fm.node_tree.links.new(tx.outputs["Color"], p.inputs["Base Color"])
    body = body_boxes(skin, fm)
    head_box = next(o for o in body if o.name == "Body_Head")
    report, tiles = {}, []
    sets = {}
    x_shift = {"Wizard": -1.6, "Rogue": 1.6}
    for s in ("Wizard", "Rogue"):
        d = os.path.join(HERE, "export", s)
        parts = json.load(open(os.path.join(d, "parts.json")))["meshes"]
        obs = []
        for name, e in parts.items():
            f = os.path.join(d, name + ".glb")
            if os.path.isfile(f):
                for o in import_glb(f, head_offset(e["part"])):
                    o["src"] = name
                    obs.append(o)
        sets[s] = obs
    # render one set at a time (others hidden) so they share the same body boxes
    for s in ("Wizard", "Rogue"):
        other = [o for k, v in sets.items() if k != s for o in v]
        for o in other:
            o.hide_render = True
        ins = [o for o in sets[s] if o["src"].endswith("Head_2")]
        rest = [o for o in sets[s] if o not in ins]
        non_skin = rest + ins
        not_head = [o for o in body if o is not head_box]
        before = skin_count(sc, cam, [head_box], rest + not_head, hide=ins, label=s + "_before")
        after = skin_count(sc, cam, [head_box], non_skin + not_head, hide=[], label=s + "_after")
        report[s] = {"skin_px_before": before, "skin_px_after": after}
        for state, hide in (("before", ins), ("after", [])):
            for o in hide:
                o.hide_render = True
            for tag, yaw, pitch in SHOTS[:2]:
                aim(cam, yaw, pitch)
                path = os.path.join(HERE, "renders", "_tmp", f"{s}_{state}_{tag.replace('/', '')}.png")
                sc.render.filepath = path
                bpy.ops.render.render(write_still=True)
                tiles.append((s, state, tag, path))
            for o in hide:
                o.hide_render = False
        for o in other:
            o.hide_render = False
    with open(os.path.join(HERE, "renders", "hood_shadow_check.json"), "w") as fh:
        json.dump(report, fh, indent=1)
    with open(os.path.join(HERE, "renders", "_tmp", "tiles.json"), "w") as fh:
        json.dump(tiles, fh)
    print("@@ skin pixels", json.dumps(report))


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "renders", "_tmp"), exist_ok=True)
    if STAGE == "build":
        for s in SETS:
            build(s)
    elif STAGE == "preview":
        preview()
