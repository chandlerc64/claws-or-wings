# fit_blocky.py - move the souls-pass armour sets (../souls/ArmorSouls.blend, custom 5.8-stud body) onto the plain
# blocky R15 body every player now spawns on, as RIGID pieces: one mesh per piece per body part, no decimation.
#   blender -b ../souls/ArmorSouls.blend --factory-startup --python-exit-code 1 -P fit_blocky.py -- fit
#       -> ArmorBlocky.blend (collections Ironbound / Voidcrystal + BlockyBody), fit.json
#
# How a vertex moves: every piece rides one bone (multi-bone cloth is split per face by its dominant bone). For that
# bone, the custom body's surface is the convex hull of the body vertices it owns; the blocky surface is the matching
# part box with rounded corners. A vertex at distance r from the hull centre, whose ray from the centre leaves the hull
# at r_c, lands on the same ray from the box centre at r_b(ray) + (r - r_c) * OFFSET. So every flute, bevel, rivet and
# dent keeps its height above the body, while the armour wraps the box instead of a round limb.
import os, sys, json, math
import bpy, bmesh
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "..", "..", "avatar_fit", "reference", "r15_blocky_official.json")
OUT_BLEND = os.path.join(HERE, "ArmorBlocky.blend")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STAGE = (ARGS + [""])[0]

SETS = ("Ironbound", "Voidcrystal")
CORNER = 0.10      # rounding of the blocky part boxes the armour wraps (studs)
SKIN = 0.015       # gap between the body box and the innermost layer (studs)
OFFSET = 1.0       # how much of a piece's height above the old body it keeps
# The custom body's head/hands/feet differ most in shape from the blocky parts; pieces on them keep a little less height.
OFFSET_PART = {"Head": 0.9, "LeftHand": 0.8, "RightHand": 0.8, "LeftFoot": 0.85, "RightFoot": 0.85}
# Armour pass 3 (ARMOR_CRITIQUE Ironbound 1-3), Ironbound only (Voidcrystal keeps its accepted fit):
# - KEEP: how much of the souls piece's own curvature survives. Without it every vertex lands on the part box, so the
#   bascinet became a cube and the breastplate a flat slab. The ray length becomes lerp(r_box, r_hull * s, keep),
#   never below r_box (nothing sinks into the body); s scales the souls hull to the box (median r_box / r_hull).
# - CORNER: a rounder box to wrap (the helm and chest lose the hard cube edges).
# - OFFSET_PIECE: pauldrons keep 1.6x their height above the arm, so they stand off the arm box (a real shoulder).
KEEP_SET = "Ironbound"
KEEP_PART = {"Head": 0.6, "UpperTorso": 0.35}
CORNER_PART = {"Head": 0.20, "UpperTorso": 0.15}
OFFSET_PIECE = {"IB_PauldronL": 1.6, "IB_PauldronR": 1.6}


def rbx_to_bl(v):
    """Roblox (x right, y up, -z forward) -> Blender (avatar left = +X, faces -Y, Z up)."""
    return V((-v[0], v[2], v[1]))


def load_blocky():
    ref = json.load(open(REF))
    parts = {}
    for p in ref["parts"]:
        if p["name"] == "HumanoidRootPart":
            continue
        c = rbx_to_bl(p["pos"])
        s = p["size"]
        parts[p["name"]] = {"c": c, "h": np.array([s[0] / 2, s[2] / 2, s[1] / 2])}  # half extents in Blender axes
    return parts


def ray_box(h, n, corner=CORNER):
    """distance from the box centre along unit dir n to the rounded box surface (half extents h)."""
    # grow the rounded box until it contains the real box's sharp corners (3D corner: rho * (1 - 1/sqrt 3)) plus a
    # skin gap, or the body's corners poke through the armour (first render: tan edges on every arm and the torso)
    h = h + corner * (1 - 1 / math.sqrt(3)) + SKIN
    lo, hi = 0.0, float(np.linalg.norm(h)) + 1.0
    hh = h - corner
    for _ in range(40):
        t = 0.5 * (lo + hi)
        q = np.abs(n * t) - hh
        sd = np.linalg.norm(np.maximum(q, 0)) + min(q.max(), 0.0) - corner
        lo, hi = (t, hi) if sd < 0 else (lo, t)
    return 0.5 * (lo + hi)


def body_hulls(body):
    """per bone: (centre, BVH of the convex hull of the body vertices that bone owns most)."""
    me = body.data
    mw = body.matrix_world
    names = [g.name for g in body.vertex_groups]
    owner = {}
    for v in me.vertices:
        if not v.groups:
            continue
        g = max(v.groups, key=lambda e: e.weight)
        owner.setdefault(names[g.group], []).append(mw @ v.co)
    hulls = {}
    for bone, pts in owner.items():
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        res = bmesh.ops.convex_hull(bm, input=bm.verts)
        for e in res["geom_interior"] + res["geom_unused"]:
            if isinstance(e, bmesh.types.BMVert) and e.is_valid:
                bm.verts.remove(e)
        bm.verts.ensure_lookup_table()
        c = sum((v.co for v in bm.verts), V()) / len(bm.verts)
        hulls[bone] = (c, BVHTree.FromBMesh(bm))
        bm.free()
    return hulls


