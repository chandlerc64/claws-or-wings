# vignette.py - the souls-like gothic density target for Dark Fantasy 3 (docs/ART_DIRECTION.md).
# A ruined cloister walk leading to a lit chapel portal, a moonlit graveyard beyond the arcade. Built to show all five
# density layers (structure, break-up, dressing, clutter, decay) in photoreal scanned materials under our palette:
# violet night + big moon, cool teal moonlight, warm amber candles / braziers, mist, violet/magenta only as accents.
#   blender -b --factory-startup --python-exit-code 1 -P vignette.py -- <out_dir> [shots...]
#   shots: cloister courtyard shrine     env: DF3_SAMPLES DF3_RES DF3_EXPOSURE DF3_TEX
# All geometry is ours (procedural); textures are CC0 Poly Haven scans (fetch with art/map/ph_get.py).
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = os.path.join(HERE, "..", "map")
sys.path.insert(0, MAP)
import build_valley as BV  # reset(), NT node helper
import mood as MD          # violet sky, moon, post grade

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else os.path.join(HERE, "out")
SHOTS = argv[1:] or ["cloister", "courtyard", "shrine"]
TEX = os.environ.get("DF3_TEX", "C:/Users/Chandler/df3_dl/ph")
os.makedirs(OUT, exist_ok=True)
NT = BV.NT
rng = random.Random(7)

# layout (Blender units = studs, Z up). The walk runs along +Y.
WALK_W = 14.0          # inner width of the cloister walk (x = -7 .. 7)
BAY = 12.0             # bay length
NBAY = 5               # bays y = 0 .. 60
SPRING = 12.0          # arch springing height
WALL_T = 4.0           # outer wall thickness
YEND = BAY * NBAY      # chapel wall at y = 60
BROKEN_BAY = 2         # the collapsed vault bay (y 24..36)


