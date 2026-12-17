# hyper.py - session 4 "hyperrealistic dark fantasy" layer (Chandler 2026-12-17: "amp up the dark fantasy vibe even
# more ... a hyperrealistic dark fantasy world you can explore, hang out in").
#   - real scanned vegetation (Poly Haven CC0 glTF, fetched with ph_models.py): fir_tree_01 forests, jacaranda trees
#     pushed deep violet, grass / fern / periwinkle ground cover, mossy rock sets, roots, stumps, dead trunks
#   - ground cover scattered with Geometry Nodes, dense near the eye-level cameras, thinning with distance
#   - bioluminescent flower carpet (ref 3): tiny blue/violet glowing bells over the grass in drifts
# Models are in metres: 1 m = 3.3 studs (a 5.8-stud character = 1.75 m).
import bpy, math, os, random, glob
import numpy as np
from mathutils import Vector, Matrix

import valley_core as V

MODELS = os.environ.get("DF3_MODELS", "C:/Users/Chandler/df3_dl/models")
M2S = 3.3
FOG = (0.020, 0.022, 0.034)


# ------------------------------------------------------------------ material helpers
def _principled(mat):
    for n in mat.node_tree.nodes:
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            return n
    return None


def add_fog(mat, fog=FOG, near=320.0, far=3600.0, amount=0.82):
    """Camera-distance haze on an imported material. The haze is weighted by the surface alpha, so leaf cards stay
    cut out in the distance instead of turning into foggy squares."""
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output), None)
    if out is None or not out.inputs["Surface"].links:
        return
    src = out.inputs["Surface"].links[0].from_socket
    p = _principled(mat)
    N, L = nt.nodes, nt.links
    cam = N.new("ShaderNodeCameraData")
    mr = N.new("ShaderNodeMapRange")
    mr.clamp = True
    L.new(cam.outputs["View Distance"], mr.inputs[0])
    mr.inputs[1].default_value, mr.inputs[2].default_value = near, far
    mr.inputs[3].default_value, mr.inputs[4].default_value = 0.0, amount
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    L.new(mr.outputs[0], pw.inputs[0])
    pw.inputs[1].default_value = 1.2
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*fog, 1)
    fog_sh = em.outputs[0]
    if p is not None and p.inputs["Alpha"].links:
        tr = N.new("ShaderNodeBsdfTransparent")
        mx = N.new("ShaderNodeMixShader")
        L.new(p.inputs["Alpha"].links[0].from_socket, mx.inputs[0])
        L.new(tr.outputs[0], mx.inputs[1])
        L.new(em.outputs[0], mx.inputs[2])
        fog_sh = mx.outputs[0]
    ms = N.new("ShaderNodeMixShader")
    L.new(pw.outputs[0], ms.inputs[0])
    L.new(src, ms.inputs[1])
    L.new(fog_sh, ms.inputs[2])
    L.new(ms.outputs[0], out.inputs["Surface"])


def grade_material(mat, mul=(1, 1, 1), hue=0.5, sat=1.0, val=1.0, sss=None, rough_add=0.0):
    """Insert hue/sat/value + multiply after the base colour texture of an imported Principled material."""
    p = _principled(mat)
    if p is None:
        return
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bc = p.inputs["Base Color"]
    if bc.links:
        src = bc.links[0].from_socket
    else:
        rgb = N.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = bc.default_value
        src = rgb.outputs[0]
    hs = N.new("ShaderNodeHueSaturation")
    hs.inputs["Hue"].default_value = hue
    hs.inputs["Saturation"].default_value = sat
    hs.inputs["Value"].default_value = val
    L.new(src, hs.inputs["Color"])
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.clamp_result = True
    mx.inputs[0].default_value = 1.0
    L.new(hs.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = (*mul, 1)
    L.new(mx.outputs[2], bc)
    if sss is not None and "Subsurface Weight" in p.inputs:
        p.inputs["Subsurface Weight"].default_value = sss
    if rough_add and not p.inputs["Roughness"].links:
        p.inputs["Roughness"].default_value = min(1.0, p.inputs["Roughness"].default_value + rough_add)


# ------------------------------------------------------------------ asset import
_cache = {}


def load_asset(aid, normalize=None, scale=M2S, split=True, root=None):
    """Import a Poly Haven glTF; return its meshes with world transforms baked, base-centred at the origin.
    normalize='height' -> 1 unit tall (scale per instance); else scaled metres -> studs."""
    key = (aid, normalize, scale, root)
    if key in _cache:
        return _cache[key]
    path = glob.glob(os.path.join(root or MODELS, aid, "*.gltf"))[0]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes, seen = [], set()
    for o in new:
        if o.type != "MESH" or o.data.name in seen:
            continue
        seen.add(o.data.name)
        me = o.data
        me.transform(o.matrix_world)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        lo, hi = co.min(0), co.max(0)
        me.transform(Matrix.Translation(Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))))
        if normalize == "height":
            me.transform(Matrix.Scale(1.0 / max(hi[2] - lo[2], 1e-4), 4))
        else:
            me.transform(Matrix.Scale(scale, 4))
        me.name = f"{aid}:{o.name}"
        meshes.append(me)
    for o in new:
        bpy.data.objects.remove(o)
    for me in meshes:
        me.use_fake_user = False
    _cache[key] = meshes
    return meshes