def ray_hull(hull, n):
    c, bvh = hull
    hit = bvh.ray_cast(c, V(n), 50.0)
    return hit[3] if hit[0] is not None else None


def dominant_bone_per_vertex(ob):
    names = [g.name for g in ob.vertex_groups]
    out = []
    for v in ob.data.vertices:
        g = max(v.groups, key=lambda e: e.weight) if v.groups else None
        out.append(names[g.group] if g else None)
    return out


def split_by_bone(ob):
    """one mesh per dominant bone (by face: the bone most of its vertices follow)."""
    vb = dominant_bone_per_vertex(ob)
    by = {}
    for f in ob.data.polygons:
        votes = {}
        for vi in f.vertices:
            votes[vb[vi]] = votes.get(vb[vi], 0) + 1
        by.setdefault(max(votes, key=votes.get), []).append(f.index)
    if len(by) == 1:
        return {next(iter(by)): ob}
    pieces = {}
    for bone, faces in by.items():
        c = ob.copy()
        c.data = ob.data.copy()
        for coll in ob.users_collection:
            coll.objects.link(c)
        bm = bmesh.new()
        bm.from_mesh(c.data)
        keep = set(faces)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(c.data)
        bm.free()
        c.name = f"{ob.name}_{bone}"
        pieces[bone] = c
    bpy.data.objects.remove(ob)
    return pieces


_SCALE = {}


def hull_scale(bone, hull, part, corner):
    """median r_box / r_hull over the sphere: the souls hull scaled to the blocky box"""
    if bone not in _SCALE:
        n_ = 600
        i = np.arange(n_) + 0.5
        phi, th = np.arccos(1 - 2 * i / n_), math.pi * (1 + 5 ** 0.5) * i
        rs = []
        for d in np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1):
            rc = ray_hull(hull, d)
            if rc:
                rs.append(ray_box(part["h"], d, corner) / rc)
        _SCALE[bone] = float(np.median(rs))
    return _SCALE[bone]


def remap(ob, bone, hulls, parts, set_name="", src=""):
    hull = hulls[bone]
    part = parts[bone]
    k = OFFSET_PIECE.get(src, OFFSET_PART.get(bone, OFFSET)) if set_name == KEEP_SET else OFFSET_PART.get(bone, OFFSET)
    keep = KEEP_PART.get(bone, 0.0) if set_name == KEEP_SET else 0.0
    corner = CORNER_PART.get(bone, CORNER) if set_name == KEEP_SET else CORNER
    s = hull_scale(bone, hull, part, corner) if keep else 1.0
    mw = ob.matrix_world.copy()
    me = ob.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    out = np.empty_like(co)
    hc = np.array(hull[0])
    bc = np.array(part["c"])
    cache = {}
    for i, p in enumerate(co):
        w = np.array(mw @ V(p)) - hc
        r = float(np.linalg.norm(w))
        if r < 1e-6:
            out[i] = bc
            continue
        n = w / r
        key = tuple(np.round(n, 3))
        if key not in cache:
            rc = ray_hull(hull, n)
            cache[key] = (rc if rc is not None else r, ray_box(part["h"], n, corner))
        rc, rb = cache[key]
        base = max(rb, rb + (rc * s - rb) * keep)
        out[i] = bc + n * (base + (r - rc) * k)
    # write back in world space (clear the parent/armature: pieces are rigid now)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    me.vertices.foreach_set("co", out.astype(np.float32).ravel())
    me.update()
    ob.modifiers.clear()
    ob.vertex_groups.clear()
    ob["part"] = bone


