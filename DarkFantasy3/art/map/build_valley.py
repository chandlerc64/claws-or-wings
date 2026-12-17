# build_valley.py - photoreal Hollowmere valley in Blender (realism lane: scanned Poly Haven PBR, Cycles).
#   blender -b --factory-startup --python-exit-code 1 -P build_valley.py -- <out_dir> [render|build] [shots...]
# Textures: DF3_TEX env (default C:/Users/Chandler/df3_dl/ph), fetched with ph_get.py (CC0 Poly Haven):
#   leafy_grass forest_ground_04 rock_face_03 mossy_rock brown_mud_leaves_01 river_small_rocks mossy_cobblestone
#   + qwantani_night_puresky (4k hdr).
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, noise as mnoise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import valley_core as V

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else os.path.join(HERE, "out")
MODE = argv[1] if len(argv) > 1 else "render"
SHOTS = argv[2:] or ["overview", "falls", "north"]
TEX = os.environ.get("DF3_TEX", "C:/Users/Chandler/df3_dl/ph")
SAMPLES = int(os.environ.get("DF3_SAMPLES", "192"))
RES = os.environ.get("DF3_RES", "1600x900")
os.makedirs(OUT, exist_ok=True)

HERO = (-740.0, 540.0, -540.0, 420.0)  # x0 x1 z0 z1 (Roblox) - the walkable valley, 1.5-stud grid
FAR = (-1700.0, 1900.0, -1600.0, 1000.0)  # backdrop ring, 8-stud grid
FOG = (0.020, 0.022, 0.034)  # violet-indigo distance haze (dark fantasy pass)