# ------------------------------------------------------------------ mesh helpers
def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def mesh_ob(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if mat:
        me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


def bm_ob(name, bm, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if mat:
        me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


def bevel(ob, w=0.08, seg=2, angle=40):
    m = ob.modifiers.new("bevel", "BEVEL")
    m.width = w
    m.segments = seg
    m.limit_method = "ANGLE"
    m.angle_limit = math.radians(angle)
    m.harden_normals = False
    return ob


def box(name, size, loc, mat, rot=(0, 0, 0), bw=0.08, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = bm_ob(name, bm, mat)
    ob.location = loc
    ob.rotation_euler = rot
    if bw:
        bevel(ob, bw, seg)
    return ob


def cyl(name, r, h, loc, mat, seg=24, r2=None, rot=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = bm_ob(name, bm, mat, smooth)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def lathe(name, prof, mat, seg=32, loc=(0, 0, 0), smooth=True):
    """prof = [(r, z), ...] bottom to top -> a surface of revolution about Z."""
    verts, faces = [], []
    n = len(prof)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for r, z in prof:
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1):
            faces.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    ob = mesh_ob(name, verts, faces, mat, smooth)
    ob.location = loc
    return ob


def lancet(span, n=14, extra=0.0):
    """Equilateral pointed-arch curve from the left springing to the right springing (x, z), apex at the top.
    extra widens the radius (blunter at > 0)."""
    r = span * (1.0 + extra)
    pts = []
    cL = Vector((r - span / 2, 0))  # centre of the left arc (on the springing line, right of the left springing)
    top = math.acos((0 - cL.x) / r)  # angle where the left arc reaches x = 0
    for i in range(n + 1):
        t = math.pi - (math.pi - top) * i / n
        pts.append((cL.x + r * math.cos(t), r * math.sin(t)))
    right = [(-x, z) for x, z in reversed(pts[:-1])]
    return pts + right


def arch_ring(name, span, depth, thick, mat, loc, rotz=0.0, n=14, extra=0.0, voussoirs=True):
    """A moulded pointed arch ring (inner span, radial thickness, wall depth) in the local XZ plane, centred at loc
    (springing line at loc.z), facing +/-Y. Voussoir joints are cut as small grooves by splitting the ring."""
    inner = lancet(span, n, extra)
    outer = lancet(span + 2 * thick, n, extra)
    verts, faces = [], []
    m = len(inner)
    for (xi, zi), (xo, zo) in zip(inner, outer):
        for y in (-depth / 2, depth / 2):
            verts.append((xi, y, zi))
            verts.append((xo, y, zo))
    # vertex k: 4*i + {0: inner front, 1: outer front, 2: inner back, 3: outer back}
    for i in range(m - 1):
        a, b = 4 * i, 4 * (i + 1)
        faces.append((a + 0, b + 0, b + 1, a + 1))  # front face
        faces.append((a + 3, b + 3, b + 2, a + 2))  # back face
        faces.append((a + 2, b + 2, b + 0, a + 0))  # intrados
        faces.append((a + 1, b + 1, b + 3, a + 3))  # extrados
    faces.append((0, 1, 3, 2))
    e = 4 * (m - 1)
    faces.append((e + 2, e + 3, e + 1, e + 0))
    ob = mesh_ob(name, verts, faces, mat)
    ob.location = loc
    ob.rotation_euler = (0, 0, rotz)
    bevel(ob, 0.07, 2, 30)
    return ob


def displace(ob, strength=0.15, size=0.6, kind="CLOUDS"):
    tex = bpy.data.textures.new(ob.name + "_dtex", kind)
    tex.noise_scale = size
    m = ob.modifiers.new("disp", "DISPLACE")
    m.texture = tex
    m.strength = strength
    m.texture_coords = "GLOBAL"
    m.mid_level = 0.5
    return ob


def subsurf(ob, lv=1):
    m = ob.modifiers.new("sub", "SUBSURF")
    m.levels = lv
    m.render_levels = lv
    return ob


def boolean_cut(target, cutter):
    cutter.hide_render = True
    cutter.display_type = "WIRE"
    cutter.visible_camera = False
    m = target.modifiers.new("cut_" + cutter.name, "BOOLEAN")
    m.operation = "DIFFERENCE"
    m.solver = "EXACT"
    m.object = cutter
    # keep the bevel after the boolean so the cut edges are bevelled too
    for md in list(target.modifiers):
        if md.type == "BEVEL":
            target.modifiers.move(list(target.modifiers).index(md), len(target.modifiers) - 1)
    return target


def arch_prism(name, span, height_below, depth, loc, rotz=0.0, extra=0.0):
    """A solid pointed-arch-shaped prism (for boolean openings): the lancet curve closed down to -height_below."""
    pts = lancet(span, 16, extra)
    pts = [(pts[0][0], -height_below)] + pts + [(pts[-1][0], -height_below)]
    bm = bmesh.new()
    vf = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]
    vb = [bm.verts.new((x, depth / 2, z)) for x, z in pts]
    bm.faces.new(vf)
    bm.faces.new(list(reversed(vb)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vf[i], vf[j], vb[j], vb[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = bm_ob(name, bm)
    ob.location = loc
    ob.rotation_euler = (0, 0, rotz)
    return ob


# ------------------------------------------------------------------ materials
def tex_dir(tid):
    return os.path.join(TEX, tid)


def scan(nt, tid, tile, box=True, rot=0.0, offset=(0, 0, 0)):
    """(colour, roughness, normal-colour, height) sockets from a scanned set, world-space box projection."""
    d = tex_dir(tid)
    vec = nt.coords(tile, rot, offset)
    col = nt.img(os.path.join(d, "Diffuse.jpg"), vec, False, box)
    rough = nt.img(os.path.join(d, "Rough.jpg"), vec, True, box)
    disp = nt.img(os.path.join(d, "Displacement.jpg"), vec, True, box)
    if os.path.exists(os.path.join(d, "AO.jpg")):
        ao = nt.img(os.path.join(d, "AO.jpg"), vec, True, box)
        col = nt.mix_rgb(0.6, col, ao, "MULTIPLY")
    return col, rough, disp


def grade(nt, col, sat=0.55, tint=(0.80, 0.86, 1.0), val=1.0):
    """Pull warm scans toward our cool blue-grey stone."""
    hsv = nt.node("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = sat
    hsv.inputs["Value"].default_value = val
    nt.link(col, hsv.inputs["Color"])
    return nt.mix_rgb(1.0, hsv.outputs[0], tint, "MULTIPLY")


def bsdf_out(nt, col, rough, height, bump=0.5, metal=0.0, spec=0.5, extra_bump=None):
    p = nt.node("ShaderNodeBsdfPrincipled")
    nt.link(col, p.inputs["Base Color"])
    nt._in(p.inputs["Roughness"], rough)
    p.inputs["Metallic"].default_value = metal
    try:
        p.inputs["Specular IOR Level"].default_value = spec
    except Exception:
        pass
    bp = nt.node("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.08
    nt.link(height, bp.inputs["Height"])
    if extra_bump is not None:
        b2 = nt.node("ShaderNodeBump")
        b2.inputs["Strength"].default_value = 0.35
        b2.inputs["Distance"].default_value = 0.03
        nt.link(extra_bump, b2.inputs["Height"])
        nt.link(b2.outputs["Normal"], bp.inputs["Normal"])
    nt.link(bp.outputs["Normal"], p.inputs["Normal"])
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(p.outputs[0], o.inputs["Surface"])
    return p


def decay_layers(nt, col, rough, height, moss_amt=1.0, grime=1.0, wet=1.0):
    """The decay layer every stone surface gets: grime streaks from ledges, wet dark base, teal moss on up-facing
    and shaded low faces, lichen spots. All from world position + normal, so it works on any stone object."""
    geo = nt.node("ShaderNodeNewGeometry")
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(geo.outputs["Position"], sep.inputs[0])
    nsep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(geo.outputs["Normal"], nsep.inputs[0])
    z = sep.outputs[2]
    # grime streaks: noise stretched vertically (x/y fine, z coarse)
    mp = nt.node("ShaderNodeMapping")
    nt.link(geo.outputs["Position"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (1.6, 1.6, 0.07)
    streak = nt.noise(1.0, 6.0, mp.outputs[0])
    st = nt.maprange(streak, 0.45, 0.75)
    st = nt.math("MULTIPLY", st, grime * 0.55)
    col = nt.mix_rgb(st, col, (0.05, 0.05, 0.055))
    # wet dark base 0..2.2 studs, glossier
    wetm = nt.maprange(z, 2.2, 0.0)
    wetm = nt.math("MULTIPLY", wetm, nt.maprange(nt.noise(0.7, 4.0), 0.3, 0.7, 0.6, 1.0))
    wetm = nt.math("MULTIPLY", wetm, wet)
    col = nt.mix_rgb(nt.math("MULTIPLY", wetm, 0.55), col, (0.0, 0.0, 0.0))
    rough = nt.mix_f(nt.math("MULTIPLY", wetm, 0.7), rough, 0.25)
    # moss: up-facing + low + noise, height-blended so it sits in the crevices first
    up = nt.maprange(nsep.outputs[2], 0.25, 0.85)
    low = nt.maprange(z, 6.0, 0.0, 0.15, 0.8)
    mm = nt.math("MAXIMUM", up, low)
    mn = nt.maprange(nt.noise(0.35, 6.0), 0.38, 0.66)
    mm = nt.math("MULTIPLY", mm, mn)
    mm = nt.math("ADD", mm, nt.math("MULTIPLY", nt.math("SUBTRACT", 0.5, height), 0.8))
    mm = nt.maprange(nt.math("MULTIPLY", mm, moss_amt), 0.45, 0.75)
    mcol, mrough, mdisp = scan(nt, "mossy_rock", 3.0)
    mcol = nt.mix_rgb(1.0, mcol, (0.55, 1.05, 0.90), "MULTIPLY")  # push the moss teal (#2F8F6A)
    col = nt.mix_rgb(mm, col, mcol)
    rough = nt.mix_f(mm, rough, 0.85)
    height = nt.mix_f(mm, height, nt.math("ADD", mdisp, 0.15))
    # lichen spots on tops
    lich = nt.maprange(nt.noise(2.8, 2.0), 0.66, 0.74)
    lich = nt.math("MULTIPLY", lich, up)
    col = nt.mix_rgb(nt.math("MULTIPLY", lich, 0.6), col, (0.42, 0.45, 0.36))
    return col, rough, height


def stone_material(name, tid, tile, sat=0.5, tint=(0.78, 0.84, 1.0), val=0.9, moss=1.0, grime=1.0):
    m = bpy.data.materials.new(name)
    nt = NT(m)
    col, rough, h = scan(nt, tid, tile)
    col = grade(nt, col, sat, tint, val)
    rough = nt.maprange(rough, 0.0, 1.0, 0.55, 0.95)
    chips = nt.noise(1.8, 8.0)
    col, rough, h = decay_layers(nt, col, rough, h, moss, grime)
    bsdf_out(nt, col, rough, h, 0.9, extra_bump=chips)
    return m


def floor_material():
    m = bpy.data.materials.new("Floor")
    nt = NT(m)
    col, rough, h = scan(nt, "cobblestone_floor_13", 7.0)
    col = grade(nt, col, 0.45, (0.80, 0.86, 1.0), 0.75)
    geo = nt.node("ShaderNodeNewGeometry")
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(geo.outputs["Position"], sep.inputs[0])
    # dead leaves + dirt drift against the walls and pillars (clutter hugs edges, the middle stays readable)
    ax = nt.math("ABSOLUTE", sep.outputs[0])
    edge = nt.maprange(ax, 3.5, 6.8)
    edge = nt.math("MULTIPLY", edge, nt.maprange(nt.noise(0.22, 5.0), 0.3, 0.7, 0.4, 1.3))
    lcol, lrough, lh = scan(nt, "dry_decay_leaves", 4.0, box=False)
    lcol = grade(nt, lcol, 0.7, (0.85, 0.80, 0.85), 0.8)
    f = nt.maprange(nt.math("ADD", edge, nt.math("MULTIPLY", nt.math("SUBTRACT", lh, h), 0.6)), 0.55, 0.8)
    col = nt.mix_rgb(f, col, lcol)
    rough = nt.mix_f(f, rough, lrough)
    h = nt.mix_f(f, h, nt.math("ADD", lh, 0.2))
    # puddles in the low joints, mirror-ish, picking up moonlight
    pud = nt.maprange(nt.noise(0.12, 3.0), 0.6, 0.68)
    pud = nt.math("MULTIPLY", pud, nt.maprange(h, 0.45, 0.25))
    pud = nt.math("MULTIPLY", pud, nt.math("SUBTRACT", 1.0, f))
    col = nt.mix_rgb(nt.math("MULTIPLY", pud, 0.7), col, (0.01, 0.012, 0.02))
    rough = nt.mix_f(pud, nt.maprange(rough, 0, 1, 0.45, 0.95), 0.05)
    col, rough, h = decay_layers(nt, col, rough, h, moss_amt=0.55, grime=0.0, wet=0.4)
    bsdf_out(nt, col, rough, h, 0.8)
    return m


def ground_material():
    m = bpy.data.materials.new("Ground")
    nt = NT(m)
    g = scan(nt, "leafy_grass", 6.0, box=False)
    gcol = grade(nt, g[0], 0.55, (0.62, 0.80, 0.78), 0.55)
    d = scan(nt, "forest_ground_04", 5.0, box=False)
    dcol = grade(nt, d[0], 0.6, (0.75, 0.75, 0.85), 0.6)
    f = nt.maprange(nt.math("ADD", nt.noise(0.08, 5.0), nt.math("MULTIPLY", nt.math("SUBTRACT", d[2], g[2]), 0.5)), 0.45, 0.6)
    col = nt.mix_rgb(f, gcol, dcol)
    rough = nt.mix_f(f, g[1], d[1])
    h = nt.mix_f(f, g[2], d[2])
    bsdf_out(nt, col, nt.maprange(rough, 0, 1, 0.6, 1.0), h, 0.6)
    return m


def iron_material():
    m = bpy.data.materials.new("Iron")
    nt = NT(m)
    col, rough, h = scan(nt, "rusty_metal_02", 2.5)
    # blackened iron with rust only in patches (the scan is very orange): darken + keep rust in the cavities
    hsv = nt.node("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.75
    hsv.inputs["Value"].default_value = 0.35
    nt.link(col, hsv.inputs["Color"])
    blk = nt.mix_rgb(nt.maprange(h, 0.35, 0.6), hsv.outputs[0], (0.025, 0.025, 0.03))
    p = bsdf_out(nt, blk, nt.maprange(rough, 0, 1, 0.45, 0.9), h, 0.6, metal=0.55)
    return m


def wood_material():
    m = bpy.data.materials.new("Wood")
    nt = NT(m)
    col, rough, h = scan(nt, "weathered_planks", 5.0)
    col = grade(nt, col, 0.55, (0.85, 0.82, 0.85), 0.7)
    col, rough, h = decay_layers(nt, col, rough, h, moss_amt=0.6, grime=0.6)
    bsdf_out(nt, col, nt.maprange(rough, 0, 1, 0.55, 0.95), h, 0.7)
    return m


def cloth_material():
    m = bpy.data.materials.new("Banner")
    nt = NT(m)
    col, rough, h = scan(nt, "quatrefoil_jacquard_fabric", 2.0, box=True)
    # faded wine-violet with dirt rising from the hem
    col = nt.mix_rgb(1.0, col, (0.55, 0.22, 0.62), "MULTIPLY")
    col = grade(nt, col, 0.7, (1, 1, 1), 0.55)
    uv = nt.node("ShaderNodeTexCoord")
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(uv.outputs["UV"], sep.inputs[0])
    dirt = nt.maprange(sep.outputs[1], 0.35, 0.0)
    col = nt.mix_rgb(nt.math("MULTIPLY", dirt, 0.7), col, (0.05, 0.04, 0.035))
    # torn hem + holes: alpha from noise on the bottom edge
    torn = nt.math("SUBTRACT", sep.outputs[1], nt.math("MULTIPLY", nt.noise(9.0, 6.0, uv.outputs["UV"]), 0.22))
    holes = nt.maprange(nt.noise(5.0, 3.0, uv.outputs["UV"]), 0.70, 0.66)
    alpha = nt.math("MULTIPLY", nt.math("GREATER_THAN", torn, 0.02), holes)
    p = nt.node("ShaderNodeBsdfPrincipled")
    nt.link(col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.92
    p.inputs["Sheen Weight"].default_value = 0.3
    nt.link(alpha, p.inputs["Alpha"])
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(p.outputs[0], o.inputs["Surface"])
    return m


def wax_material():
    m = bpy.data.materials.new("Wax")
    nt = NT(m)
    p = nt.node("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (0.50, 0.42, 0.28, 1)
    p.inputs["Roughness"].default_value = 0.45
    p.inputs["Subsurface Weight"].default_value = 0.6
    p.inputs["Subsurface Radius"].default_value = (0.4, 0.25, 0.12)
    p.inputs["Subsurface Scale"].default_value = 0.25
    dirt = nt.maprange(nt.noise(3.0, 4.0), 0.4, 0.7)
    nt.link(nt.mix_rgb(nt.math("MULTIPLY", dirt, 0.6), (0.52, 0.43, 0.28), (0.20, 0.16, 0.10)), p.inputs["Base Color"])
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(p.outputs[0], o.inputs["Surface"])
    return m


def emit_material(name, color, strength):
    m = bpy.data.materials.new(name)
    nt = NT(m)
    em = nt.node("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(em.outputs[0], o.inputs["Surface"])
    return m


def fire_material():
    """Flame: emission graded white-yellow core -> orange edge by facing, no shadows."""
    m = bpy.data.materials.new("Fire")
    nt = NT(m)
    lw = nt.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    c = nt.mix_rgb(lw.outputs["Facing"], (1.0, 0.82, 0.45), (1.0, 0.32, 0.05))
    em = nt.node("ShaderNodeEmission")
    nt.link(c, em.inputs["Color"])
    nt.link(nt.maprange(lw.outputs["Facing"], 0.0, 1.0, 14.0, 3.0), em.inputs["Strength"])
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(em.outputs[0], o.inputs["Surface"])
    return m


def warm_light(name, loc, energy, radius=0.15, color=(1.0, 0.52, 0.20)):
    lt = bpy.data.lights.new(name, "POINT")
    lt.energy = energy * float(os.environ.get("DF3_WARM", "0.6"))
    lt.color = color
    lt.shadow_soft_size = radius
    ob = link(bpy.data.objects.new(name, lt))
    ob.location = loc
    return ob


# ------------------------------------------------------------------ architecture
def pillar(name, x, y, mat, h=SPRING):
    """Clustered gothic pier: plinth + moulded base, a core with four engaged shafts, a foliate-ish capital."""
    parts = []
    parts.append(box(name + "_plinth", (3.4, 3.4, 1.0), (x, y, 0.5), mat))
    parts.append(lathe(name + "_base", [(1.75, 1.0), (1.75, 1.25), (1.55, 1.45), (1.45, 1.75), (1.6, 1.95), (1.35, 2.2)], mat, 32, (x, y, 0)))
    parts.append(cyl(name + "_core", 1.05, h - 3.4, (x, y, 2.2 + (h - 3.4) / 2), mat, 24))
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        parts.append(cyl(name + f"_shaft{i}", 0.42, h - 3.4, (x + 1.05 * math.cos(a), y + 1.05 * math.sin(a), 2.2 + (h - 3.4) / 2), mat, 16))
    for i in range(4):  # thin fillet shafts on the axes
        a = i * math.pi / 2
        parts.append(cyl(name + f"_fil{i}", 0.22, h - 3.4, (x + 1.15 * math.cos(a), y + 1.15 * math.sin(a), 2.2 + (h - 3.4) / 2), mat, 10))
    cap = lathe(name + "_cap", [(1.35, h - 1.2), (1.45, h - 1.0), (1.55, h - 0.6), (1.95, h - 0.2), (1.95, h)], mat, 32, (x, y, 0))
    displace(cap, 0.12, 0.25)
    parts.append(cap)
    parts.append(box(name + "_abacus", (4.2, 4.2, 0.6), (x, y, h + 0.3), mat))
    return parts


def build_architecture(M):
    st, ash, wall = M["ashlar"], M["ashlar"], M["wall"]
    xL, xR = -WALK_W / 2, WALK_W / 2
    # floor of the walk + a raised chapel landing
    box("WalkFloor", (WALK_W + 2, YEND + 6, 1.0), (0, YEND / 2 - 3, -0.5), M["floor"], bw=0)
    # arcade piers on the courtyard side, wall shafts (half piers) on the solid side
    piers = []
    for i in range(NBAY + 1):
        y = i * BAY
        piers += pillar(f"PierL{i}", xL, y, ash)
        # engaged half-pier against the right wall
        for p in pillar(f"PierR{i}", xR + 0.6, y, ash):
            piers.append(p)
    # right (solid) wall with a lancet niche in every bay and a string course + plinth
    rw = box("WallR", (WALL_T, YEND + 4, 34.0), (xR + WALL_T / 2 + 0.9, YEND / 2, 17.0), wall, bw=0.1)
    for i in range(NBAY):
        yc = i * BAY + BAY / 2
        cut = arch_prism(f"NicheCut{i}", 6.0, 4.5, 3.0, (xR + 1.6, yc, 7.0), rotz=math.pi / 2)
        boolean_cut(rw, cut)
        # niche sill + hood moulding
        box(f"NicheSill{i}", (2.2, 7.0, 0.5), (xR + 1.5, yc, 2.3), ash)
        arch_ring(f"NicheHood{i}", 6.4, 0.6, 0.55, ash, (xR + 0.8, yc, 7.0), rotz=math.pi / 2)
    box("WallR_plinth", (1.2, YEND + 4, 1.6), (xR + 1.1, YEND / 2, 0.8), ash)
    box("WallR_string", (1.0, YEND + 4, 0.6), (xR + 1.1, YEND / 2, SPRING + 0.3), ash)
    # courtyard parapet between piers (cloister dwarf wall), one section broken
    for i in range(NBAY):
        y0, y1 = i * BAY + 1.9, (i + 1) * BAY - 1.9
        L = y1 - y0
        if i == BROKEN_BAY:
            box(f"Parapet{i}a", (2.2, L * 0.35, 2.6), (xL, y0 + L * 0.175, 1.3), st)
            ob = box(f"Parapet{i}b", (2.2, L * 0.25, 1.4), (xL, y1 - L * 0.125, 0.7), st)
        else:
            box(f"Parapet{i}", (2.2, L, 2.6), (xL, (y0 + y1) / 2, 1.3), st)
            box(f"ParapetCap{i}", (2.8, L, 0.45), (xL, (y0 + y1) / 2, 2.8), ash)
    # arcade arches (courtyard side) + transverse arches across the walk + wall above the arcade
    for i in range(NBAY):
        yc = i * BAY + BAY / 2
        arch_ring(f"ArcadeArch{i}", BAY - 4.2, 2.6, 1.3, ash, (xL, yc, SPRING + 0.6), rotz=math.pi / 2)
    for i in range(NBAY + 1):
        if i == BROKEN_BAY + 1:
            continue  # this transverse arch fell with the vault
        arch_ring(f"Transverse{i}", WALK_W - 1.6, 1.6, 1.1, ash, (0, i * BAY, SPRING + 0.6))
    # upper courtyard wall above the arcade: solid with lancet clerestory openings, battlements on top
    uw = box("WallL_upper", (2.6, YEND + 4, 18.0), (xL, YEND / 2, SPRING + 0.6 + 9.0 + 4.5), wall, bw=0.1)
    for i in range(NBAY):
        yc = i * BAY + BAY / 2
        cut = arch_prism(f"ArcCut{i}", BAY - 4.2, 14.0, 4.0, (xL, yc, SPRING + 0.6), rotz=math.pi / 2)
        boolean_cut(uw, cut)
    uw.location.z = SPRING + 0.6 + 9.0  # wall spans springing .. springing + 18
    for k in range(int((YEND + 4) / 3)):
        if k % 2 == 0:
            box(f"Merlon{k}", (2.8, 1.8, 2.2), (xL, -2 + k * 3 + 0.9, SPRING + 0.6 + 18.0 + 1.1), ash)
    # buttresses on the courtyard face (stepped), one per pier
    for i in range(NBAY + 1):
        y = i * BAY
        box(f"Buttress{i}_a", (4.0, 2.4, 14.0), (xL - 2.2 - 2.0, y, 7.0), st)
        box(f"Buttress{i}_b", (3.0, 2.2, 8.0), (xL - 2.2 - 1.5, y, 18.0), st, rot=(0, math.radians(-8), 0))
        box(f"Buttress{i}_cap", (3.4, 2.6, 0.6), (xL - 2.2 - 2.0, y, 14.2), ash)
        pin = cyl(f"Pinnacle{i}", 0.9, 5.0, (xL - 2.2 - 1.5, y, 24.5), ash, 4, r2=0.05, rot=(0, 0, math.pi / 4), smooth=False)
    build_vault(M)
    build_portal(M)


def build_vault(M):
    """Quadripartite ribbed vault per bay: pointed webs (barrel + cross barrel), diagonal ribs, ridge rib, bosses.
    The BROKEN_BAY lost its webs and most ribs: you see the moonlit sky and the rib stubs."""
    ash, wall = M["ashlar"], M["vault"]
    span = WALK_W - 1.6
    top = SPRING + 0.6
    for i in range(NBAY):
        y0 = i * BAY
        yc = y0 + BAY / 2
        broken = i == BROKEN_BAY
        # web: pointed barrel along Y (solidified) - drawn as a strip of quads following the lancet
        prof = lancet(span + 2.2, 12)
        verts, faces = [], []
        m = len(prof)
        for yy in (y0, y0 + BAY):
            for x, z in prof:
                verts.append((x, yy, top + z))
        for k in range(m - 1):
            faces.append((k, k + 1, m + k + 1, m + k))
        if not broken:
            web = mesh_ob(f"VaultWeb{i}", verts, faces, wall)
            so = web.modifiers.new("sol", "SOLIDIFY")
            so.thickness = 1.2
        else:
            # two ragged fragments of web still clinging near the springing
            fv = [v for v in verts]
            web = mesh_ob(f"VaultWebFrag{i}", verts, faces[:3] + faces[-3:], wall)
            so = web.modifiers.new("sol", "SOLIDIFY")
            so.thickness = 1.2
            displace(web, 0.6, 0.8)
        # diagonal ribs (curves with a diamond section)
        for sgn in (1, -1):
            if broken and sgn == -1:
                continue
            cu = bpy.data.curves.new(f"Rib{i}_{sgn}", "CURVE")
            cu.dimensions = "3D"
            cu.bevel_depth = 0.42
            cu.bevel_resolution = 0
            sp = cu.splines.new("POLY")
            pts = lancet(math.hypot(span, BAY) * 0.98, 14, extra=-0.3)  # blunter: diagonal ribs meet the web apex
            if broken:
                pts = pts[:5]  # a stub
            sp.points.add(len(pts) - 1)
            d = Vector((span, sgn * BAY)).normalized()
            for k, (s, z) in enumerate(pts):
                sp.points[k].co = (d.x * s, yc + d.y * s, top + z, 1)
            ob = link(bpy.data.objects.new(f"Rib{i}_{sgn}", cu))
            ob.data.materials.append(ash)
        if not broken:
            apex = lancet(math.hypot(span, BAY) * 0.98, 14, extra=-0.3)[14][1]
            boss = cyl(f"Boss{i}", 0.9, 0.9, (0, yc, top + apex - 0.2), ash, 12)
            displace(boss, 0.2, 0.2)


def build_portal(M):
    """Chapel end wall: a deep, moulded portal (5 stepped orders), oak doors ajar with warm light inside, tympanum,
    a big lancet window with tracery above."""
    ash, wall = M["ashlar"], M["wall"]
    y = YEND
    ew = box("EndWall", (WALK_W + 10, 5.0, 40.0), (0, y + 2.5, 20.0), wall, bw=0.1)
    cut = arch_prism("PortalCut", 7.0, 9.0, 8.0, (0, y + 2.5, 9.0))
    boolean_cut(ew, cut)
    for k in range(5):  # stepped orders
        s = 7.0 + 1.3 * (k + 1)
        arch_ring(f"PortalOrder{k}", s - 1.3, 1.2, 0.65, ash, (0, y + 0.2 - k * 0.0 - 0.6 * (4 - k) * 0.25, 9.0))
        cyl(f"PortalJambL{k}", 0.32, 9.0, (-(s / 2) + 0.3, y - 0.3, 4.5), ash, 12)
        cyl(f"PortalJambR{k}", 0.32, 9.0, ((s / 2) - 0.3, y - 0.3, 4.5), ash, 12)
    # steps up to the portal
    for k in range(3):
        box(f"Step{k}", (13.0 - k * 1.2, 2.2, 0.6), (0, y - 3.6 + k * 1.2, 0.3 + k * 0.6), ash)
    # doors (two leaves, one ajar) with iron straps and studs
    for side, ang in ((-1, math.radians(12)), (1, math.radians(-55))):  # both leaves swing inward
        piv = bpy.data.objects.new(f"DoorPivot{side}", None)
        link(piv)
        piv.location = (side * 3.4, y + 1.6, 1.8)
        piv.rotation_euler = (0, 0, ang)
        d = box(f"Door{side}", (3.4, 0.4, 13.0), (-side * 1.7, 0, 6.5 - 1.8 + 1.8), M["wood"], bw=0.04)
        d.parent = piv
        for k in range(4):
            s = box(f"Strap{side}_{k}", (3.0, 0.12, 0.35), (-side * 1.6, -0.25, 1.5 + k * 2.6), M["iron"], bw=0.02)
            s.parent = piv
    # the door cut-off top is hidden by the arch; warm interior light spilling out
    warm_light("ChapelInterior", (0, y + 9.0, 6.0), 9000, 3.0)
    # the chapel room behind the portal: an inward-facing shell, open at the front so the doorway sees in
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((14.0, 12.0, 16.0)), verts=bm.verts)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y < -0.9], context="FACES")
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    room = bm_ob("ChapelInner", bm, M["ashlar"])
    room.location = (0, y + 11.0, 8.0)
    candle_cluster("ChapelAltarCandles", 0, y + 15.5, 0.0, M, n=20, spread=1.6, light=400)
    # lancet window with tracery high above the portal (lit from inside: faint amber glass)
    wcut = arch_prism("WindowCut", 6.0, 6.0, 8.0, (0, y + 2.5, 28.0))
    boolean_cut(ew, wcut)
    arch_ring("WindowRing", 6.0, 1.6, 0.7, ash, (0, y + 0.3, 28.0))
    cyl("Mullion", 0.25, 9.0, (0, y + 2.5, 26.5), ash, 8)
    for sx in (-1.5, 1.5):
        arch_ring(f"Tracery{sx}", 2.6, 0.5, 0.25, ash, (sx, y + 2.5, 28.4))
    glass = box("WindowGlass", (6.2, 0.1, 12.0), (0, y + 3.2, 27.0), emit_material("Glass", (1.0, 0.55, 0.22), 0.6), bw=0)


# ------------------------------------------------------------------ dressing
def candle_cluster(name, x, y, z, M, n=9, spread=0.9, light=250.0):
    """Candles of mixed heights drowning in their own wax: drips, a wax pool, flames, one light."""
    wax, fire = M["wax"], M["fire"]
    pool = cyl(name + "_pool", spread * 1.2, 0.06, (x, y, z + 0.03), wax, 32)
    subsurf(pool, 2)
    displace(pool, 0.08, 0.12)  # an irregular, lumpy wax pool, not a disc
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = spread * math.sqrt(rng.random())
        cx, cy = x + r * math.cos(a), y + r * math.sin(a)
        h = rng.choice([0.12, 0.2, 0.3, 0.45, 0.6, 0.8])
        rad = rng.uniform(0.06, 0.12)
        c = cyl(f"{name}_c{k}", rad, h, (cx, cy, z + h / 2), wax, 12)
        c.rotation_euler = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 0)
        for j in range(rng.randint(2, 5)):  # drips
            da = rng.uniform(0, 2 * math.pi)
            dl = rng.uniform(0.15, h * 0.8)
            dr = cyl(f"{name}_d{k}_{j}", 0.028, dl, (cx + rad * math.cos(da), cy + rad * math.sin(da), z + h - dl / 2), wax, 6, r2=0.045)
            blob = cyl(f"{name}_b{k}_{j}", 0.05, 0.05, (cx + (rad + 0.01) * math.cos(da), cy + (rad + 0.01) * math.sin(da), z + h - dl), wax, 6)
        if rng.random() < 0.8:  # lit
            fl = bpy.data.meshes.new(f"{name}_f{k}")
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0)
            bm.to_mesh(fl)
            bm.free()
            fo = link(bpy.data.objects.new(f"{name}_f{k}", fl))
            fo.data.materials.append(fire)
            fo.scale = (0.035, 0.035, 0.10)
            fo.location = (cx, cy, z + h + 0.11)
            fo.visible_shadow = False
    warm_light(name + "_light", (x, y, z + 1.6), light, 0.35)


def brazier(name, x, y, M, light=2500.0):
    iron, fire = M["iron"], M["fire"]
    bowl = lathe(name + "_bowl", [(0.2, 0.0), (0.9, 0.15), (1.5, 0.6), (1.7, 1.1), (1.75, 1.15), (1.6, 1.0), (0.3, 0.3)], iron, 28, (x, y, 3.2))
    for k in range(3):
        a = k * 2 * math.pi / 3
        leg = cyl(f"{name}_leg{k}", 0.1, 3.6, (x + 0.9 * math.cos(a), y + 0.9 * math.sin(a), 1.7), iron, 8)
        leg.rotation_euler = (math.radians(14) * math.sin(a), -math.radians(14) * math.cos(a), 0)
    for k in range(7):  # flame tongues
        fl = bpy.data.meshes.new(f"{name}_fl{k}")
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0)
        bm.to_mesh(fl)
        bm.free()
        fo = link(bpy.data.objects.new(f"{name}_fl{k}", fl))
        fo.data.materials.append(fire)
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, 0.8)
        hh = rng.uniform(0.9, 2.2)
        fo.scale = (rng.uniform(0.25, 0.45), rng.uniform(0.25, 0.45), hh)
        fo.location = (x + r * math.cos(a), y + r * math.sin(a), 4.3 + hh * 0.6)
        fo.rotation_euler = (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0)
        fo.visible_shadow = False
    for k in range(10):  # embers / coals
        e = cyl(f"{name}_coal{k}", rng.uniform(0.15, 0.3), 0.2, (x + rng.uniform(-0.9, 0.9), y + rng.uniform(-0.9, 0.9), 4.2), M["ember"], 6)
    warm_light(name + "_light", (x, y, 5.6), light, 0.8)


def hooded_statue(name, x, y, z, M, rotz=0.0, s=1.0):
    """A robed knight-saint, head bowed under a deep hood, both hands resting on the pommel of a sword planted point
    down in front: a draped robe with real vertical folds, shoulders, sleeves, the face lost in the hood's shadow.
    Built facing -Y around the origin, then parented to a pivot at (x, y, z) turned by rotz."""
    st = M["statue"]
    piv = link(bpy.data.objects.new(name, None))
    parts = []
    # robe: rings of (radius, height), each pushed in/out by drapery folds that deepen toward the hem
    prof = [(1.30, 0.0), (1.34, 0.35), (1.18, 1.4), (1.02, 2.6), (0.96, 3.4), (1.02, 3.9), (1.18, 4.35), (1.12, 4.6),
            (0.80, 4.85), (0.42, 5.05), (0.0, 5.1)]
    seg = 64
    verts, faces = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for r, h in prof:
            depth = max(0.0, 1.0 - h / 4.2)
            fold = 0.075 * math.sin(9 * a + 1.7 * math.sin(h * 0.9)) + 0.035 * math.sin(21 * a + h)
            fold *= 0.35 + 0.9 * depth
            sq = 1.0 - 0.18 * abs(math.sin(a))  # a little flatter side to side than front to back
            rr = r * (1 + fold) * s
            verts.append((rr * math.cos(a) * sq * 1.08, rr * math.sin(a), h * s))
    n = len(prof)
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1):
            faces.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    robe = mesh_ob(name + "_robe", verts, faces, st, True)
    subsurf(robe, 1)
    parts.append(robe)
    # sleeves: from each shoulder down and forward to the hands on the pommel
    hands_at = Vector((0, -1.05 * s, 3.55 * s))
    for sx in (-1, 1):
        sh = Vector((sx * 0.95 * s, -0.1 * s, 4.45 * s))
        el = Vector((sx * 0.75 * s, -0.55 * s, 3.55 * s))
        for p0, p1, r0, r1 in ((sh, el, 0.36, 0.32), (el, hands_at + Vector((sx * 0.22 * s, 0, 0)), 0.32, 0.42)):
            d = p1 - p0
            c = cyl(f"{name}_sleeve{sx}_{int(r0*100)}", r0 * s, d.length, (0, 0, 0), st, 16, r2=r1 * s)
            c.location = (p0 + p1) / 2
            c.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
            parts.append(c)
    hands = bpy.data.meshes.new(name + "_hands")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.3 * s)
    bm.to_mesh(hands)
    bm.free()
    ho_ = link(bpy.data.objects.new(name + "_hands", hands))
    ho_.data.materials.append(st)
    ho_.scale = (1.5, 1.0, 0.9)
    ho_.location = hands_at + Vector((0, -0.1 * s, 0.05 * s))
    parts.append(ho_)
    # the sword: pommel under the hands, crossguard, a long blade into the plinth
    sw = M["statue"]
    parts.append(cyl(name + "_pommel", 0.16 * s, 0.22 * s, hands_at + Vector((0, -0.12 * s, 0.32 * s)), sw, 10))
    parts.append(cyl(name + "_grip", 0.08 * s, 0.9 * s, hands_at + Vector((0, -0.12 * s, -0.25 * s)), sw, 8))
    parts.append(box(name + "_guard", (1.5 * s, 0.18 * s, 0.18 * s), hands_at + Vector((0, -0.12 * s, -0.72 * s)), sw, bw=0.03))
    blade = box(name + "_blade", (0.34 * s, 0.07 * s, 2.95 * s), hands_at + Vector((0, -0.12 * s, -0.72 * s - 1.5 * s)), sw, bw=0.02)
    parts.append(blade)
    # hood: a deep cowl - a sphere with the face opening cut, pulled forward and down over a shadowed head
    hood = bpy.data.meshes.new(name + "_hood")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=0.72 * s)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.30 * s and -0.55 * s < v.co.z < 0.38 * s and abs(v.co.x) < 0.48 * s], context="VERTS")
    for v in bm.verts:  # the cowl drapes down the back onto the shoulders
        if v.co.z < 0:
            v.co.z *= 1.6
            v.co.x *= 1.15
            v.co.y *= 1.1
    bm.to_mesh(hood)
    bm.free()
    hob = link(bpy.data.objects.new(name + "_hood", hood))
    hob.data.materials.append(st)
    hob.data.polygons.foreach_set("use_smooth", [True] * len(hob.data.polygons))
    so = hob.modifiers.new("sol", "SOLIDIFY")
    so.thickness = 0.13 * s
    hob.location = (0, -0.15 * s, 5.45 * s)
    hob.rotation_euler = (math.radians(24), 0, 0)  # bowed
    parts.append(hob)
    face = bpy.data.meshes.new(name + "_head")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=0.46 * s)
    bm.to_mesh(face)
    bm.free()
    fo = link(bpy.data.objects.new(name + "_head", face))
    fo.data.materials.append(st)
    fo.location = (0, -0.05 * s, 5.35 * s)
    fo.scale = (0.9, 1.0, 1.1)
    parts.append(fo)
    parts.append(box(name + "_plinth", (3.0 * s, 3.0 * s, 0.8), (0, 0, -0.4), M["ashlar"]))
    parts.append(box(name + "_plinthcap", (3.3 * s, 3.3 * s, 0.25), (0, 0, -0.05), M["ashlar"]))
    for p in parts:
        p.parent = piv
    piv.location = (x, y, z)
    piv.rotation_euler = (0, 0, rotz)
    return piv