def materials_of(meshes):
    out = []
    for me in meshes:
        for m in me.materials:
            if m and m not in out:
                out.append(m)
    return out


def source_collection(name, meshes):
    """A hidden collection of the source meshes (for Geometry Nodes Collection Info)."""
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    for me in meshes:
        ob = bpy.data.objects.new("src_" + me.name, me)
        col.objects.link(ob)
    lc = bpy.context.view_layer.layer_collection.children[col.name]
    lc.exclude = True
    return col


# ------------------------------------------------------------------ geometry nodes scatter
def _sock(node, name, typ, out=False):
    socks = node.outputs if out else node.inputs
    return next(s for s in socks if s.name == name and s.type == typ)


def scatter_gn(name, mesh, coll, attr, density, smin, smax, seed, tilt=0.12, z_off=0.0):
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    na = N.new("GeometryNodeInputNamedAttribute")
    na.data_type = "FLOAT"
    na.inputs["Name"].default_value = attr
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    L.new(_sock(na, "Attribute", "VALUE", True), mul.inputs[0])
    mul.inputs[1].default_value = density
    dp = N.new("GeometryNodeDistributePointsOnFaces")
    dp.distribute_method = "RANDOM"
    L.new(gi.outputs[0], dp.inputs["Mesh"])
    L.new(mul.outputs[0], dp.inputs["Density"])
    dp.inputs["Seed"].default_value = seed
    ci = N.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = coll
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    ip = N.new("GeometryNodeInstanceOnPoints")
    ip.inputs["Pick Instance"].default_value = True
    L.new(dp.outputs["Points"], ip.inputs["Points"])
    L.new(ci.outputs[0], ip.inputs["Instance"])
    # random variant
    ri = N.new("FunctionNodeRandomValue")
    ri.data_type = "INT"
    _sock(ri, "Min", "INT").default_value = 0
    _sock(ri, "Max", "INT").default_value = 999
    _sock(ri, "Seed", "INT").default_value = seed + 1
    L.new(_sock(ri, "Value", "INT", True), ip.inputs["Instance Index"])
    # rotation: random yaw + a little tilt
    rv = N.new("FunctionNodeRandomValue")
    rv.data_type = "FLOAT_VECTOR"
    _sock(rv, "Min", "VECTOR").default_value = (-tilt, -tilt, 0.0)
    _sock(rv, "Max", "VECTOR").default_value = (tilt, tilt, 6.2832)
    _sock(rv, "Seed", "INT").default_value = seed + 2
    e2r = N.new("FunctionNodeEulerToRotation")
    L.new(_sock(rv, "Value", "VECTOR", True), e2r.inputs[0])
    L.new(e2r.outputs[0], ip.inputs["Rotation"])
    rs = N.new("FunctionNodeRandomValue")
    rs.data_type = "FLOAT"
    _sock(rs, "Min", "VALUE").default_value = smin
    _sock(rs, "Max", "VALUE").default_value = smax
    _sock(rs, "Seed", "INT").default_value = seed + 3
    L.new(_sock(rs, "Value", "VALUE", True), ip.inputs["Scale"])
    last = ip.outputs[0]
    if z_off:
        tr = N.new("GeometryNodeTranslateInstances")
        L.new(last, tr.inputs["Instances"])
        tr.inputs["Translation"].default_value = (0, 0, z_off)
        last = tr.outputs[0]
    L.new(last, go.inputs[0])
    mod = ob.modifiers.new(name, "NODES")
    mod.node_group = ng
    return ob