def B(x, y, z):  # Roblox -> Blender
    return Vector((x, -z, y))


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "NONE"
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            for d in prefs.devices:
                d.use = d.type != "CPU"
            break
        except Exception:
            pass
    sc.cycles.device = "GPU"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 8
    sc.cycles.transparent_max_bounces = 48
    w, h = (int(v) for v in RES.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = float(os.environ.get("DF3_EXPOSURE", "1.15"))
    return sc


# ------------------------------------------------------------------ node helpers
class NT:
    def __init__(self, mat):
        mat.use_nodes = True
        self.t = mat.node_tree
        self.t.nodes.clear()
        self.n = self.t.nodes
        self.l = self.t.links
        self.x = 0

    def node(self, kind, **props):
        nd = self.n.new(kind)
        for k, v in props.items():
            setattr(nd, k, v)
        nd.location = (self.x, 0)
        self.x += 30
        return nd

    def link(self, a, b):
        self.l.new(a, b)

    def math(self, op, a, b=None, clamp=False):
        m = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self._in(m.inputs[0], a)
        if b is not None:
            self._in(m.inputs[1], b)
        return m.outputs[0]

    def _in(self, sock, v):
        if isinstance(v, (int, float)):
            sock.default_value = v
        elif isinstance(v, tuple):
            sock.default_value = v if len(v) == 4 else (*v, 1.0)
        else:
            self.link(v, sock)

    def mix_rgb(self, f, a, b, blend="MIX"):
        m = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend, clamp_result=True)
        self._in(m.inputs[0], f)
        self._in(m.inputs[6], a)
        self._in(m.inputs[7], b)
        return m.outputs[2]

    def mix_f(self, f, a, b):
        m = self.node("ShaderNodeMix", data_type="FLOAT")
        self._in(m.inputs[0], f)
        self._in(m.inputs[2], a)
        self._in(m.inputs[3], b)
        return m.outputs[0]

    def maprange(self, v, a, b, c=0.0, d=1.0):
        m = self.node("ShaderNodeMapRange", clamp=True)
        self._in(m.inputs[0], v)
        m.inputs[1].default_value = a
        m.inputs[2].default_value = b
        m.inputs[3].default_value = c
        m.inputs[4].default_value = d
        return m.outputs[0]

    def coords(self, scale, rot_deg=0.0, offset=(0, 0, 0)):
        geo = self.node("ShaderNodeNewGeometry")
        mp = self.node("ShaderNodeMapping")
        self.link(geo.outputs["Position"], mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = (1 / scale, 1 / scale, 1 / scale)
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_deg))
        mp.inputs["Location"].default_value = offset
        return mp.outputs[0]

    def img(self, path, vec, noncolor, box=False):
        im = bpy.data.images.load(path, check_existing=True)
        if noncolor:
            im.colorspace_settings.name = "Non-Color"
        nd = self.node("ShaderNodeTexImage")
        nd.image = im
        nd.interpolation = "Linear"
        if box:
            nd.projection = "BOX"
            nd.projection_blend = 0.3
        self.link(vec, nd.inputs["Vector"])
        return nd.outputs["Color"]

    def noise(self, scale, detail=4.0, vec=None):
        nz = self.node("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = detail
        if vec is not None:
            self.link(vec, nz.inputs["Vector"])
        else:
            geo = self.node("ShaderNodeNewGeometry")
            self.link(geo.outputs["Position"], nz.inputs["Vector"])
        return nz.outputs["Fac"]

    def attr(self, name):
        a = self.node("ShaderNodeAttribute", attribute_name=name)
        sep = self.node("ShaderNodeSeparateColor")
        self.link(a.outputs["Color"], sep.inputs["Color"])
        return sep.outputs[0], sep.outputs[1], sep.outputs[2], a.outputs["Alpha"]


def texset(nt, tid, tile, box=False, rot=0.0, ao=0.55, tint=None, antitile=False):
    """One scanned set -> (colour, roughness, disp) sockets. Tile = studs per texture repeat."""
    d = os.path.join(TEX, tid)
    vec = nt.coords(tile, rot)
    col = nt.img(os.path.join(d, "Diffuse.jpg"), vec, False, box)
    rough = nt.img(os.path.join(d, "Rough.jpg"), vec, True, box)
    disp = nt.img(os.path.join(d, "Displacement.jpg"), vec, True, box)
    aoc = nt.img(os.path.join(d, "AO.jpg"), vec, True, box)
    if antitile:  # a second, rotated, larger repeat blended by noise breaks the grid
        vec2 = nt.coords(tile * 2.37, rot + 41.0, (0.31, 0.77, 0))
        col2 = nt.img(os.path.join(d, "Diffuse.jpg"), vec2, False, box)
        r2 = nt.img(os.path.join(d, "Rough.jpg"), vec2, True, box)
        d2 = nt.img(os.path.join(d, "Displacement.jpg"), vec2, True, box)
        f = nt.maprange(nt.noise(0.025, 3.0), 0.42, 0.58)
        col = nt.mix_rgb(f, col, col2)
        rough = nt.mix_f(f, rough, r2)
        disp = nt.mix_f(f, disp, d2)
    col = nt.mix_rgb(ao, col, aoc, "MULTIPLY")
    if tint:
        col = nt.mix_rgb(1.0, col, tint, "MULTIPLY")
    return col, rough, disp


def hmix(nt, prev, layer, mask, width=0.12, bias=0.5):
    """Height-blended layer mix: the higher texels of the new layer win first along the mask edge."""
    sub = nt.math("SUBTRACT", layer[2], prev[2])
    v = nt.math("ADD", mask, nt.math("MULTIPLY", sub, bias))
    f = nt.maprange(v, 0.5 - width, 0.5 + width)
    return (nt.mix_rgb(f, prev[0], layer[0]), nt.mix_f(f, prev[1], layer[1]), nt.mix_f(f, prev[2], layer[2]))


def fog_out(nt, shader_sock):
    if os.environ.get("DF3_NOFOG") == "1":  # bakes: no camera-distance haze in the maps
        out = nt.node("ShaderNodeOutputMaterial")
        nt.link(shader_sock, out.inputs["Surface"])
        return out
    cam = nt.node("ShaderNodeCameraData")
    f = nt.maprange(cam.outputs["View Distance"], 320.0, 3600.0, 0.0, 0.82)
    f = nt.math("POWER", f, 1.2)
    em = nt.node("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*FOG, 1)
    em.inputs["Strength"].default_value = 1.0
    ms = nt.node("ShaderNodeMixShader")
    nt.link(f, ms.inputs[0])
    nt.link(shader_sock, ms.inputs[1])
    nt.link(em.outputs[0], ms.inputs[2])
    out = nt.node("ShaderNodeOutputMaterial")
    nt.link(ms.outputs[0], out.inputs["Surface"])
    return out


def terrain_material():
    mat = bpy.data.materials.new("Terrain")
    nt = NT(mat)
    rock_m, bank_m, path_m, forest_m = nt.attr("M1")
    bed_m, moss_m, town_m, _ = nt.attr("M2")
    grass = texset(nt, "leafy_grass", 7.0, antitile=True, tint=(0.46, 0.80, 0.74))
    forest = texset(nt, "forest_ground_04", 9.0, rot=23, antitile=True, tint=(0.72, 0.74, 0.90))
    mud = texset(nt, "brown_mud_leaves_01", 7.0, rot=61, tint=(0.80, 0.78, 0.82))
    bed = texset(nt, "river_small_rocks", 5.0, rot=12)
    rock = texset(nt, "rock_face_04", 20.0, box=True, tint=(0.74, 0.76, 0.92))
    mossy = texset(nt, "mossy_rock", 11.0, box=True, rot=33, tint=(0.42, 0.78, 0.66))
    cobble = texset(nt, "mossy_cobblestone", 13.0, rot=8, tint=(0.56, 0.66, 0.70))
    # normal-up mask so moss sits on the tops of rock ledges
    geo = nt.node("ShaderNodeNewGeometry")
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(geo.outputs["Normal"], sep.inputs[0])
    up = nt.maprange(sep.outputs[2], 0.2, 0.7)
    s = hmix(nt, grass, forest, forest_m, 0.18)
    s = hmix(nt, s, mud, bank_m, 0.14)
    s = hmix(nt, s, bed, bed_m, 0.10)
    s = hmix(nt, s, rock, rock_m, 0.12, 0.8)
    moss_on_rock = nt.math("MULTIPLY", nt.math("MULTIPLY", rock_m, nt.math("ADD", moss_m, 0.35)), up)
    s = hmix(nt, s, mossy, moss_on_rock, 0.3)
    # frost / pale lichen on the high spires so they catch the moon (the references' pale dolomite peaks)
    psep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(geo.outputs["Position"], psep.inputs[0])
    alt = nt.maprange(nt.math("ADD", psep.outputs[2], nt.math("MULTIPLY", nt.noise(0.01, 3.0), 120.0)), 330.0, 520.0)
    frost_m = nt.math("MULTIPLY", alt, nt.maprange(sep.outputs[2], 0.35, 0.8))
    frost = (nt.mix_rgb(1.0, rock[0], (2.2, 2.3, 2.7), "MULTIPLY"), nt.math("ADD", rock[1], 0.1), rock[2])
    # bare grey rock on all the high ground (no grass on the spires), then frost on its up-facing ledges
    s = hmix(nt, s, rock, nt.math("MULTIPLY", alt, 0.9), 0.2, 0.6)
    s = hmix(nt, s, frost, frost_m, 0.2)
    trail = texset(nt, "brown_mud_leaves_01", 6.0, rot=17, tint=(0.62, 0.58, 0.66))
    s = hmix(nt, s, trail, nt.math("MULTIPLY", path_m, nt.math("SUBTRACT", 1.0, town_m)), 0.12, 0.8)
    s = hmix(nt, s, cobble, nt.math("MULTIPLY", path_m, town_m), 0.10, 0.9)
    col, rough, disp = s
    # macro variation (no two fields the same) + wet banks
    macro = nt.maprange(nt.noise(0.012, 3.0), 0.3, 0.7, 0.78, 1.12)
    mv = nt.node("ShaderNodeCombineColor")
    nt.link(macro, mv.inputs[0]); nt.link(macro, mv.inputs[1]); nt.link(macro, mv.inputs[2])
    col = nt.mix_rgb(1.0, col, mv.outputs[0], "MULTIPLY")
    wet = nt.math("MULTIPLY", bank_m, 0.55)
    col = nt.mix_rgb(wet, col, (0.35, 0.35, 0.38), "MULTIPLY")
    rough = nt.math("MULTIPLY", rough, nt.math("SUBTRACT", 1.0, nt.math("MULTIPLY", wet, 0.75)))
    rough = nt.maprange(rough, 0.0, 1.0, 0.18, 1.0)
    bump = nt.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.85
    bump.inputs["Distance"].default_value = 0.6
    nt.link(disp, bump.inputs["Height"])
    bsdf = nt.node("ShaderNodeBsdfPrincipled")
    nt.link(col, bsdf.inputs["Base Color"])
    nt.link(rough, bsdf.inputs["Roughness"])
    nt.link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    fog_out(nt, bsdf.outputs[0])
    # bake hooks: expose sockets by name for bake_export.py
    for nd in nt.n:
        if nd.bl_idname == "ShaderNodeBsdfPrincipled":
            nd.name = "TerrainBSDF"
    return mat


def rock_material():
    mat = bpy.data.materials.new("Boulder")
    nt = NT(mat)
    rock = texset(nt, "rock_face_04", 7.0, box=True, tint=(0.86, 0.9, 0.98))
    mossy = texset(nt, "mossy_rock", 5.0, box=True, rot=20, tint=(0.5, 0.85, 0.72))
    geo = nt.node("ShaderNodeNewGeometry")
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(geo.outputs["Normal"], sep.inputs[0])
    up = nt.maprange(sep.outputs[2], 0.25, 0.75)
    m = nt.math("MULTIPLY", up, nt.maprange(nt.noise(0.08, 4.0), 0.35, 0.65))
    col, rough, disp = hmix(nt, rock, mossy, m, 0.15)
    bump = nt.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 0.35
    nt.link(disp, bump.inputs["Height"])
    bsdf = nt.node("ShaderNodeBsdfPrincipled")
    nt.link(col, bsdf.inputs["Base Color"])
    nt.link(nt.maprange(rough, 0, 1, 0.35, 1.0), bsdf.inputs["Roughness"])
    nt.link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    fog_out(nt, bsdf.outputs[0])
    return mat


def water_material():
    mat = bpy.data.materials.new("Water")
    nt = NT(mat)
    tc = nt.node("ShaderNodeTexCoord")
    mp = nt.node("ShaderNodeMapping")
    nt.link(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (0.06, 0.16, 0.1)  # ripples stretched along the flow (x)
    n1 = nt.node("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 1.0
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.6
    nt.link(mp.outputs[0], n1.inputs["Vector"])
    bump = nt.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.4
    nt.link(n1.outputs["Fac"], bump.inputs["Height"])
    fr = nt.node("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.33
    nt.link(bump.outputs["Normal"], fr.inputs["Normal"])
    tr = nt.node("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.22, 0.40, 0.52, 1)
    gl = nt.node("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.035
    nt.link(bump.outputs["Normal"], gl.inputs["Normal"])
    ms = nt.node("ShaderNodeMixShader")
    nt.link(nt.maprange(fr.outputs[0], 0.0, 1.0, 0.18, 1.0), ms.inputs[0])
    nt.link(tr.outputs[0], ms.inputs[1])
    nt.link(gl.outputs[0], ms.inputs[2])
    # faint cold glow in the current (bioluminescent / moonlit water, ref 4): brighter in the ripple crests
    glow = nt.node("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (0.16, 0.42, 1.0, 1)
    nt.link(nt.maprange(n1.outputs["Fac"], 0.45, 0.75, 0.02, float(os.environ.get("DF3_WATERGLOW", "0.35"))), glow.inputs["Strength"])
    add = nt.node("ShaderNodeAddShader")
    nt.link(ms.outputs[0], add.inputs[0])
    nt.link(glow.outputs[0], add.inputs[1])
    fog_out(nt, add.outputs[0])
    return mat


def falls_material():
    mat = bpy.data.materials.new("Falls")
    nt = NT(mat)
    tc = nt.node("ShaderNodeTexCoord")
    mp = nt.node("ShaderNodeMapping")
    nt.link(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (0.35, 0.9, 0.025)  # long vertical streaks
    nz = nt.node("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 10.0
    nt.link(mp.outputs[0], nz.inputs["Vector"])
    streak = nt.maprange(nz.outputs["Fac"], 0.38, 0.72)
    white = nt.node("ShaderNodeBsdfPrincipled")
    white.inputs["Base Color"].default_value = (0.72, 0.82, 0.98, 1)
    white.inputs["Emission Color"].default_value = (0.35, 0.55, 1.0, 1)
    white.inputs["Emission Strength"].default_value = float(os.environ.get("DF3_FALLSGLOW", "0.25"))
    white.inputs["Roughness"].default_value = 0.25
    white.inputs["Subsurface Weight"].default_value = 0.4
    tr = nt.node("ShaderNodeBsdfTransparent")
    ms = nt.node("ShaderNodeMixShader")
    nt.link(streak, ms.inputs[0])
    nt.link(tr.outputs[0], ms.inputs[1])
    nt.link(white.outputs[0], ms.inputs[2])
    fog_out(nt, ms.outputs[0])
    return mat


# ------------------------------------------------------------------ meshes
def grid_mesh(name, X, Z, H, mats=None, extra_attrs=None, uv=None):
    nz, nx = X.shape
    co = np.stack([X, -Z, H], -1).reshape(-1, 3).astype(np.float32)
    ii = np.arange(nz * nx).reshape(nz, nx)
    a = ii[:-1, :-1].ravel(); b = ii[:-1, 1:].ravel(); c = ii[1:, 1:].ravel(); d = ii[1:, :-1].ravel()
    # winding so normals point up in Blender (Y = -Z flips handedness)
    quads = np.stack([a, b, c, d], -1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.ravel())
    nf = len(quads)
    me.loops.add(nf * 4)
    me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
    me.polygons.add(nf)
    me.polygons.foreach_set("loop_start", np.arange(0, nf * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate()
    if extra_attrs:
        for an, arr in extra_attrs.items():
            at = me.color_attributes.new(an, "FLOAT_COLOR", "POINT")
            at.data.foreach_set("color", arr.reshape(-1, 4).astype(np.float32).ravel())
    if uv is not None:
        U, W = uv
        lay = me.uv_layers.new(name="UVMap")
        uvv = np.stack([U.ravel(), W.ravel()], -1)
        lay.data.foreach_set("uv", uvv[quads.ravel()].astype(np.float32).ravel())
    # check orientation: flip if the first normal points down
    if me.polygons[len(me.polygons) // 2].normal.z < 0:
        me.flip_normals()
    me.shade_smooth() if hasattr(me, "shade_smooth") else None
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mats:
        for m in mats:
            me.materials.append(m)
    return ob


def mask_attrs(X, Z, H, spacing):
    m = V.masks(X, Z, H, spacing)
    M1 = np.stack([m["rock"], m["bank"], m["path"], m["forest"]], -1)
    town = V._smooth(400.0, 280.0, np.hypot(X - 0.0, Z - 60.0))  # cobbles in town, dirt trails beyond
    M2 = np.stack([m["bed"], m["moss"], town, np.ones_like(X)], -1)
    return {"M1": M1, "M2": M2}


def build_terrain(mat):
    x0, x1, z0, z1 = HERO
    sp = 1.5
    X, Z = V.grid(x0, x1, z0, z1, sp)
    H = V.height(X, Z)
    hero = grid_mesh("Terrain_Hero", X, Z, H, [mat], mask_attrs(X, Z, H, sp))
    hero["grid"] = (x0, x1, z0, z1, sp)
    # backdrop ring: dips under the hero area so the two never fight
    fx0, fx1, fz0, fz1 = FAR
    sp2 = float(os.environ.get("DF3_FARSP", "3.0"))
    X2, Z2 = V.grid(fx0, fx1, fz0, fz1, sp2)
    H2 = V.height(X2, Z2, detail=False)
    inset = np.minimum.reduce([X2 - x0, x1 - X2, Z2 - z0, z1 - Z2])
    H2 = H2 - np.clip(inset / 16.0, 0, 1) * 6.0
    far = grid_mesh("Terrain_Far", X2, Z2, H2, [mat], mask_attrs(X2, Z2, H2, sp2))
    return hero, far


def build_water(mat):
    xs = np.arange(-1700, 1900.1, 6.0)
    rows = []
    for side in (-1, 1):
        rows.append(V.river_z(xs) + side * (V.river_w(xs) + 3))
    zz = np.stack(rows, 0)  # 2 x n
    X = np.stack([xs, xs], 0)
    Ht = np.stack([V.water_top(xs)] * 2, 0)
    # upstream of the falls the surface is the plateau level; cut a clean lip at the falls
    ob = grid_mesh("River", X, zz, Ht, [mat])
    return ob


def build_falls(mat):
    # a curved sheet from the lip (x=-650, y=79.5) to the plunge pool (x=-640, y=0)
    lip = V.falls_lip_x()
    zr = float(V.river_z(np.array(lip)))
    w = float(V.river_w(np.array(lip)))
    zs = np.linspace(zr - w * 0.95, zr + w * 0.95, 40)
    t = np.linspace(0, 1, 60)
    T, ZZ = np.meshgrid(t, zs, indexing="ij")
    Xc = lip - 1.5 + 10 * T ** 0.6 + np.minimum(0.02 * (ZZ - zr) ** 2, 120.0) + np.sin(ZZ * 0.4) * 0.8 * T
    Hc = 79.6 - 80.5 * T ** 1.15
    ob = grid_mesh("Falls", Xc, ZZ, Hc, [mat])
    return ob


def rock_mesh(seed, n_variant):
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    off = Vector((rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100)))
    sx, sy, sz = rng.uniform(0.9, 1.4), rng.uniform(0.7, 1.1), rng.uniform(0.45, 0.8)
    for v in bm.verts:
        p = v.co.copy()
        n = p.normalized()
        dsp = mnoise.fractal(p * 1.3 + off, 0.55, 2.1, 5) * 0.32
        cut = abs(mnoise.noise(p * 0.9 + off * 0.5)) * 0.25  # flat facets like split stone
        r = 1.0 + dsp - cut
        q = n * r
        q.x *= sx; q.y *= sy; q.z *= sz
        if q.z < -0.15:
            q.z = -0.15 + (q.z + 0.15) * 0.25  # flat-ish bottom to sit in the ground
        v.co = q
    me = bpy.data.meshes.new(f"Boulder_{n_variant}")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def scatter_rocks(mat):
    rng = random.Random(7)
    meshes = [rock_mesh(100 + i, i) for i in range(8)]
    for m in meshes:
        m.materials.append(mat)
    col = bpy.data.collections.new("Rocks")
    bpy.context.scene.collection.children.link(col)
    placed = []
    x0, x1, z0, z1 = HERO

    def try_place(kind, n):
        tries = 0
        while n > 0 and tries < n * 60:
            tries += 1
            x = rng.uniform(x0 + 20, x1 - 20)
            z = rng.uniform(z0 + 20, z1 - 20)
            ax = np.array([x]); az = np.array([z])
            zr = float(V.river_z(ax)[0]); w = float(V.river_w(ax)[0])
            ad = abs(z - zr)
            ld = float(V.lane_distance(ax, az)[0])
            if ld < 12:
                continue
            h = float(V.height(ax, az)[0])
            hx = float(V.height(ax + 2, az)[0]) - float(V.height(ax - 2, az)[0])
            hz = float(V.height(ax, az + 2)[0]) - float(V.height(ax, az - 2)[0])
            slope = math.hypot(hx, hz) / 4
            if kind == "bank" and not (w + 1 < ad < w + 26):
                continue
            if kind == "cliff" and not (z < zr and 0.35 < slope < 0.9):
                continue
            if kind == "meadow" and not (slope < 0.25 and ad > w + 30):
                continue
            if kind == "falls" and not (-720 < x < -610 and w + 3 < ad < w + 70):
                continue
            if any((x - px) ** 2 + (z - pz) ** 2 < 49 for px, pz in placed):
                continue
            if any((x - c[0][0]) ** 2 + (z - c[0][2]) ** 2 < 900 for c in SHOT_DEFS.values()):
                continue  # keep camera spots clear
            s = {"bank": rng.uniform(1.5, 5), "cliff": rng.uniform(3, 10), "meadow": rng.uniform(1.2, 4),
                 "falls": rng.uniform(8, 24)}[kind]
            ob = bpy.data.objects.new(f"Rock_{kind}_{len(placed)}", meshes[rng.randrange(len(meshes))])
            ob.location = B(x, h - s * 0.25, z)
            ob.rotation_euler = (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(0, 6.283))
            ob.scale = (s, s, s)
            col.objects.link(ob)
            placed.append((x, z))
            n -= 1

    try_place("bank", 70)
    try_place("cliff", 60)
    try_place("meadow", 30)
    try_place("falls", 22)
    return len(placed)


def build_world():
    w = bpy.data.worlds.new("NightSky")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(200))
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(TEX, "qwantani_night_puresky", "qwantani_night_puresky.hdr"))
    hsv = nt.nodes.new("ShaderNodeHueSaturation")  # push the milky-way night toward the violet references
    hsv.inputs["Hue"].default_value = 0.5
    hsv.inputs["Saturation"].default_value = 1.3
    tint = nt.nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 0.7
    tint.inputs[7].default_value = (0.62, 0.48, 1.0, 1)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = float(os.environ.get("DF3_SKY", "0.45"))
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], tint.inputs[6])
    nt.links.new(tint.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    # moonlight: cool side light at ~32 deg from the south-east
    sun = bpy.data.lights.new("Moon", "SUN")
    sun.energy = float(os.environ.get("DF3_MOON", "0.9"))
    sun.color = (0.80, 0.82, 1.0)
    sun.angle = math.radians(0.6)
    so = bpy.data.objects.new("Moon", sun)
    so.rotation_euler = (math.radians(62), 0, math.radians(float(os.environ.get('DF3_MOONYAW', '75'))))
    bpy.context.scene.collection.objects.link(so)
    # the big moon disc in the sky (the references all show one): an emissive sphere far out along the light
    d = so.matrix_world.to_quaternion() @ Vector((0, 0, 1))
    me = bpy.data.meshes.new("MoonDisc")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=150)
    bm.to_mesh(me); bm.free()
    mo = bpy.data.objects.new("MoonDisc", me)
    mo.location = d * 9000 + Vector((0, 0, 0))
    mm = bpy.data.materials.new("MoonSurface")
    nt2 = NT(mm)
    nz = nt2.noise(0.012, 6.0)
    maria = nt2.maprange(nz, 0.42, 0.62, 0.55, 1.0)
    em = nt2.node("ShaderNodeEmission")
    cc = nt2.node("ShaderNodeCombineColor")
    nt2.link(nt2.math("MULTIPLY", maria, 0.78), cc.inputs[0])
    nt2.link(nt2.math("MULTIPLY", maria, 0.84), cc.inputs[1])
    nt2.link(maria, cc.inputs[2])
    nt2.link(cc.outputs[0], em.inputs["Color"])
    em.inputs["Strength"].default_value = 6.0
    o2 = nt2.node("ShaderNodeOutputMaterial")
    nt2.link(em.outputs[0], o2.inputs["Surface"])
    me.materials.append(mm)
    mo.visible_shadow = False
    bpy.context.scene.collection.objects.link(mo)


SHOT_DEFS = {
    # name: (camera Roblox pos, look-at Roblox pos, focal mm); pos y None = ground + EYES.get(name, EYE)
    "overview": ((140, 85, 360), (-330, 70, -170), 26),
    "falls": ((-515, 18, -38), (-664, 44, -80), 24),
    "north": ((-120, 22, 70), (180, 150, -560), 24),
    "town": ((-10, 13, 150), (-60, 20, -120), 22),
    "castle": ((150, None, -30), (950, 690, -1050), 32),
    "lane": ((330, None, 22), (-150, 14, 18), 24),
    # session 4: explorable eye-level shots matched to Chandler's new references
    "meadow": ((470, None, 30), (950, 380, -1050), 24),       # ref 3: glowing flower meadow, castle in the mist
    "trail": ((-322, None, -186), (-560, 300, -640), 24),     # ref 4: forest trail toward the spires
    "hamlet": ((382, None, -302), (262, 205, -404), 22),      # ref 1: mushroom-capped towers on the cliff
    "blood": ((150, None, -30), (950, 720, -1050), 46),       # ref 2: Ravencrest under a blood moon
}
EYE = 6.5
EYES = {"meadow": 3.2, "trail": 5.8}
# moon framing per shot: (screen x, screen y in -1..1, size in degrees, key-light yaw off the moon, blood 0..1)
# session 5: moons ~4 deg (was 6.5-9: a sticker-sized moon is the strongest Halloween cue)
MOON = {
    "overview": (-0.62, 0.62, 3.6, 70), "falls": (0.5, 0.62, 3.3, -70), "north": (-0.55, 0.6, 3.9, 75),
    "town": (0.45, 0.62, 3.9, -65), "castle": (-0.42, 0.55, 4.4, 55), "lane": (0.12, 0.58, 3.9, 80),
    "meadow": (-0.45, 0.62, 4.1, 60), "trail": (0.38, 0.62, 3.9, -60), "hamlet": (-0.55, 0.62, 3.9, 150),
    "blood": (-0.42, 0.52, 5.0, 55, 1.0),
}


def camera(name):
    pos, look, focal = SHOT_DEFS[name]
    if pos[1] is None:
        pos = (pos[0], float(V.height(np.array([pos[0]]), np.array([pos[2]]))[0]) + EYES.get(name, EYE), pos[2])
    cd = bpy.data.cameras.new(name)
    cd.lens = focal
    cd.clip_start = 0.3
    cd.clip_end = 30000
    co = bpy.data.objects.new("Cam_" + name, cd)
    bpy.context.scene.collection.objects.link(co)
    p, l = B(*pos), B(*look)
    co.location = p
    co.rotation_euler = (l - p).to_track_quat("-Z", "Y").to_euler()
    return co


def clear_views(cols, radius=55.0, cone_len=170.0, cone_deg=24.0):
    """Remove instances standing on a camera or in the near part of its view cone (canopies are ~80 studs wide)."""
    gone = 0
    cams = []
    for s in SHOT_DEFS:
        co = bpy.data.objects.get("Cam_" + s)
        if co is None:
            continue
        fwd = co.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        f2 = Vector((fwd.x, fwd.y, 0))
        cams.append((co.location.copy(), f2.normalized() if f2.length > 1e-4 else Vector((1, 0, 0))))
    for cn in cols:
        col = bpy.data.collections.get(cn)
        if not col:
            continue
        for ob in list(col.objects):
            p = ob.location
            for (c, f) in cams:
                d = Vector((p.x - c.x, p.y - c.y, 0))
                L = d.length
                if L < radius or (L < cone_len and d.normalized().dot(f) > math.cos(math.radians(cone_deg))):
                    bpy.data.objects.remove(ob)
                    gone += 1
                    break
    return gone


def build():
    sc = reset()
    tm = terrain_material()
    hero, far = build_terrain(tm)
    build_water(water_material())
    build_falls(falls_material())
    n = scatter_rocks(rock_material())
    import trees, hyper, hamlet
    veg = hyper.setup_vegetation()
    if os.environ.get("DF3_TREES", "1") == "1":
        # real scanned fir forest (Poly Haven fir_tree_01, 3 variants, normalised to 1 unit tall)
        npine = trees.scatter_pines(veg["fir"], HERO, FAR, int(os.environ.get("DF3_PINES", "3600")))
        print("[valley] firs", npine)
    import mood
    hdri = os.path.join(TEX, "qwantani_night_puresky", "qwantani_night_puresky.hdr")
    mood.build_sky(NT, hdri)
    mood.moon_objects(NT)
    for s in SHOT_DEFS:
        camera(s)
    cams = [tuple(SHOT_DEFS[s][0]) for s in SHOT_DEFS]
    print("[valley] pines cleared near cameras", mood.clear_pines_near(cams))
    print("[valley] trees cleared from views", clear_views(["Pines"]))
    if os.environ.get("DF3_MOOD_FX", "1") == "1":
        mood.build_mist(NT, HERO)
        print("[valley] wisps", mood.build_wisps(NT, HERO, cams))
        print("[valley] lanterns", mood.build_lanterns(NT, HERO))
        print("[valley] violet trees", mood.scatter_violet_trees(veg["jac"], HERO, cams))
        print("[valley] violet trees cleared from views", clear_views(["VioletTrees"], 70.0))
        _, castle_at = mood.build_castle(NT, texset, fog_out)
        print("[valley] Ravencrest at", castle_at)
        hamlet.build_hamlet(NT, texset, fog_out)
        print("[valley] hamlet cliffs", hyper.hamlet_cliffs())
    if os.environ.get("DF3_COVER", "1") == "1":
        x0, x1, z0, z1 = HERO
        X, Z = V.grid(x0, x1, z0, z1, 1.5)
        H = V.height(X, Z)
        radii = {"overview": 160, "meadow": 260, "trail": 200, "hamlet": 180, "lane": 220, "town": 200,
                 "castle": 180, "blood": 180, "falls": 160, "north": 180}
        gcams = [(SHOT_DEFS[s][0][0], SHOT_DEFS[s][0][2], radii.get(s, 180)) for s in SHOT_DEFS]
        hyper.ground_cover(veg, hero, X, Z, H, 1.5, gcams)
        print("[valley] debris", hyper.forest_debris(veg, HERO, [(c[0], c[2]) for c in cams]))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "valley.blend"), compress=True)
    print(f"[valley] built: hero {len(hero.data.vertices)} verts, far {len(far.data.vertices)} verts, rocks {n}")
    return sc


def render(sc, shots):
    import mood
    for s in shots:
        cam = bpy.data.objects["Cam_" + s]
        sc.camera = cam
        bpy.context.view_layer.update()
        mood.aim_moon(sc, cam, MOON.get(s, (0.0, 0.6, 7.0, 60)))
        exr = os.path.join(OUT, f"shot_{s}.exr")
        sc.render.image_settings.file_format = "OPEN_EXR"
        sc.render.image_settings.color_depth = "32"
        sc.render.filepath = exr
        bpy.ops.render.render(write_still=True)
        png = os.path.join(OUT, f"shot_{s}.png")
        mood.post(sc, exr, png)
        print("[valley] rendered", png)


if __name__ == "__main__":
    sc = build()
    if MODE == "render":
        render(sc, SHOTS)