def gravestone(name, x, y, M, kind, rot, tilt, sink, s=1.0):
    st = M["grave"]
    if kind == "slab":  # rounded-top slab
        w, h, t = rng.uniform(1.6, 2.4) * s, rng.uniform(2.6, 3.8) * s, 0.45 * s
        prof = [(-w / 2, 0), (w / 2, 0)] + [(w / 2 * math.cos(a), h - w / 2 + w / 2 * math.sin(a)) for a in np.linspace(0, math.pi, 12)] + [(-w / 2, 0)]
        prof = prof[:-1]
        bm = bmesh.new()
        f = [bm.verts.new((px, -t / 2, pz)) for px, pz in prof]
        b = [bm.verts.new((px, t / 2, pz)) for px, pz in prof]
        bm.faces.new(f)
        bm.faces.new(list(reversed(b)))
        n = len(prof)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((f[i], f[j], b[j], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = bm_ob(name, bm, st)
        bevel(ob, 0.05, 2, 30)
        displace(ob, 0.06, 0.3)
    elif kind == "cross":
        ob = box(name, (0.5 * s, 0.45 * s, 4.0 * s), (0, 0, 2.0 * s), st)
        arm = box(name + "_arm", (2.2 * s, 0.45 * s, 0.5 * s), (0, 0, 2.9 * s), st)
        arm.parent = ob
        arm.location = (0, 0, 0.9 * s)
        base = box(name + "_base", (1.4 * s, 1.0 * s, 0.6 * s), (0, 0, -1.9 * s), st)
        base.parent = ob
    else:  # broken stump
        ob = box(name, (1.9 * s, 0.5 * s, 1.4 * s), (0, 0, 0.7 * s), st)
        displace(ob, 0.15, 0.25)
    ob.location = (x, y, ob.location.z - sink)
    ob.rotation_euler = (tilt[0], tilt[1], rot)
    return ob


def rubble(name, x, y, z, M, n=30, r=3.0, smin=0.2, smax=1.6, mat=None):
    mat = mat or M["ashlar"]
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi)
        d = r * math.sqrt(rng.random())
        sz = smin + (smax - smin) * rng.random() ** 2.5
        dims = (sz * rng.uniform(0.8, 1.6), sz * rng.uniform(0.6, 1.2), sz * rng.uniform(0.4, 0.9))
        pz = z + dims[2] * 0.3 + (r - d) / r * (smax * 0.6)  # heaped toward the middle
        ob = box(f"{name}_{k}", dims, (x + d * math.cos(a), y + d * math.sin(a), pz), mat,
                 rot=(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0, math.pi)), bw=min(0.08, sz * 0.15), seg=1)
        if sz > 0.6:
            displace(ob, 0.06, 0.2)