def cover_attributes(me, X, Z, H, spacing, cams):
    """Per-vertex densities (0..1) for each ground-cover layer, faded by distance to the nearest camera."""
    m = V.masks(X, Z, H, spacing)
    open_ground = (1 - m["rock"]) * (1 - m["bed"]) * (1 - m["path"])
    zr = V.river_z(X)
    ad = np.abs(Z - zr)
    w = V.river_w(X)
    sx0, sz0, sx1, sz1 = V.SQUARE
    sq = (X > sx0 - 4) & (X < sx1 + 4) & (Z > sz0 - 4) & (Z < sz1 + 4)
    open_ground = open_ground * (~sq) * (ad > w + 1.5)
    dist = np.full(X.shape, 1e9)
    for (cx, cz, r) in cams:
        dist = np.minimum(dist, np.hypot(X - cx, Z - cz) / r)
    near = V._smooth(1.0, 0.25, dist)  # full density within 25% of each camera's radius
    drift = V._smooth(0.12, 0.6, V.fbm(X, Z, 38, 3, 4)) * V._smooth(-0.3, 0.4, V.fbm(X, Z, 9, 2, 1))  # soft drifts
    drift2 = V._smooth(0.15, 0.55, V.fbm(X, Z, 14, 2, 6))
    forest = m["forest"]
    # the flower field below Ravencrest (meadow shot, ref 3): a broad carpet on the south-east bank
    field = V._smooth(170.0, 60.0, np.hypot(X - 500.0, (Z + 10.0) * 0.8))
    layers = {
        "d_grass": open_ground * near * (0.55 + 0.45 * (1 - forest)) * (1 - m["bank"] * 0.6),
        "d_fern": open_ground * near * forest * V._smooth(0.0, 0.3, V.fbm(X, Z, 22, 2, 9)),
        "d_glow": open_ground * near * np.maximum(np.maximum(drift * (1 - forest * 0.4), m["bank"] * 0.6 * drift2),
                                                  field * drift2 * 0.7),  # session 5: patches, not a wall-to-wall carpet
        "d_peri": open_ground * near * drift * 0.8,
        "d_rock": (1 - m["path"]) * (1 - sq) * near * (m["slope"] < 1.1) * np.clip(m["rock"] * 0.6 + forest * 0.15 + m["bank"] * 0.3, 0, 1),
    }
    for k, arr in layers.items():
        at = me.attributes.new(k, "FLOAT", "POINT")
        at.data.foreach_set("value", arr.astype(np.float32).ravel())
    return {k: float(v.sum()) for k, v in layers.items()}