def make_body(parts):
    coll = bpy.data.collections.new("BlockyBody")
    bpy.context.scene.collection.children.link(coll)
    mat = bpy.data.materials.new("BlockySkin")
    p = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (0.55, 0.42, 0.33, 1)
    p.inputs["Roughness"].default_value = 0.6
    for name, d in parts.items():
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = V((v.co.x * 2 * d["h"][0], v.co.y * 2 * d["h"][1], v.co.z * 2 * d["h"][2])) + d["c"]
        me = bpy.data.meshes.new("BB_" + name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        ob = bpy.data.objects.new("BB_" + name, me)
        coll.objects.link(ob)
    return coll


TEX_DIRS = [os.path.join(HERE, "..", "souls", "textures"), os.path.join(HERE, "..", "textures", "scan"),
            os.path.join(HERE, "..", "textures")]


def relink_images():
    """ArmorSouls.blend was saved with absolute texture paths into a since-deleted worktree (and this PC's user
    folder). Find every image by file name in the repo's texture folders and store it relative to the .blend."""
    for im in bpy.data.images:
        if im.source != "FILE" or not im.filepath:
            continue
        name = bpy.path.basename(im.filepath)  # not os.path: on Windows "//x/y.jpg" parses as a UNC share, name ""
        hit = next((os.path.join(d, name) for d in TEX_DIRS if os.path.exists(os.path.join(d, name))), None)
        assert hit, f"texture {name} not found in {TEX_DIRS}"
        im.filepath = os.path.normpath(os.path.abspath(hit))
        im.reload()


def save_relative(path):
    """save, then store every path relative to the saved file (save_as's own remap dropped the file names)"""
    bpy.ops.wm.save_as_mainfile(filepath=path, relative_remap=False)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    bad = [im.name for im in bpy.data.images if im.source == "FILE" and not os.path.isfile(bpy.path.abspath(im.filepath))]
    assert not bad, f"unresolved textures after save: {bad}"
    leak = [im.name for im in bpy.data.images if im.source == "FILE" and not im.filepath.startswith("//")]
    assert not leak, f"absolute texture paths after save: {leak}"


def fit():
    relink_images()
    parts = load_blocky()
    body = bpy.data.objects["Body"]
    hulls = body_hulls(body)
    report = {}
    for set_name in SETS:
        coll = bpy.data.collections[set_name]
        for ob in [o for o in coll.objects if o.type == "MESH"]:
            src = ob.name
            for bone, piece in split_by_bone(ob).items():
                remap(piece, bone, hulls, parts, set_name, src)
                report.setdefault(set_name, {})[piece.name] = {"part": bone, "tris": sum(len(f.vertices) - 2 for f in piece.data.polygons), "from": src}
    # Ironbound helm face pass on the fitted shape: T visor cut to a black backer, riveted brow band, keel
    if "IB_Helm" in bpy.data.objects:
        sys.path.insert(0, HERE)
        import helm_detail
        hd = helm_detail.apply(bpy.data.objects["IB_Helm"])
        report.setdefault("Ironbound", {}).setdefault("IB_Helm", {}).update(tris=hd["tris1"], helm_detail=True)
    # Ironbound upper chest: the pass-3 lens plackart read as a frowning mouth under the helm -> 3 shingled lames
    if "IB_Plackart" in bpy.data.objects:
        sys.path.insert(0, HERE)
        import gorget_detail
        gd = gorget_detail.apply(bpy.data.objects["IB_Plackart"])
        report.setdefault("Ironbound", {}).setdefault("IB_Plackart", {}).update(tris=gd["tris1"], gorget_detail=True)
    # drop the custom body, its rig and the raid-boss extras (they stay in the souls file)
    for name in ("Body", "R15"):
        bpy.data.objects.remove(bpy.data.objects[name])
    rb = bpy.data.collections.get("Voidcrystal_RaidBoss")
    if rb:
        for o in list(rb.objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(rb)
    make_body(parts)
    with open(os.path.join(HERE, "fit.json"), "w") as fh:
        json.dump(report, fh, indent=1)
    for s, d in report.items():
        print("@@", s, len(d), "pieces, max tris", max(v["tris"] for v in d.values()))
    save_relative(OUT_BLEND)


VIEWS = {"front": ((0, -15.0, 3.2), (0, 0, 2.75), 55), "3q": ((9.5, -12.0, 3.9), (0, 0, 2.75), 55),
         "back": ((0, 15.0, 3.2), (0, 0, 2.75), 55), "side": ((15.0, 0, 3.2), (0, 0, 2.75), 55)}
RENDERS = os.path.join(HERE, "renders")


def render_stage(quick):
    """the souls night stage, one set at a time on the blocky body"""
    sys.path.insert(0, os.path.join(HERE, ".."))
    sys.path.insert(0, os.path.join(HERE, "..", "souls"))
    import souls_stage as ST
    ST.use_gpu()
    os.makedirs(RENDERS, exist_ok=True)
    sets = [a for a in ARGS[1:] if a in SETS] or list(SETS)
    views = [a for a in ARGS[1:] if a in VIEWS] or list(VIEWS)
    w, h, spp = (480, 720, 24) if quick else (720, 1080, 96)
    for s in sets:
        for other in SETS:
            for o in bpy.data.collections[other].objects:
                o.hide_render = other != s
        for v in views:
            loc, aim, lens = VIEWS[v]
            cam = ST.camera("Cam_" + v, loc, aim, lens)
            ST.render(cam, os.path.join(RENDERS, f"{s}_{v}{'_q' if quick else ''}.png"), w, h, spp)
            bpy.data.objects.remove(cam)


if STAGE == "fit":
    fit()
elif STAGE == "relink":  # fix the paths inside the souls file itself (run on ../souls/ArmorSouls.blend)
    relink_images()
    save_relative(bpy.data.filepath)
elif STAGE == "render":
    render_stage("quick" in ARGS)