def chain(name, top, length, M, link_len=0.45):
    iron = M["iron"]
    n = int(length / (link_len * 0.82))
    for k in range(n):
        bm = bmesh.new()
        # torus link via bmesh: ring of small circles
        segs, rs = 12, 6
        R, r = link_len * 0.32, 0.055
        vs = []
        for i in range(segs):
            u = 2 * math.pi * i / segs
            for j in range(rs):
                v = 2 * math.pi * j / rs
                px = (R + r * math.cos(v)) * math.cos(u) * 1.0
                pz = (R * 1.5 + r * math.cos(v)) * math.sin(u)
                py = r * math.sin(v)
                vs.append(bm.verts.new((px, py, pz)))
        for i in range(segs):
            for j in range(rs):
                a = vs[i * rs + j]
                b = vs[((i + 1) % segs) * rs + j]
                c = vs[((i + 1) % segs) * rs + (j + 1) % rs]
                d = vs[i * rs + (j + 1) % rs]
                bm.faces.new((a, b, c, d))
        ob = bm_ob(f"{name}_{k}", bm, iron, True)
        ob.location = (top[0], top[1], top[2] - k * link_len * 0.82)
        ob.rotation_euler = (0, 0, (math.pi / 2) * (k % 2))


def gibbet_cage(name, x, y, ztop, M):
    """A hanging iron cage (empty, door open) on a chain from the vault."""
    iron = M["iron"]
    chain(name + "_chain", (x, y, ztop), 5.0, M)
    zc = ztop - 5.4
    for k in range(10):
        a = k * 2 * math.pi / 10
        cyl(f"{name}_bar{k}", 0.06, 4.4, (x + 1.0 * math.cos(a), y + 1.0 * math.sin(a), zc - 2.2), iron, 6)
    for zz in (zc, zc - 4.4, zc - 2.2):
        ring = lathe(f"{name}_ring{zz:.1f}", [(0.95, zz - 0.06), (1.08, zz - 0.06), (1.08, zz + 0.06), (0.95, zz + 0.06)], iron, 24, (x, y, 0), smooth=True)
    cyl(name + "_floor", 1.0, 0.1, (x, y, zc - 4.4), iron, 20)
    cyl(name + "_dome", 1.05, 0.9, (x, y, zc + 0.4), iron, 20, r2=0.1)