# ------------------------------------------------------------------ glowing flower bells
def glow_bell_collection():
    import bmesh
    mat = bpy.data.materials.new("GlowBell")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    info = nt.nodes.new("ShaderNodeObjectInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].color = (0.10, 0.42, 1.0, 1)      # electric blue (ref 3), saturated so it never blooms white
    cr.elements[1].color = (0.22, 0.30, 1.0, 1)      # violet (#B04CFF)
    e = cr.elements.new(0.6)
    e.color = (0.12, 0.62, 0.95, 1)
    nt.links.new(info.outputs["Random"], ramp.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs[0], em.inputs["Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(info.outputs["Random"], mr.inputs[0])
    mr.inputs[3].default_value = float(os.environ.get("DF3_GLOW_MIN", "0.25"))
    mr.inputs[4].default_value = float(os.environ.get("DF3_GLOW_MAX", "1.1"))
    nt.links.new(mr.outputs[0], em.inputs["Strength"])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    try:
        mat.cycles.emission_sampling = "NONE"  # millions of tiny emitters: keep them out of the light tree
    except Exception:
        pass
    meshes = []
    for k in range(3):
        bm = bmesh.new()
        # a stem tip with a cluster of 3-5 tiny bells
        rng = random.Random(k)
        for j in range(rng.randint(3, 5)):
            r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.05 + rng.uniform(0, 0.035))
            off = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0.5 + rng.uniform(0, 0.7)))
            bmesh.ops.translate(bm, vec=off, verts=r["verts"])
        me = bpy.data.meshes.new(f"GlowBell_{k}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        meshes.append(me)
    return meshes


# ------------------------------------------------------------------ build
def setup_vegetation():
    """Load and grade the scanned plants; returns dict of mesh lists."""
    fir = load_asset("fir_tree_01", "height")
    for m in materials_of(fir):
        if "twig" in m.name or "branches" in m.name:
            grade_material(m, mul=(0.50, 0.62, 0.78), hue=0.53, sat=0.85, val=0.85, sss=0.0)
        else:
            grade_material(m, mul=(0.7, 0.68, 0.78), val=0.9)
        add_fog(m)
    jac = load_asset("jacaranda_tree", "height")
    for m in materials_of(jac):
        if "leaves" in m.name:
            # lavender blossom -> deep violet / plum with a magenta edge (the references' purple canopies)
            grade_material(m, mul=(0.40, 0.34, 0.52), hue=0.48, sat=0.75, val=0.5)
        else:
            grade_material(m, mul=(0.55, 0.5, 0.6), val=0.8)
        add_fog(m)
    out = {"fir": fir, "jac": jac}
    for aid, mul, hue, sat, val in (
        ("grass_medium_01", (0.50, 0.78, 0.74), 0.52, 0.85, 0.8),
        ("grass_medium_02", (0.48, 0.74, 0.76), 0.52, 0.85, 0.8),
        ("fern_02", (0.42, 0.72, 0.68), 0.52, 0.9, 0.75),
        ("periwinkle_plant", (0.5, 0.62, 0.9), 0.5, 1.2, 0.8),
        ("rock_moss_set_01", (0.78, 0.86, 0.95), 0.5, 0.9, 0.9),
        ("rock_moss_set_02", (0.78, 0.86, 0.95), 0.5, 0.9, 0.9),
        ("root_cluster_01", (0.7, 0.66, 0.72), 0.5, 0.9, 0.85),
        ("tree_stump_01", (0.7, 0.66, 0.72), 0.5, 0.9, 0.85),
        ("dead_tree_trunk_02", (0.7, 0.66, 0.72), 0.5, 0.9, 0.85),
        ("boulder_01", (0.8, 0.86, 0.96), 0.5, 0.9, 0.9),
    ):
        ms = load_asset(aid)
        for m in materials_of(ms):
            if not m.get("df3_graded"):
                grade_material(m, mul=mul, hue=hue, sat=sat, val=val)
                add_fog(m)
                m["df3_graded"] = 1
        out[aid] = ms
    return out


def ground_cover(veg, hero_ob, X, Z, H, spacing, cams):
    me = hero_ob.data
    stats = cover_attributes(me, X, Z, H, spacing, cams)
    print("[hyper] cover attribute sums", {k: round(v) for k, v in stats.items()})
    gm = float(os.environ.get("DF3_GRASS", "1.0"))
    cg = source_collection("SRC_grass", veg["grass_medium_01"] + veg["grass_medium_02"])
    scatter_gn("GC_Grass", me, cg, "d_grass", 4.5 * gm, 0.8, 1.6, 11)
    cf = source_collection("SRC_fern", veg["fern_02"])
    scatter_gn("GC_Fern", me, cf, "d_fern", 0.10, 0.8, 1.6, 12, tilt=0.2)
    cp = source_collection("SRC_peri", veg["periwinkle_plant"])
    scatter_gn("GC_Peri", me, cp, "d_peri", 0.18, 0.9, 1.6, 13)
    cb = source_collection("SRC_glow", glow_bell_collection())
    scatter_gn("GC_Glow", me, cb, "d_glow", float(os.environ.get("DF3_GLOW_D", "0.3")), 0.6, 1.5, 14, tilt=0.25)
    cr = source_collection("SRC_rock", veg["rock_moss_set_01"] + veg["rock_moss_set_02"] + veg["boulder_01"])
    scatter_gn("GC_Rock", me, cr, "d_rock", 0.004, 0.5, 2.2, 15, tilt=0.3, z_off=-0.4)


def forest_debris(veg, hero, cams, n=260, seed=31):
    """Roots, stumps and fallen trunks in the woods and on the banks (python instances)."""
    rng = random.Random(seed)
    pool = veg["root_cluster_01"] + veg["tree_stump_01"] + veg["dead_tree_trunk_02"]
    col = bpy.data.collections.new("Debris")
    bpy.context.scene.collection.children.link(col)
    x0, x1, z0, z1 = hero
    k = 0
    tries = 0
    while k < n and tries < n * 50:
        tries += 1
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        ax, az = np.array([x]), np.array([z])
        h = float(V.height(ax, az)[0])
        m = V.masks(np.array([[x, x + 2], [x, x + 2]]), np.array([[z, z], [z + 2, z + 2]]),
                    V.height(np.array([[x, x + 2], [x, x + 2]]), np.array([[z, z], [z + 2, z + 2]])), 2.0)
        if m["path"][0, 0] > 0.1 or m["bed"][0, 0] > 0.1 or m["slope"][0, 0] > 0.7:
            continue
        if m["forest"][0, 0] < 0.4 and rng.random() < 0.8:
            continue
        if any((x - c[0]) ** 2 + (z - c[1]) ** 2 < 10 ** 2 for c in cams):
            continue
        me = pool[rng.randrange(len(pool))]
        ob = bpy.data.objects.new("Debris", me)
        ob.location = (x, -z, h - 0.3)
        ob.rotation_euler = (0, 0, rng.uniform(0, 6.283))
        s = rng.uniform(0.8, 1.4)
        ob.scale = (s, s, s)
        col.objects.link(ob)
        k += 1
    return k


def hamlet_cliffs(seed=8):
    """Scanned cliff faces (Poly Haven mountainside / namaqualand drone scans, 2k) set into the promontory's south
    wall so the hamlet stands on real broken rock (ref 1), graded from warm sandstone to the valley's cool grey."""
    root = os.environ.get("DF3_MODELS2K", "C:/Users/Chandler/df3_dl/models2k")
    pool = []
    for aid in ("mountainside", "namaqualand_cliff_02", "namaqualand_cliff_01"):
        ms = load_asset(aid, "height", root=root)
        for m in materials_of(ms):
            if not m.get("df3_graded"):
                grade_material(m, mul=(0.62, 0.68, 0.82), hue=0.5, sat=0.3, val=0.85)
                add_fog(m)
                m["df3_graded"] = 1
        pool += ms
    rng = random.Random(seed)
    hx, hz, top, rad = V.HAMLET
    col = bpy.data.collections.new("HamletCliffs")
    bpy.context.scene.collection.children.link(col)
    n = 0
    # session 5: the scans were floating as loose slabs in front of the wall. Now each one is pushed into the wall
    # (centre inside the cliff line), rooted well below the foot and topped just under the rim, on the cliff arc only.
    for k in range(34):
        a = 0.05 * math.pi + 0.9 * math.pi * (k + rng.uniform(-0.35, 0.35)) / 33
        g = float(V.height(np.array([hx + math.cos(a) * (rad + 18)]), np.array([hz + math.sin(a) * (rad + 18) / 1.35]))[0])
        if top - g < 12:
            continue
        hgt = (top - g) * rng.uniform(0.85, 1.0) + 12
        sxy = min(hgt * rng.uniform(0.45, 0.6), 30.0)
        # the scans are open shells whose scanned face looks down local -Y: turn that face outward, and sink the
        # open back into the cliff so it is never seen
        rr = rad + 5 - 0.15 * sxy + rng.uniform(-2, 2)
        x, z = hx + math.cos(a) * rr, hz + math.sin(a) * rr / 1.35
        me = pool[rng.randrange(len(pool))]
        ob = bpy.data.objects.new("HamletCliff", me)
        ob.location = (x, -z, g - 12)
        out = math.atan2(-math.sin(a) / 1.35, math.cos(a))  # outward direction in Blender XY
        ob.rotation_euler = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), out + math.pi / 2 + rng.uniform(-0.25, 0.25))
        ob.scale = (sxy, sxy, hgt)
        col.objects.link(ob)
        n += 1
    return n