def banner(name, x, y, z, M, w=3.2, h=9.0, rotz=0.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    nx, nz = 10, 30
    vs = [[bm.verts.new((0, (i / nx - 0.5) * w, -j / nz * h)) for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (ii / nx, 1 - jj / nz)
    # cloth sag: hangs in folds, bottom swings out a little
    for j in range(nz + 1):
        for i in range(nx + 1):
            v = vs[j][i]
            t = j / nz
            v.co.x = -0.25 * math.sin(i / nx * math.pi * 3.0 + 0.4) * (0.4 + t) - 0.35 * t * t
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    ob.data.materials.append(M["banner"])
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, rotz)
    cyl(name + "_rod", 0.12, w + 0.8, (x, y, z + 0.1), M["iron"], 8, rot=(math.pi / 2, 0, rotz))
    return ob


def crates_barrels(x, y, M, rotz=0.0):
    wood, iron = M["wood"], M["iron"]
    box("CrateA", (2.6, 2.6, 2.4), (x, y, 1.2), wood, rot=(0, 0, rotz + 0.2), bw=0.06)
    box("CrateB", (2.2, 2.2, 2.0), (x + 0.4, y + 0.3, 3.4), wood, rot=(0, 0, rotz - 0.35), bw=0.06)
    box("CrateC", (2.4, 2.0, 1.8), (x - 0.4, y + 2.8, 0.9), wood, rot=(0.08, 0, rotz + 0.9), bw=0.06)
    for k, (bx, by, tip) in enumerate(((x + 2.4, y - 1.6, 0.0), (x + 3.4, y + 1.2, 1.57))):
        bar = lathe(f"Barrel{k}", [(1.0, 0), (1.18, 0.6), (1.25, 1.5), (1.18, 2.4), (1.0, 3.0)], wood, 24, (0, 0, 0))
        for zz in (0.35, 1.0, 2.0, 2.65):
            hoop = lathe(f"Hoop{k}_{zz}", [(1.13 if zz in (0.35, 2.65) else 1.25, zz - 0.08), (1.3, zz - 0.08), (1.3, zz + 0.08), (1.13 if zz in (0.35, 2.65) else 1.25, zz + 0.08)], iron, 24, (0, 0, 0))
            hoop.parent = bar
        bar.location = (bx, by, 1.25 if tip else 0)
        bar.rotation_euler = (tip, 0, rng.uniform(0, 3))


def bones(x, y, z, M, n=8):
    """A few long bones and a skull-ish cranium among the rubble (simplified, read at distance)."""
    bone = M["bone"]
    for k in range(n):
        L = rng.uniform(0.9, 1.8)
        c = cyl(f"Bone_{x:.0f}_{k}", 0.07, L, (x + rng.uniform(-1.5, 1.5), y + rng.uniform(-1.5, 1.5), z + 0.08), bone, 8,
                rot=(math.pi / 2, 0, rng.uniform(0, math.pi)))
        for e in (-1, 1):
            k2 = cyl(f"BoneEnd_{x:.0f}_{k}_{e}", 0.13, 0.18, (0, 0, e * L / 2), bone, 8)
            k2.parent = c
    sk = bpy.data.meshes.new("Skull")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=0.38)
    bm.to_mesh(sk)
    bm.free()
    so = link(bpy.data.objects.new(f"Skull_{x:.0f}", sk))
    so.data.materials.append(bone)
    so.scale = (0.85, 1.05, 0.9)
    so.location = (x + 0.4, y - 0.6, z + 0.3)
    so.data.polygons.foreach_set("use_smooth", [True] * len(so.data.polygons))
    jaw = box(f"Jaw_{x:.0f}", (0.45, 0.35, 0.18), (x + 0.4, y - 0.95, z + 0.14), bone, bw=0.05)


def bark_material():
    m = bpy.data.materials.new("DeadBark")
    nt = NT(m)
    col, rough, h = scan(nt, "pine_bark", 2.5)
    col = grade(nt, col, 0.4, (0.75, 0.75, 0.85), 0.55)
    col, rough, h = decay_layers(nt, col, rough, h, moss_amt=1.2, grime=0.3)
    bsdf_out(nt, col, nt.maprange(rough, 0, 1, 0.6, 1.0), h, 0.9)
    return m


def bone_material():
    m = bpy.data.materials.new("Bone")
    nt = NT(m)
    d = nt.maprange(nt.noise(4.0, 5.0), 0.3, 0.75)
    col = nt.mix_rgb(d, (0.62, 0.58, 0.48), (0.30, 0.27, 0.22))
    bsdf_out(nt, col, 0.7, nt.noise(12.0, 4.0), 0.3)
    return m


def build_courtyard(M):
    """The moonlit garth beyond the arcade: graves, a dead tree, a far ruined chapel with a spire and a lit window."""
    gnd = mesh_ob("Courtyard", [(-95, -20, 0), (-WALK_W / 2 - 1, -20, 0), (-WALK_W / 2 - 1, YEND + 40, 0), (-95, YEND + 40, 0)], [(0, 1, 2, 3)], M["ground"])
    sub = gnd.modifiers.new("sub", "SUBSURF")
    sub.subdivision_type = "SIMPLE"
    sub.levels = sub.render_levels = 5
    displace(gnd, 0.9, 6.0)
    kinds = ["slab", "slab", "cross", "stump", "slab", "cross"]
    k = 0
    for gx in np.arange(-42, -14, 5.5):
        for gy in np.arange(2, 58, 6.5):
            if rng.random() < 0.22:
                continue
            x = gx + rng.uniform(-1.2, 1.2)
            y = gy + rng.uniform(-1.2, 1.2)
            gravestone(f"Grave{k}", x, y, M, rng.choice(kinds), rng.uniform(-0.25, 0.25) + math.pi / 2,
                       (rng.uniform(-0.18, 0.18), rng.uniform(-0.22, 0.12)), rng.uniform(0.1, 0.8), rng.uniform(0.85, 1.15))
            k += 1
    # a gnarled violet-leaved tree over the graves (our dark fantasy accent; mesh from art/map/mood.py)
    me = MD.violet_tree_mesh(11, M["bark"], MD.leaf_material(NT, BV.fog_out))
    tree = link(bpy.data.objects.new("GraveTree", me))
    tree.location = (-31, 30, -0.5)
    tree.scale = (34, 34, 34)
    tree.rotation_euler = (0, 0, 1.2)
    hooded_statue("GraveAngel", -22, 46, 0.8, M, rotz=math.radians(-25), s=1.3)
    # clutter in the garth: fallen stones, broken grave pieces, bones near the tree
    for k in range(14):
        rubble(f"Garth{k}", rng.uniform(-46, -12), rng.uniform(-4, 62), -0.2, M, n=rng.randint(4, 12), r=rng.uniform(0.8, 2.2),
               smin=0.1, smax=rng.uniform(0.5, 1.2), mat=M["grave"])
    bones(-28.0, 24.0, -0.1, M, 6)
    # an iron fence closing the garth to the south, leaning and broken
    for k in range(26):
        if k in (9, 10, 17):
            continue
        px = -50 + k * 1.5
        bar = cyl(f"Fence{k}", 0.07, 6.0, (px, -12.0, 2.6), M["iron"], 6, rot=(rng.uniform(-0.12, 0.05), rng.uniform(-0.05, 0.05), 0))
        cyl(f"FenceTip{k}", 0.16, 0.6, (px, -12.0 - 0.3 * 0, 5.8), M["iron"], 4, r2=0.0, rot=bar.rotation_euler, smooth=False)
    for zz in (1.0, 4.6):
        box(f"FenceRail{zz}", (39.0, 0.12, 0.18), (-31.0, -12.0, zz), M["iron"], bw=0.02)
    # far ridge of jagged dark rock closing the horizon (dolomite-like spires, ref: Chandler's dark fantasy set)
    rv, rf = [], []
    nx = 220
    for i in range(nx + 1):
        t = i / nx
        xx = -240 + 300 * t
        xx = -900 + 1300 * t
        hh = 110 + 70 * math.sin(t * 7.0) + 40 * math.sin(t * 19.0 + 1.0) + 260 * max(0, math.sin(t * 37.0)) ** 10
        rv += [(xx, 700 + 60 * math.sin(t * 5), -5), (xx, 705 + 60 * math.sin(t * 5), hh)]
    for i in range(nx):
        a = 2 * i
        rf.append((a, a + 2, a + 3, a + 1))
    ridge = mesh_ob("FarRidge", rv, rf, emit_material("RidgeSilhouette", (0.012, 0.008, 0.03), 1.0))  # a far violet-black silhouette
    far_gnd = mesh_ob("FarGround", [(-900, 90, -1.5), (400, 90, -1.5), (400, 720, -1.5), (-900, 720, -1.5)], [(0, 1, 2, 3)],
                      emit_material("FarGroundDark", (0.006, 0.005, 0.014), 1.0))  # no sky showing under the ridge
    # the far range: a ruined chapel gable with a needle spire and one lit lancet
    fw = M["wall"]
    box("FarChapel", (6.0, 38.0, 30.0), (-80, 30, 15.0), fw, bw=0.1)
    gable = mesh_ob("FarGable", [(-83, 11, 30), (-77, 11, 30), (-77, 49, 30), (-83, 49, 30), (-80, 11, 44), (-80, 49, 44)],
                    [(0, 1, 2, 3), (0, 4, 1), (3, 2, 5), (0, 3, 5, 4), (1, 4, 5, 2)], M["roof"])
    box("FarTower", (9.0, 9.0, 52.0), (-80, 54, 26.0), fw, bw=0.1)
    cyl("FarSpire", 6.0, 34.0, (-80, 54, 52 + 17), M["roof"], 8, r2=0.1, smooth=False)
    for sx in (-4.5, 4.5):
        for sy in (-4.5, 4.5):
            cyl(f"FarPin{sx}{sy}", 0.9, 9.0, (-80 + sx, 54 + sy, 56.5), M["ashlar"], 4, r2=0.05, smooth=False)
    for k2, wy in enumerate((20, 30, 40)):
        box(f"FarWin{k2}", (0.3, 2.2, 7.0), (-76.9, wy, 14.0), emit_material(f"FarWinGlow{k2}", (1.0, 0.5, 0.18), 3.0 if k2 == 1 else 0.0), bw=0)
    warm_light("FarWinLight", (-75.5, 30, 14), 1500, 1.5)


def build_dressing(M):
    xL, xR = -WALK_W / 2, WALK_W / 2
    # shrines in the niches: hooded statues, candle clusters on the sills, one niche fallen in
    for i in range(NBAY):
        yc = i * BAY + BAY / 2
        if i in (0, 3):
            hooded_statue(f"Saint{i}", xR + 2.2, yc, 2.95, M, rotz=math.radians(-90), s=0.95)  # faces the walk
            candle_cluster(f"SaintFeet{i}", xR + 1.0, yc + 1.25, 2.95, M, n=7, spread=0.45, light=420)  # lit from below
            candle_cluster(f"NicheCandles{i}", xR + 0.6, yc + 2.2, 2.55, M, n=11, spread=0.8, light=180)
            candle_cluster(f"NicheCandlesB{i}", xR + 0.6, yc - 2.4, 2.55, M, n=6, spread=0.5, light=90)
        elif i == 1:
            banner("BannerA", xR + 0.75, yc, SPRING - 0.5, M, rotz=0.0)
            candle_cluster("FloorCandles1", xR - 1.0, yc + 3.0, 0.0, M, n=16, spread=1.3, light=260)
        elif i == 4:
            banner("BannerB", xR + 0.75, yc, SPRING - 0.5, M, rotz=0.0)
    # the collapsed bay: a heap of vault stones, a fallen rib section, dust, a shaft of moonlight
    yb = BROKEN_BAY * BAY + BAY / 2
    rubble("VaultFall", -0.8, yb, 0.0, M, n=70, r=5.5, smin=0.25, smax=2.2)
    rubble("VaultFallDust", 0.5, yb + 1.0, 0.0, M, n=60, r=7.0, smin=0.08, smax=0.4)
    rib = arch_ring("FallenRib", 6.0, 0.9, 0.8, M["ashlar"], (2.0, yb - 2.5, 0.6), rotz=0.6)
    rib.rotation_euler = (math.radians(84), 0, 0.6)
    # clutter hugging the wall bases along the whole walk
    for k in range(NBAY):
        y0 = k * BAY
        rubble(f"EdgeR{k}", xR - 0.9, y0 + rng.uniform(2, 10), 0.0, M, n=14, r=1.2, smin=0.08, smax=0.5)
        rubble(f"EdgeL{k}", xL + 1.6, y0 + rng.uniform(2, 10), 0.0, M, n=10, r=1.0, smin=0.08, smax=0.45)
    crates_barrels(xL + 2.6, 15.5, M, rotz=0.3)
    # foreground density near the camera: a toppled candle shrine, rubble against the parapet, bones
    candle_cluster("FloorCandles0", xR - 1.4, 3.0, 0.0, M, n=18, spread=1.1, light=200)
    rubble("NearRubbleL", xL + 1.5, 1.5, 0.0, M, n=26, r=1.8, smin=0.08, smax=0.7)
    rubble("NearRubbleR", xR - 0.8, -1.5, 0.0, M, n=18, r=1.4, smin=0.06, smax=0.5)
    bones(xL + 2.5, 6.5, 0.0, M, 4)
    bones(xR - 2.0, BAY * 4 + 3.0, 0.0, M)
    bones(-1.0, yb + 4.5, 0.4, M, 5)
    # braziers flanking the portal, candles on the steps
    brazier("BrazierL", -5.0, YEND - 5.0, M, 1700)
    brazier("BrazierR", 5.0, YEND - 5.0, M, 1500)
    candle_cluster("StepCandles", -3.0, YEND - 2.4, 1.2, M, n=14, spread=1.0, light=160)
    candle_cluster("StepCandlesR", 3.4, YEND - 1.2, 1.8, M, n=8, spread=0.6, light=100)
    # a hanging cage from the transverse arch, a dangling chain
    gibbet_cage("Cage", 1.5, BAY * 4 - 1.0, SPRING + 9.0, M)
    chain("LooseChain", (-3.0, BAY * 1 + 1.0, SPRING + 9.5), 8.0, M)


# ------------------------------------------------------------------ fog, lights, cameras
def build_fog():
    sc = bpy.context.scene
    sc.cycles.volume_step_rate = 2.0
    sc.cycles.volume_max_steps = 256
    sc.cycles.volume_bounces = 0
    m = bpy.data.materials.new("Mist")
    nt = NT(m)
    geo = nt.node("ShaderNodeNewGeometry")
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.link(geo.outputs["Position"], sep.inputs[0])
    low = nt.maprange(sep.outputs[2], 10.0, 0.0, 0.25, 1.0)  # thicker near the ground
    n = nt.maprange(nt.noise(0.06, 3.0), 0.3, 0.7, 0.5, 1.4)
    dens = nt.math("MULTIPLY", nt.math("MULTIPLY", low, n), float(os.environ.get("DF3_FOG", "0.0045")))
    pv = nt.node("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.55, 0.66, 1.0, 1)
    pv.inputs["Anisotropy"].default_value = 0.55
    nt.link(dens, pv.inputs["Density"])
    o = nt.node("ShaderNodeOutputMaterial")
    nt.link(pv.outputs[0], o.inputs["Volume"])
    box("MistVolume", (140, 140, 60), (-20, 30, 28), m, bw=0)


SHOT_DEFS = {
    # name: (camera loc, look-at, lens mm, moon (sx, sy, size_deg, key_yaw))
    "cloister": ((2.2, -6.0, 5.6), (-1.0, 40.0, 8.5), 24, (-0.62, 0.42, 7.0, 85.0)),
    "courtyard": ((-44.0, -6.0, 6.5), (-6.0, 32.0, 12.0), 26, (-0.78, 0.34, 8.5, 150.0)),
    "shrine": ((-1.5, 37.0, 6.4), (8.0, 42.5, 5.2), 30, (-0.9, 0.9, 6.0, 60.0)),
}


def camera(name):
    loc, look, lens, moon = SHOT_DEFS[name]
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 20000
    ob = link(bpy.data.objects.new(name, cd))
    ob.location = loc
    ob.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def materials():
    M = {}
    M["ashlar"] = stone_material("Ashlar", "stone_block_wall", 6.0, sat=0.35, tint=(0.80, 0.86, 1.0), val=1.6, moss=0.9)
    M["wall"] = stone_material("RubbleWall", "castle_wall_slates", 8.0, sat=0.45, tint=(0.80, 0.85, 1.0), val=0.85, moss=1.1)
    M["vault"] = stone_material("VaultWeb", "castle_wall_slates", 6.0, sat=0.35, tint=(0.78, 0.82, 1.0), val=0.7, moss=0.4, grime=1.4)
    M["statue"] = stone_material("Statue", "rock_face_03", 10.0, sat=0.15, tint=(0.82, 0.86, 1.0), val=1.25, moss=1.2)  # carved stone, no masonry lines
    M["grave"] = stone_material("Grave", "lichen_rock", 4.0, sat=0.35, tint=(0.82, 0.86, 1.0), val=0.85, moss=1.3)
    M["roof"] = stone_material("Slate", "roof_slates_02", 6.0, sat=0.3, tint=(0.62, 0.66, 0.85), val=0.55, moss=0.5)
    M["floor"] = floor_material()
    M["ground"] = ground_material()
    M["iron"] = iron_material()
    M["wood"] = wood_material()
    M["banner"] = cloth_material()
    M["wax"] = wax_material()
    M["fire"] = fire_material()
    M["ember"] = emit_material("Ember", (1.0, 0.30, 0.06), 18.0)
    M["bone"] = bone_material()
    M["bark"] = bark_material()
    return M


def build():
    sc = BV.reset()
    sc.view_settings.exposure = float(os.environ.get("DF3_EXPOSURE", "0.85"))
    os.environ.setdefault("DF3_MOON", "3.2")
    os.environ.setdefault("DF3_FILL", "0.35")
    MD.build_sky(NT, os.path.join(TEX, "qwantani_night_puresky", "qwantani_night_puresky.hdr"))
    MD.moon_objects(NT)
    M = materials()
    build_architecture(M)
    build_courtyard(M)
    build_dressing(M)
    build_fog()
    return sc


def render(sc, shots):
    for s in shots:
        cam = camera(s)
        sc.camera = cam
        bpy.context.view_layer.update()  # matrix_world must be current before aiming the moon from it
        MD.aim_moon(sc, cam, SHOT_DEFS[s][3])
        exr = os.path.join(OUT, f"vig_{s}.exr")
        sc.render.image_settings.file_format = "OPEN_EXR"
        sc.render.image_settings.color_depth = "32"
        sc.render.filepath = exr
        bpy.ops.render.render(write_still=True)
        MD.post(sc, exr, os.path.join(OUT, f"vig_{s}.png"))
        print("[vig] rendered", s)


if __name__ == "__main__":
    sc = build()
    if os.environ.get("DF3_SAVE") == "1":
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "vignette.blend"))
    render(sc, SHOTS)
