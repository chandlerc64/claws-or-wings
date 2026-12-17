"""build_combat.py - Dark Fantasy 3 plan item 14: the training dummy and the three class weapons.

  blender -b --factory-startup --python-exit-code 1 -P build_combat.py -- <Name> [look|full]
  Name: IronboundLongsword | WizardStaff | RogueDagger | TrainingDummy

look = geometry + procedural materials + a quick Cycles look-dev still (no bake); full (default) = + bake 1024 PBR
(colour x AO, roughness, normal, metal, + emissive mask for the staff crystal), GLB (glb_zero_metal), studio json
(grip / rig data), blend.  Outputs go to art/props/combat/<Name>/.

Frame: 1 Blender unit = 1 stud, Z up; Roblox-local (x, y, z) = Blender (x, z, -y), the same as the crypt enemies.
Weapons: the origin is the GRIP (centre of the fist), +Z Blender = +Y Roblox runs up the blade / shaft, the blade's
width is along X.  The GLB carries an empty named Grip there; the studio json has the weld numbers.
Dummy: rigid parts Base / Torso / Head on Motor6Ds (the crypt enemies' rig format, built in Studio by
art/enemies/studio/EnemyRigBuilder.luau), HumanoidRootPart pivot at the base centre on the ground.

Materials are procedural (Cycles, object coords) with Metallic 0 while baking colour; the metal map and the glow mask
are baked from emission expressions (so rust and leather are not metal, and only the crystal can glow).
"""
import sys, os, math, random, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
ENEMIES = os.path.normpath(os.path.join(HERE, "..", "..", "enemies"))
sys.path.insert(0, ENEMIES)
os.environ["ENEMY_LIB"] = "1"
import bpy, bmesh
from mathutils import Vector, Matrix, Euler, Quaternion, noise
import enemykit as K
import build_enemies as BE
V = Vector
TAU = 2 * math.pi

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NAME = ARGS[0] if ARGS else "IronboundLongsword"
MODE = ARGS[1] if len(ARGS) > 1 else "full"
OUT = os.path.join(HERE, NAME)
os.makedirs(OUT, exist_ok=True)
BE.OUT = OUT
BAKE = 1024
GLOW_TINT = (0.52, 0.19, 0.92)          # #8530EB, a darker cut of the ART_DIRECTION magic accent #B04CFF (shown dim)


# =====================================================================================================  materials
MX = {}     # material name -> {"metal": socket|None, "glow": socket|None}


class NT:
    """tiny node-tree helper for procedural materials."""
    def __init__(self, name):
        self.m, self.nt, self.b = K.node_mat(name)
        self.name = name
        self.N = self.nt.nodes; self.L = self.nt.links
        self.obj = self.N.new("ShaderNodeTexCoord").outputs["Object"]

    def map(self, vec, scale=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0)):
        m = self.N.new("ShaderNodeMapping")
        m.inputs["Scale"].default_value = scale; m.inputs["Rotation"].default_value = rot
        m.inputs["Location"].default_value = loc
        self.L.new(vec, m.inputs["Vector"]); return m.outputs[0]

    def noise(self, vec, scale, detail=6.0, rough=0.55, dist=0.0):
        n = self.N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough; n.inputs["Distortion"].default_value = dist
        self.L.new(vec, n.inputs["Vector"]); return n.outputs["Fac"]

    def wave(self, vec, scale, direction="X", dist=2.0, detail=3.0, kind="BANDS", profile="SIN"):
        w = self.N.new("ShaderNodeTexWave"); w.wave_type = kind
        if kind == "BANDS":
            w.bands_direction = direction
        w.wave_profile = profile
        w.inputs["Scale"].default_value = scale; w.inputs["Distortion"].default_value = dist
        w.inputs["Detail"].default_value = detail
        self.L.new(vec, w.inputs["Vector"]); return w.outputs["Fac"]

    def ramp(self, fac, stops):
        r = self.N.new("ShaderNodeValToRGB"); els = r.color_ramp.elements
        while len(els) < len(stops):
            els.new(0.5)
        for e, (p, c) in zip(els, stops):
            e.position = p; e.color = (*c, 1) if len(c) == 3 else c
        self.L.new(fac, r.inputs["Fac"]); return r.outputs["Color"]

    def gray(self, fac, a, b):
        """fac -> map range a..b (clamped)."""
        r = self.N.new("ShaderNodeMapRange"); r.clamp = True
        r.inputs["From Min"].default_value = a; r.inputs["From Max"].default_value = b
        self.L.new(fac, r.inputs["Value"]); return r.outputs["Result"]

    def rng(self, fac, to0, to1, f0=0.0, f1=1.0):
        r = self.N.new("ShaderNodeMapRange"); r.clamp = True
        r.inputs["From Min"].default_value = f0; r.inputs["From Max"].default_value = f1
        r.inputs["To Min"].default_value = to0; r.inputs["To Max"].default_value = to1
        self.L.new(fac, r.inputs["Value"]); return r.outputs["Result"]

    def math(self, op, a, b=None, clamp=False):
        n = self.N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                self.L.new(x, n.inputs[i])
        return n.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        n = self.N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = blend; n.clamp_result = True
        for sock, x in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(x, (int, float)):
                sock.default_value = x
            elif isinstance(x, tuple):
                sock.default_value = (*x, 1) if len(x) == 3 else x
            else:
                self.L.new(x, sock)
        return n.outputs[2]

    def mixf(self, fac, a, b):
        n = self.N.new("ShaderNodeMix"); n.data_type = "FLOAT"
        for sock, x in ((n.inputs[0], fac), (n.inputs[2], a), (n.inputs[3], b)):
            if isinstance(x, (int, float)):
                sock.default_value = x
            else:
                self.L.new(x, sock)
        return n.outputs[0]

    def pointy(self, lo=0.5, hi=0.6):
        g = self.N.new("ShaderNodeNewGeometry")
        return self.gray(g.outputs["Pointiness"], lo, hi)

    def bump(self, height, strength, dist=0.01, normal=None):
        bp = self.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
        bp.inputs["Distance"].default_value = dist
        self.L.new(height, bp.inputs["Height"])
        if normal is not None:
            self.L.new(normal, bp.inputs["Normal"])
        return bp.outputs["Normal"]

    def done(self, color, rough, normal=None, metal=None, glow=None):
        self.L.new(color, self.b.inputs["Base Color"])
        if isinstance(rough, (int, float)):
            self.b.inputs["Roughness"].default_value = rough
        else:
            self.L.new(rough, self.b.inputs["Roughness"])
        if normal is not None:
            self.L.new(normal, self.b.inputs["Normal"])
        self.b.inputs["Metallic"].default_value = 0.0
        ex = {}
        for k, x in (("metal", metal), ("glow", glow)):
            e = self.N.new("ShaderNodeEmission"); e.name = "__" + k
            if x is None:
                e.inputs["Color"].default_value = (0, 0, 0, 1)
            elif isinstance(x, (int, float)):
                e.inputs["Color"].default_value = (x, x, x, 1)
            else:
                self.L.new(x, e.inputs["Color"])
            ex[k] = e
        if glow is not None:                          # look-dev / high: show the glow too
            self.b.inputs["Emission Color"].default_value = (*GLOW_TINT, 1)
            if isinstance(glow, (int, float)):
                self.b.inputs["Emission Strength"].default_value = 0.3 * glow
            else:
                self.L.new(self.math("MULTIPLY", glow, 0.3), self.b.inputs["Emission Strength"])
        MX[self.name] = ex
        self.m.diffuse_color = (0.3, 0.3, 0.3, 1)
        return self.m


GRAIN_SCALE = {"x": (1.0, 16.0, 16.0), "y": (16.0, 1.0, 16.0), "z": (16.0, 16.0, 1.0)}


def mat_wood(name, axis="z", light=(0.27, 0.25, 0.22), dark=(0.12, 0.11, 0.095)):
    """weathered grey wood: long grain streaks along axis, splits, soft rot patches."""
    t = NT(name)
    g = t.map(t.obj, scale=GRAIN_SCALE[axis])
    grain = t.noise(g, 2.2, detail=8, rough=0.6, dist=0.8)
    splits = t.noise(t.map(t.obj, scale=GRAIN_SCALE[axis]), 0.9, detail=3, rough=0.4)
    crack = t.gray(t.math("ABSOLUTE", t.math("SUBTRACT", splits, 0.5)), 0.0, 0.025)    # 0 on the split line
    big = t.noise(t.obj, 1.4, detail=3)
    col = t.ramp(grain, [(0.3, dark), (0.7, light)])
    col = t.mix(t.gray(big, 0.45, 0.75), col, (0.08, 0.075, 0.07), blend="MULTIPLY")    # rot / damp patches
    col = t.mix(t.math("SUBTRACT", 1.0, crack), col, (0.025, 0.022, 0.02))
    rough = t.rng(grain, 0.74, 0.92)
    h = t.math("ADD", t.math("MULTIPLY", grain, 0.6), t.math("MULTIPLY", crack, 0.9))
    return t.done(col, rough, normal=t.bump(h, 0.55, 0.02))


def mat_burlap(name):
    """coarse sackcloth: a real over-under weave, slubs, dirt and damp stains, frayed lighter threads."""
    t = NT(name)
    w1 = t.wave(t.obj, 26.0, "Z", dist=1.2, detail=1.0)
    w2 = t.wave(t.obj, 26.0, "X", dist=1.2, detail=1.0)
    w3 = t.wave(t.obj, 26.0, "Y", dist=1.2, detail=1.0)
    weave = t.math("MULTIPLY", w1, t.math("MAXIMUM", w2, w3))
    slub = t.noise(t.map(t.obj, scale=(3, 3, 30)), 4.0, detail=4)
    stain = t.noise(t.obj, 1.6, detail=6, rough=0.65)
    col = t.ramp(t.math("ADD", t.math("MULTIPLY", weave, 0.6), t.math("MULTIPLY", slub, 0.4)),
                 [(0.25, (0.14, 0.115, 0.08)), (0.75, (0.31, 0.265, 0.19))])
    col = t.mix(t.gray(stain, 0.55, 0.75), col, (0.065, 0.055, 0.042), blend="MIX")
    rough = t.rng(weave, 0.86, 0.97)
    return t.done(col, rough, normal=t.bump(t.math("ADD", weave, t.math("MULTIPLY", slub, 0.3)), 0.6, 0.008))


def mat_straw(name):
    t = NT(name)
    s = t.noise(t.map(t.obj, scale=(40, 40, 40)), 1.5, detail=3)
    col = t.ramp(s, [(0.3, (0.18, 0.15, 0.095)), (0.7, (0.37, 0.32, 0.2))])
    return t.done(col, t.rng(s, 0.62, 0.8), normal=t.bump(s, 0.3, 0.005))


def mat_rope(name):
    t = NT(name)
    tw = t.wave(t.obj, 55.0, "Z", dist=3.0, detail=2.0, kind="BANDS")
    f = t.noise(t.obj, 30.0, detail=5)
    col = t.ramp(t.math("ADD", t.math("MULTIPLY", tw, 0.7), t.math("MULTIPLY", f, 0.3)),
                 [(0.2, (0.075, 0.062, 0.045)), (0.8, (0.2, 0.17, 0.12))])
    return t.done(col, t.rng(f, 0.85, 0.95), normal=t.bump(tw, 0.7, 0.006))


def mat_iron(name, rust=0.4, base=((0.04, 0.04, 0.045), (0.085, 0.082, 0.085)), edge=(0.24, 0.24, 0.25)):
    """blackened forged iron: hammer mottling, rust blooms (not metal), pitting, bright worn edges."""
    t = NT(name)
    mott = t.noise(t.obj, 9.0, detail=6)
    col = t.ramp(mott, [(0.3, base[0]), (0.7, base[1])])
    rn = t.noise(t.obj, 3.2, detail=8, rough=0.7)
    rmask = t.gray(rn, 1.0 - rust, 1.0 - rust + 0.12)
    rcol = t.ramp(t.noise(t.obj, 22.0, detail=4), [(0.3, (0.12, 0.045, 0.02)), (0.7, (0.27, 0.11, 0.045))])
    col = t.mix(rmask, col, rcol)
    ed = t.pointy(0.52, 0.6)
    ed = t.math("MULTIPLY", ed, t.math("SUBTRACT", 1.0, rmask))
    col = t.mix(ed, col, edge)
    pit = t.noise(t.obj, 70.0, detail=2)
    rough = t.mixf(rmask, t.rng(mott, 0.5, 0.7), 0.92)
    rough = t.mixf(ed, rough, 0.32)
    metal = t.math("SUBTRACT", 1.0, rmask)
    h = t.math("ADD", t.math("MULTIPLY", pit, 0.4), t.math("MULTIPLY", rmask, t.noise(t.obj, 40.0, detail=6)))
    return t.done(col, rough, normal=t.bump(h, 0.45, 0.01), metal=metal)


def mat_steel(name, z0=0.6, z1=3.8):
    """a fighting blade: dark tempered steel, long polish scratches along the blade, honed bright edges, tarnish
    clouding up from the guard, a few rust pits (not metal)."""
    t = NT(name)
    scr = t.noise(t.map(t.obj, scale=(90, 90, 1.2)), 2.0, detail=4)
    scratches = t.gray(t.math("ABSOLUTE", t.math("SUBTRACT", scr, 0.5)), 0.0, 0.04)
    cloud = t.noise(t.obj, 2.5, detail=5)
    col = t.ramp(cloud, [(0.3, (0.17, 0.17, 0.18)), (0.7, (0.30, 0.30, 0.31))])
    col = t.mix(t.math("MULTIPLY", t.math("SUBTRACT", 1.0, scratches), 0.35), col, (0.45, 0.45, 0.46))
    sep = t.N.new("ShaderNodeSeparateXYZ"); t.L.new(t.obj, sep.inputs[0])
    tarn = t.math("MULTIPLY", t.rng(sep.outputs["Z"], 1.0, 0.0, z0, z0 + (z1 - z0) * 0.45), t.gray(cloud, 0.35, 0.65))
    col = t.mix(t.math("MULTIPLY", tarn, 0.75), col, (0.06, 0.055, 0.05))
    rn = t.noise(t.obj, 11.0, detail=6)
    rmask = t.gray(rn, 0.74, 0.8)
    col = t.mix(rmask, col, (0.2, 0.08, 0.035))
    ed = t.pointy(0.55, 0.65)
    col = t.mix(ed, col, (0.62, 0.62, 0.63))
    rough = t.mixf(t.math("SUBTRACT", 1.0, scratches), t.rng(cloud, 0.34, 0.5), 0.28)
    rough = t.mixf(rmask, rough, 0.9); rough = t.mixf(tarn, rough, 0.62); rough = t.mixf(ed, rough, 0.22)
    metal = t.math("SUBTRACT", 1.0, rmask)
    h = t.math("ADD", t.math("MULTIPLY", scratches, -0.25), t.math("MULTIPLY", rmask, 0.6))
    return t.done(col, rough, normal=t.bump(h, 0.35, 0.004), metal=metal)


def mat_leather(name, k=26.0):
    """dark oiled leather strip wound in a spiral (k turns per stud) with dark gaps between the wraps."""
    t = NT(name)
    sep = t.N.new("ShaderNodeSeparateXYZ"); t.L.new(t.obj, sep.inputs[0])
    ang = t.math("DIVIDE", t.math("ARCTAN2", sep.outputs["Y"], sep.outputs["X"]), TAU)
    ph = t.math("ADD", t.math("MULTIPLY", sep.outputs["Z"], k), ang)
    band = t.math("SINE", t.math("MULTIPLY", ph, TAU))
    gap = t.gray(band, -0.98, -0.7)               # 0 in the gap, 1 on the strap
    crease = t.noise(t.obj, 18.0, detail=6)
    col = t.ramp(crease, [(0.3, (0.035, 0.026, 0.02)), (0.7, (0.1, 0.07, 0.048))])
    col = t.mix(t.math("SUBTRACT", 1.0, gap), col, (0.012, 0.01, 0.008))
    worn = t.gray(t.noise(t.obj, 5.0, detail=4), 0.6, 0.75)
    col = t.mix(t.math("MULTIPLY", worn, 0.5), col, (0.16, 0.12, 0.085))
    h = t.math("ADD", t.math("MULTIPLY", t.math("POWER", t.math("MAXIMUM", band, 0.0), 0.5), 0.8),
               t.math("MULTIPLY", crease, 0.2))
    return t.done(col, t.rng(crease, 0.5, 0.78), normal=t.bump(h, 0.7, 0.008))


def mat_cloth(name, c0, c1):
    t = NT(name)
    w1 = t.wave(t.obj, 60.0, "Z", dist=0.8, detail=1.0); w2 = t.wave(t.obj, 60.0, "X", dist=0.8, detail=1.0)
    weave = t.math("MULTIPLY", w1, w2)
    fade = t.noise(t.obj, 3.0, detail=6)
    col = t.ramp(fade, [(0.3, c0), (0.7, c1)])
    col = t.mix(t.gray(t.noise(t.obj, 1.5, detail=4), 0.62, 0.78), col, (0.03, 0.028, 0.028))
    return t.done(col, t.rng(weave, 0.84, 0.95), normal=t.bump(weave, 0.4, 0.004))


def mat_crystal(name):
    """a dull void crystal: deep violet with paler cloudy veins and inclusions; the only thing that may glow."""
    t = NT(name)
    v = t.noise(t.obj, 7.0, detail=8, rough=0.7, dist=1.5)
    veins = t.gray(t.math("ABSOLUTE", t.math("SUBTRACT", v, 0.5)), 0.0, 0.06)
    cloud = t.noise(t.obj, 3.0, detail=4)
    col = t.ramp(cloud, [(0.25, (0.02, 0.006, 0.035)), (0.75, (0.11, 0.035, 0.18))])
    col = t.mix(t.math("MULTIPLY", t.math("SUBTRACT", 1.0, veins), 0.55), col, (0.24, 0.13, 0.34))
    glow = t.math("MULTIPLY", t.rng(cloud, 0.62, 1.0), 0.7)   # a cloudy, uneven inner light, never a flat disc
    glow = t.math("ADD", glow, t.math("MULTIPLY", t.math("SUBTRACT", 1.0, veins), 0.12), clamp=True)
    return t.done(col, t.rng(cloud, 0.32, 0.5), normal=t.bump(veins, 0.15, 0.004), glow=glow)


# =====================================================================================================  geometry
def obj(name, bm, mat=None, sharp_deg=None):
    bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = K._obj(name, me)
    for p in o.data.polygons:
        p.use_smooth = True
    if sharp_deg is not None:
        o.data.set_sharp_from_angle(angle=math.radians(sharp_deg))
    if mat is not None:
        K.assign(o, mat)
    return o


def loft(name, rings, mat=None, cap0=True, cap1=True, sharp_deg=None):
    """rings: list of point lists (equal length n) or single points (a pole); quads between, fans to poles,
    fan caps on open ends.  Normals recalculated outward."""
    bm = bmesh.new()
    vr = []
    for r in rings:
        vr.append([bm.verts.new(V(p)) for p in r])
    for a, b in zip(vr, vr[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1 or len(b) == 1:
            pole, ring = (a[0], b) if len(a) == 1 else (b[0], a)
            n = len(ring)
            for k in range(n):
                f = (pole, ring[k], ring[(k + 1) % n]) if len(a) == 1 else (ring[k], ring[(k + 1) % n], pole)
                bm.faces.new(f)
            continue
        n = len(a)
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    for cap, ring in ((cap0, vr[0]), (cap1, vr[-1])):
        if cap and len(ring) > 2:
            c = bm.verts.new(sum((v.co for v in ring), V()) / len(ring))
            n = len(ring)
            for k in range(n):
                bm.faces.new((ring[k], ring[(k + 1) % n], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, mat, sharp_deg)


def lathe(name, prof, segs=12, mat=None, c=(0, 0, 0), ell=(1.0, 1.0), phase=0.0, sharp_deg=None, jit=None):
    """profile [(r, z)] bottom->top (r=0 = pole) revolved about Z through c.  jit(k, j) -> radial scale."""
    rings = []
    for j, (r, z) in enumerate(prof):
        if r <= 1e-6:
            rings.append([(c[0], c[1], c[2] + z)])
            continue
        ring = []
        for k in range(segs):
            a = phase + TAU * k / segs
            s = jit(k, j) if jit else 1.0
            ring.append((c[0] + r * s * ell[0] * math.cos(a), c[1] + r * s * ell[1] * math.sin(a), c[2] + z))
        rings.append(ring)
    return loft(name, rings, mat, cap0=prof[0][0] > 1e-6, cap1=prof[-1][0] > 1e-6, sharp_deg=sharp_deg)


def ring_tube(name, center, R, r, mat, axis=(0, 0, 1), segs=6, n=24, wob=0.0, seed=0, ell=(1.0, 1.0)):
    """a closed loop (rope tie, band) of radius R around axis through center."""
    rnd = random.Random(seed)
    ax = V(axis).normalized()
    u = ax.orthogonal().normalized(); w = ax.cross(u)
    pts = []
    for i in range(n + 1):
        a = TAU * (i % n) / n
        rr = R * (1 + wob * math.sin(3 * a + seed))
        q = u * math.cos(a) * rr + w * math.sin(a) * rr + ax * wob * R * 0.5 * math.sin(2 * a + seed)
        pts.append(V(center) + V((q.x * ell[0], q.y * ell[1], q.z)))
    o = K.tube(name, pts, [r] * len(pts), segs=segs, cap_start=False, cap_end=False)
    K.assign(o, mat)
    return o


def prism(name, poly, y0, y1, mat, sharp_deg=30):
    """polygon in the XZ plane extruded along Y from y0 to y1 (a board, a plate)."""
    return loft(name, [[(x, y0, z) for (x, z) in poly], [(x, y1, z) for (x, z) in poly]], mat, sharp_deg=sharp_deg)


def beam(name, p0, p1, w, h, mat, bevel=0.025, jitter=0.0, seed=0, up=(0, 0, 1)):
    """a bevelled squared timber from p0 to p1 (w across, h up), worn: corner jitter."""
    p0 = V(p0); p1 = V(p1); d = p1 - p0; L = d.length
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = V((v.co.x * w, v.co.y * h, (v.co.z + 0.5) * L))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", profile=0.5)
    rnd = random.Random(seed)
    if jitter:
        for v in bm.verts:
            v.co += V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1) * 0.3)) * jitter
    zax = d.normalized()
    yax = (V(up) - zax * V(up).dot(zax))
    if yax.length < 1e-4:
        yax = zax.orthogonal()
    yax.normalize(); xax = yax.cross(zax)
    M = Matrix((xax, yax, zax)).transposed().to_4x4(); M.translation = p0
    for v in bm.verts:
        v.co = M @ v.co
    return obj(name, bm, mat, sharp_deg=40)


def straws(name, base, direction, n, length, spread, mat, seed=0, r=0.011):
    """a tuft of straw stalks poking out of a seam: thin 3-sided spikes, splayed."""
    rnd = random.Random(seed)
    d0 = V(direction).normalized()
    out = []
    for i in range(n):
        d = (d0 + V((rnd.gauss(0, spread), rnd.gauss(0, spread), rnd.gauss(0, spread)))).normalized()
        L = length * rnd.uniform(0.45, 1.0)
        b = V(base) + V((rnd.gauss(0, 0.04), rnd.gauss(0, 0.04), rnd.gauss(0, 0.04)))
        bend = V((rnd.gauss(0, 1), rnd.gauss(0, 1), -0.6)).normalized() * L * 0.18
        out.append(K.cone(f"{name}{i}", b - d * 0.05, b + d * L, r * rnd.uniform(0.8, 1.3), r * 0.3, segs=3, rings=2, bend=bend))
    o = K.join(out, name)
    K.assign(o, mat)
    return o


def blade(name, z0, z1, half_w, half_t, fuller, nrow, nx, nicks, mat, p=1.7, q=0.7, edge=0.004):
    """lenticular blade from z0 (root) to z1 (point) along +Z, width along X.  half_w(s), half_t(s) for s in 0..1,
    fuller(s) -> (half width, depth) or None, nicks [(s, side, depth, sigma)]."""
    rings = []
    for j in range(nrow + 1):
        s = j / nrow; z = z0 + (z1 - z0) * s
        if j == nrow:
            rings.append([(0, 0, z1)]); continue
        w = half_w(s); t = half_t(s)
        wl = w - sum(d * math.exp(-((s - s0) / sg) ** 2) for (s0, side, d, sg) in nicks if side < 0)
        wr = w - sum(d * math.exp(-((s - s0) / sg) ** 2) for (s0, side, d, sg) in nicks if side > 0)
        fu = fuller(s)
        def h(x):
            xn = min(abs(x) / max(w, 1e-5), 1.0)
            v = t * max(0.0, 1.0 - xn ** p) ** q
            if fu:
                fw, fd = fu
                if abs(x) < fw:
                    v -= fd * math.cos(0.5 * math.pi * abs(x) / fw) ** 2
            return max(v, edge)
        xs = [-wl + (wl + wr) * (0.5 - 0.5 * math.cos(math.pi * i / nx)) for i in range(nx + 1)]
        front = [(x, h(x), z) for x in xs]
        back = [(x, -h(x), z) for x in reversed(xs[1:-1])]
        front[0] = (xs[0], edge, z); front[-1] = (xs[-1], edge, z)
        rings.append(front + [(xs[-1], -edge, z)] + back + [(xs[0], -edge, z)])
    return loft(name, rings, mat, cap0=True, cap1=False, sharp_deg=32)


def guard_bar(name, x0, x1, zc, hz, hy, mat, n=40, sides=8):
    """a crossguard along X: centreline z = zc(x), section half sizes hz(x), hy(x), chamfered (octagonal), pointed
    ends (sections shrink to a pole)."""
    rings = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        a_, b_ = hz(x), hy(x)
        if i in (0, n):
            rings.append([(x, 0.0, zc(x))]); continue
        ring = []
        for k in range(sides):
            a = TAU * (k + 0.5) / sides
            cy, cz = math.cos(a), math.sin(a)
            sc = 1.0 / max(abs(cy), abs(cz)) ** 0.35                # squarish octagon
            ring.append((x, b_ * cy * sc, zc(x) + a_ * cz * sc))
        rings.append(ring)
    return loft(name, rings, mat, sharp_deg=50)


# =====================================================================================================  weapons
def build_longsword(R):
    """Ironbound longsword, 4.5 studs: grip -0.5..0.5 (the origin is the fist), guard 0.5..0.63, blade 0.63..3.73,
    pommel to -0.77.  A plain, heavy knightly sword that has been used: nicked edges, a fuller, a curved guard with
    pointed langets, a spiral-wrapped grip, a faceted scent-stopper pommel."""
    steel = mat_steel("Steel", 0.63, 3.73); iron = mat_iron("Iron", rust=0.38); leather = mat_leather("Leather", 24.0)
    rnd = random.Random(14)
    nicks = [(rnd.uniform(0.15, 0.85), rnd.choice((-1, 1)), rnd.uniform(0.008, 0.016), rnd.uniform(0.012, 0.02))
             for _ in range(3)]
    def hw(s):
        if s < 0.04:
            return 0.15 + 0.035 * (s / 0.04) ** 2
        if s < 0.8:
            return 0.185 - 0.065 * (s - 0.04) / 0.76
        return 0.12 * max(0.0, (1 - s) / 0.2) ** 0.62
    def ht(s):
        return 0.042 - 0.018 * s if s < 0.97 else 0.0236 * (1 - s) / 0.03
    def fu(s):
        if 0.06 < s < 0.64:
            k = min(1.0, (s - 0.06) / 0.04, (0.64 - s) / 0.08)
            return (0.05 * (1 - 0.35 * s), 0.015 * k)
        return None
    R.add("IronboundLongsword", blade("Blade", 0.63, 3.73, hw, ht, fu, 170, 10, nicks, steel))
    zc = lambda x: 0.565 + 0.085 * (abs(x) / 0.8) ** 2.2
    def hz(x):
        a = abs(x)
        return 0.062 if a < 0.12 else (0.062 - 0.03 * (a - 0.12) / 0.5 if a < 0.62 else 0.032 + 0.018 * math.sin(min(1, (a - 0.62) / 0.12) * math.pi) - 0.032 * max(0, (a - 0.72) / 0.08))
    def hy(x):
        a = abs(x)
        return 0.085 if a < 0.12 else (0.085 - 0.04 * (a - 0.12) / 0.5 if a < 0.62 else 0.045 + 0.02 * math.sin(min(1, (a - 0.62) / 0.12) * math.pi) - 0.045 * max(0, (a - 0.72) / 0.08))
    R.add("IronboundLongsword", guard_bar("Guard", -0.8, 0.8, zc, hz, hy, iron))
    for sgn in (1, -1):                                              # langets: pointed plates over the blade root
        poly = [(-0.09, 0.56), (0.09, 0.56), (0.075, 0.74), (0.0, 0.86), (-0.075, 0.74)]
        y0, y1 = (0.036, 0.058) if sgn > 0 else (-0.058, -0.036)
        R.add("IronboundLongsword", prism(f"Langet{sgn}", poly, y0, y1, iron))
    grip_prof = [(0.104, -0.5), (0.112, -0.45), (0.118, -0.3), (0.124, -0.26), (0.118, -0.22), (0.123, 0.0),
                 (0.118, 0.22), (0.124, 0.26), (0.118, 0.3), (0.112, 0.45), (0.104, 0.5)]
    R.add("IronboundLongsword", lathe("Grip", grip_prof, segs=14, mat=leather, ell=(1.0, 0.82)))
    R.add("IronboundLongsword", lathe("Collar", [(0.0, 0.42), (0.128, 0.42), (0.132, 0.46), (0.125, 0.5), (0.0, 0.5)],
                                      segs=14, mat=iron, ell=(1.0, 0.84), sharp_deg=40))
    pom = [(0.0, -0.49), (0.075, -0.49), (0.09, -0.52), (0.13, -0.56), (0.165, -0.61), (0.17, -0.645),
           (0.13, -0.7), (0.075, -0.735), (0.055, -0.745), (0.045, -0.77), (0.0, -0.77)]
    R.add("IronboundLongsword", lathe("Pommel", pom, segs=8, mat=iron, sharp_deg=30, phase=TAU / 16))
    return dict(grip_len=1.0, length=4.5)


def build_staff(R):
    """Wizard staff, 6 studs: ferrule -2.4, grip wrap -0.55..0.55 at the origin (40% up), gnarled shaft, four
    twisted tines caging a dull void crystal at 2.8..3.6, a torn cloth strip tied under the head."""
    wood = mat_wood("Wood", "z", light=(0.2, 0.17, 0.14), dark=(0.075, 0.062, 0.05))
    iron = mat_iron("Iron", rust=0.3); leather = mat_leather("Leather", 18.0)
    crystal = mat_crystal("Crystal"); cloth = mat_cloth("Cloth", (0.05, 0.052, 0.065), (0.11, 0.11, 0.13))
    rnd = random.Random(6)
    N = 64
    zs = [-2.12 + (2.62 + 2.12) * i / (N - 1) for i in range(N)]
    pts = [V((0.035 * math.sin(z * 0.9) + 0.012 * math.sin(z * 3.1), 0.025 * math.sin(z * 1.3 + 1), z)) for z in zs]
    def rad(z):
        r = 0.112 + 0.012 * (z + 2.1) / 4.7 + 0.035 * max(0.0, (z - 2.3) / 0.32) ** 2
        for kz in (-1.35, 0.95, 1.75):
            r += 0.022 * math.exp(-((z - kz) / 0.06) ** 2)
        return r
    shaft = K.tube("Shaft", pts, [rad(z) for z in zs], segs=10, cap_start=True, cap_end=True)
    K.displace_noise(shaft, 0.012, 3.5, seed=2)
    K.assign(shaft, wood)
    R.add("WizardStaff", shaft)
    R.add("WizardStaff", lathe("Ferrule", [(0.0, -2.4), (0.05, -2.39), (0.095, -2.3), (0.122, -2.16), (0.138, -2.12),
                                           (0.14, -2.05), (0.0, -2.05)], segs=12, mat=iron, sharp_deg=40))
    R.add("WizardStaff", lathe("Wrap", [(0.0, -0.55), (0.138, -0.55), (0.142, -0.5), (0.14, 0.0), (0.142, 0.5),
                                        (0.138, 0.55), (0.0, 0.55)], segs=14, mat=leather))
    for zb in (-0.62, 0.62, 2.48):
        rr = 0.158 if zb < 2 else 0.178
        R.add("WizardStaff", lathe(f"Band{zb}", [(0.0, zb - 0.035), (rr - 0.008, zb - 0.035), (rr, zb - 0.02), (rr + 0.004, zb),
                                                  (rr, zb + 0.02), (rr - 0.008, zb + 0.035), (0.0, zb + 0.035)],
                                   segs=16, mat=iron, sharp_deg=45))
    for k in range(4):                                       # tines: out, then curling in over the crystal
        a0 = TAU * k / 4 + 0.4
        tp = []; tr = []
        for i in range(14):
            u = i / 13
            a = a0 + 0.55 * u
            r = 0.09 + 0.23 * math.sin(min(1.0, u / 0.55) * math.pi / 2) - 0.2 * max(0.0, (u - 0.55) / 0.45) ** 1.4
            z = 2.56 + 1.06 * u
            tp.append(V((r * math.cos(a), r * math.sin(a), z)))
            tr.append(0.075 * (1 - u) ** 0.8 + 0.008)
        t = K.tube(f"Tine{k}", tp, tr, segs=7, cap_start=False, cap_end=True)
        K.displace_noise(t, 0.008, 6.0, seed=k + 3)
        K.assign(t, wood); R.add("WizardStaff", t)
    def crystal_mesh(name, base, axis, L, r, seed):
        cr = random.Random(seed)
        ax = V(axis).normalized(); u = ax.orthogonal().normalized(); w = ax.cross(u)
        def ring(z, rr):
            return [tuple(V(base) + ax * (z + cr.uniform(-0.02, 0.02) * L) + (u * math.cos(TAU * k / 6 + 0.2) + w * math.sin(TAU * k / 6 + 0.2)) * rr * cr.uniform(0.82, 1.15))
                    for k in range(6)]
        return loft(name, [[tuple(V(base))], ring(0.3 * L, r), ring(0.62 * L, r * 0.92), [tuple(V(base) + ax * L)]],
                    crystal, sharp_deg=20)
    R.add("WizardStaff", crystal_mesh("Crystal", (0.0, 0.0, 2.74), (0.03, 0.02, 1.0), 0.88, 0.165, 11))
    R.add("WizardStaff", crystal_mesh("Shard1", (0.05, 0.03, 2.86), (0.6, 0.3, 1.0), 0.34, 0.06, 12))
    R.add("WizardStaff", crystal_mesh("Shard2", (-0.05, -0.02, 2.84), (-0.5, -0.4, 1.0), 0.28, 0.05, 13))
    # torn cloth strip tied under the head: a knot ring + a hanging, twisting, ragged tail
    R.add("WizardStaff", ring_tube("Knot", (0, 0, 2.38), 0.16, 0.03, cloth, segs=6, n=18, wob=0.08, seed=4))
    def strip(u, v):
        x = 0.16 + 0.03 * math.sin(v * 3.0) + 0.05 * v
        y = (u - 0.5) * 0.12 * (1 - 0.35 * v)
        tw = 0.9 * v
        yy = y * math.cos(tw); xx = x + y * math.sin(tw) * 0.5
        z = 2.36 - 1.0 * v - (0.06 * math.sin(u * 17 + 2) * v ** 8)
        return V((xx * math.cos(0.6) - yy * math.sin(0.6), xx * math.sin(0.6) + yy * math.cos(0.6), z))
    st = K.grid_surface("Strip", strip, 4, 16, thick=0.012)
    K.assign(st, cloth); R.add("WizardStaff", st)
    return dict(grip_len=1.1, length=6.0)


def build_dagger(R):
    """Rogue dagger, 1.8 studs: grip -0.45..0.45 at the origin, S-guard, a slim diamond blade 0.53..1.25 with a
    short fuller, a faceted teardrop pommel to -0.55.  One mesh; the pair is two copies (one per hand)."""
    steel = mat_steel("Steel", 0.53, 1.25); iron = mat_iron("Iron", rust=0.3, base=((0.03, 0.03, 0.033), (0.06, 0.058, 0.06)))
    leather = mat_leather("Leather", 30.0)
    nicks = [(0.42, 1, 0.008, 0.02), (0.7, -1, 0.006, 0.018)]
    def hw(s):
        return 0.088 * (1 - s) ** 0.5 * (1 + 0.15 * math.sin(math.pi * min(1, s / 0.6))) if s < 1 else 0.0
    def ht(s):
        return 0.03 * (1 - 0.6 * s)
    def fu(s):
        return (0.022, 0.008 * min(1, s / 0.05, (0.45 - s) / 0.08)) if 0.02 < s < 0.45 else None
    R.add("RogueDagger", blade("Blade", 0.53, 1.25, hw, ht, fu, 60, 8, nicks, steel, p=1.2, q=0.9))
    zc = lambda x: 0.49 + 0.13 * math.copysign((abs(x) / 0.3) ** 2.0, x)
    hz = lambda x: 0.032 + 0.012 * max(0, (abs(x) - 0.22) / 0.08) - 0.02 * max(0, (abs(x) - 0.28) / 0.02)
    hy = lambda x: 0.04 + 0.01 * max(0, (abs(x) - 0.22) / 0.08) - 0.03 * max(0, (abs(x) - 0.28) / 0.02)
    R.add("RogueDagger", guard_bar("Guard", -0.3, 0.3, zc, hz, hy, iron, n=36))
    R.add("RogueDagger", lathe("Grip", [(0.08, -0.45), (0.088, -0.35), (0.094, 0.0), (0.088, 0.35), (0.08, 0.45)],
                               segs=12, mat=leather, ell=(1.0, 0.8)))
    for zb in (-0.3, 0.0, 0.3):
        R.add("RogueDagger", lathe(f"Wire{zb}", [(0.0, zb - 0.014), (0.098, zb - 0.014), (0.101, zb), (0.098, zb + 0.014), (0.0, zb + 0.014)],
                                   segs=12, mat=iron, ell=(1.0, 0.82)))
    R.add("RogueDagger", lathe("Collar", [(0.0, 0.43), (0.095, 0.43), (0.1, 0.47), (0.0, 0.47)], segs=12, mat=iron,
                               ell=(1.0, 0.82), sharp_deg=40))
    R.add("RogueDagger", lathe("Pommel", [(0.0, -0.44), (0.07, -0.44), (0.1, -0.47), (0.105, -0.5), (0.08, -0.53),
                                          (0.035, -0.548), (0.0, -0.55)], segs=8, mat=iron, sharp_deg=30, phase=TAU / 16))
    return dict(grip_len=0.9, length=1.8)


# =====================================================================================================  dummy
def lumpy(o, amp, scale, seed):
    K.displace_noise(o, amp, scale, seed=seed)


def build_dummy(R):
    """the training dummy, ~5.8 studs: a crossed-plank stand + post (Base), a stuffed sackcloth body on an arm pole
    with sack sleeves and a broken iron-rimmed shield lashed on (Torso), a sack head under a dented kettle helm
    (Head).  Straw pokes out of every tied end and one split seam."""
    wz = mat_wood("WoodZ", "z"); wx = mat_wood("WoodX", "x"); wy = mat_wood("WoodY", "y")
    sack = mat_burlap("Sack"); rope = mat_rope("Rope"); straw = mat_straw("Straw")
    iron = mat_iron("Iron", rust=0.45)
    rnd = random.Random(23)
    # ---- Base: crossed planks, socket block, four braces, iron straps, the post
    R.add("Base", beam("PlankX", (-1.55, 0, 0.15), (1.55, 0, 0.15), 0.3, 0.44, wx, jitter=0.012, seed=1, up=(0, 1, 0)))
    R.add("Base", beam("PlankY", (0, -1.55, 0.155), (0, 1.55, 0.155), 0.31, 0.44, wy, jitter=0.012, seed=2, up=(1, 0, 0)))
    R.add("Base", beam("Socket", (0, 0, 0.3), (0, 0, 0.62), 0.66, 0.66, wz, jitter=0.01, seed=3))
    for k, (dx, dy) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        R.add("Base", beam(f"Brace{k}", (dx * 1.05, dy * 1.05, 0.3), (dx * 0.19, dy * 0.19, 1.3), 0.12, 0.16, wz,
                           jitter=0.008, seed=10 + k, up=(dy, -dx, 0) if dx or dy else (0, 0, 1)))
    for k, z in enumerate((0.38, 0.54)):
        R.add("Base", beam(f"Strap{k}", (0, 0, z - 0.03), (0, 0, z + 0.03), 0.69, 0.69, iron, bevel=0.008))
    for k in range(10):                                   # nail heads along the planks
        sx = rnd.choice((-1, 1)); ax = rnd.choice((0, 1)); d = rnd.uniform(0.45, 1.35)
        p = V((sx * d, 0, 0.3)) if ax == 0 else V((0, sx * d, 0.31))
        p += V((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 0)) if ax else V((0, rnd.uniform(-0.1, 0.1), 0))
        R.add("Base", lathe(f"Nail{k}", [(0.0, -0.01), (0.03, -0.01), (0.028, 0.008), (0.0, 0.016)], segs=6, mat=iron, c=p))
    N = 30
    zs = [0.55 + (4.95 - 0.55) * i / (N - 1) for i in range(N)]
    post = K.tube("Post", [V((0.03 * math.sin(z * 0.8), 0.02 * math.sin(z * 1.4 + 2), z)) for z in zs],
                  [0.17 + 0.018 * math.exp(-((z - 1.7) / 0.08) ** 2) for z in zs], segs=10)
    lumpy(post, 0.012, 3.0, 5); K.assign(post, wz); R.add("Base", post)
    # ---- Torso: stuffed sack body, gathered and tied at the bottom and neck
    prof = [(0.2, 2.42), (0.27, 2.47), (0.44, 2.58), (0.5, 2.72), (0.56, 2.95), (0.62, 3.3), (0.66, 3.65),
            (0.68, 3.9), (0.6, 4.12), (0.4, 4.3), (0.24, 4.42)]
    body = lathe("Body", prof, segs=22, mat=sack, ell=(1.0, 0.66),
                 jit=lambda k, j: 1.0 + (0.06 * math.sin(k * 2.2) if j in (0, 1, len(prof) - 1, len(prof) - 2) else 0.0))
    lumpy(body, 0.05, 1.9, 7)
    K.deform(body, lambda co, n: co + n * (0.018 * math.sin(math.atan2(co.y, co.x) * 9) * max(0, 1 - abs(co.z - 3.3) / 0.9) * 0.6))
    R.add("Torso", body)
    R.add("Torso", ring_tube("TieLow", (0, 0, 2.5), 0.3, 0.035, rope, segs=6, n=20, wob=0.06, seed=1, ell=(1.0, 0.72)))
    R.add("Torso", ring_tube("TieNeck", (0, 0, 4.36), 0.34, 0.035, rope, segs=6, n=20, wob=0.06, seed=2, ell=(1.0, 0.72)))
    R.add("Torso", ring_tube("Belt", (0, 0, 2.74), 0.525, 0.042, rope, segs=6, n=36, wob=0.02, seed=3, ell=(1.0, 0.7)))
    tail = K.tube("BeltTail", [V((0.36, 0.27, 2.74)), V((0.41, 0.31, 2.54)), V((0.4, 0.34, 2.32)), V((0.43, 0.33, 2.14))],
                  [0.035, 0.033, 0.03, 0.026], segs=6)
    K.assign(tail, rope); R.add("Torso", tail)                       # rope tail from the belt knot
    # arm pole + sack sleeves tied at both ends
    pole = K.tube("Pole", [V((x, 0.0, 4.02 + 0.02 * math.sin(x * 2))) for x in [-1.62 + 3.24 * i / 12 for i in range(13)]],
                  [0.075] * 13, segs=8)
    lumpy(pole, 0.008, 4.0, 9); K.assign(pole, wx); R.add("Torso", pole)
    for sg in (1, -1):
        sp = [(0.15, 0.0), (0.18, 0.08), (0.2, 0.25), (0.2, 0.47), (0.18, 0.62), (0.13, 0.74), (0.1, 0.78)]
        sl = lathe(f"Sleeve{sg}", sp, segs=12, mat=sack, ell=(1.0, 0.92))
        lumpy(sl, 0.03, 3.0, 20 + sg)
        Mx = Matrix.Translation((sg * 0.58, 0, 4.02)) @ Matrix.Rotation(sg * math.pi / 2, 4, "Y")
        sl.data.transform(Mx)
        R.add("Torso", sl)
        R.add("Torso", ring_tube(f"SleeveTie{sg}", (sg * 1.3, 0, 4.03), 0.15, 0.03, rope, axis=(1, 0, 0), segs=6, n=16, wob=0.05, seed=5 + sg))
        R.add("Torso", straws(f"StrawArm{sg}", (sg * 1.37, 0, 4.02), (sg, 0, -0.15), 22, 0.34, 0.45, straw, seed=30 + sg))
    R.add("Torso", straws("StrawLow", (0.0, 0.0, 2.44), (0, 0, -1), 26, 0.4, 0.9, straw, seed=40))
    R.add("Torso", straws("StrawNeck", (0.0, 0.0, 4.42), (0, 0, 1), 14, 0.25, 0.9, straw, seed=41))
    R.add("Torso", straws("StrawSeam", (-0.5, 0.27, 3.6), (-0.6, 0.7, 0.1), 18, 0.3, 0.35, straw, seed=42))
    # broken round shield lashed on the front (+Y): three boards, a jagged break across the top, iron rim on the
    # surviving arc, a dented rusted boss
    sr = 0.6
    sh_pieces = []
    tops = {0: [(-0.58, 0.13), (-0.45, 0.24), (-0.37, 0.18), (-0.22, 0.27)],      # three boards snapped at different
            1: [(-0.19, 0.36), (-0.07, 0.47), (0.02, 0.33), (0.1, 0.41), (0.19, 0.3)],   # heights along the grain
            2: [(0.22, 0.06), (0.36, 0.12), (0.47, -0.02), (0.58, 0.04)]}
    for bi, top in tops.items():
        a, b = top[0][0], top[-1][0]
        bottom = [(x, -math.sqrt(max(sr * sr - x * x, 0.0))) for x in [b - (b - a) * i / 8 for i in range(9)]]
        bottom = [(x, z) for (x, z) in bottom]
        poly = top + bottom
        bd = prism(f"Board{bi}", poly, -0.035, 0.035, wz, sharp_deg=30)
        K.displace_noise(bd, 0.006, 9.0, seed=bi)
        sh_pieces.append(bd)
    rim = K.tube("Rim", [V((sr * 1.0 * math.cos(math.radians(a)), 0.0, sr * 1.0 * math.sin(math.radians(a))))
                         for a in [198 + 144 * i / 20 for i in range(21)]], [0.034] * 21, segs=6)
    K.assign(rim, iron); sh_pieces.append(rim)
    boss = lathe("Boss", [(0.17, 0.0), (0.168, 0.03), (0.13, 0.065), (0.07, 0.085), (0.0, 0.09)], segs=14, mat=iron)
    boss.data.transform(Matrix.Translation((0.02, 0.035, -0.1)) @ Matrix.Rotation(-math.pi / 2, 4, "X"))
    K.deform(boss, lambda co, n: co - V((0, 1, 0)) * 0.03 * math.exp(-(((co.x - 0.07) ** 2 + (co.z + 0.06) ** 2) / 0.003)))
    sh_pieces.append(boss)
    for i, x in enumerate((-0.2, 0.2)):                       # board seams as shallow grooves: two thin iron cleats
        sh_pieces.append(beam(f"Cleat{i}", (x, -0.05, -0.5), (x, -0.05, 0.15), 0.07, 0.02, iron, bevel=0.005))
    Msh = Matrix.Translation((-0.1, 0.5, 3.3)) @ Matrix.Rotation(math.radians(6), 4, "X") @ Matrix.Rotation(math.radians(8), 4, "Y")
    for p in sh_pieces:
        p.data.transform(Msh)
        R.add("Torso", p)
    R.add("Torso", ring_tube("Lash", (-0.05, 0.06, 3.25), 0.67, 0.03, rope, axis=(0.15, 0.1, 1.0), segs=6, n=36, wob=0.02, seed=8, ell=(1.0, 0.86)))
    # ---- Head: sack head, tied neck, dented kettle helm tilted
    hp = [(0.2, 4.4), (0.24, 4.45), (0.36, 4.58), (0.42, 4.76), (0.43, 4.95), (0.38, 5.15), (0.26, 5.3), (0.0, 5.36)]
    head = lathe("SackHead", hp, segs=16, mat=sack, ell=(1.0, 0.92))
    lumpy(head, 0.035, 2.5, 31)
    R.add("Head", head)
    R.add("Head", ring_tube("HeadTie", (0, 0, 4.47), 0.25, 0.032, rope, segs=6, n=18, wob=0.06, seed=12, ell=(1.0, 0.92)))
    R.add("Head", straws("StrawHead", (0.0, 0.05, 4.46), (0.2, 0.6, -0.3), 10, 0.2, 0.7, straw, seed=43))
    HZ = -0.2                                              # seated on the sack head
    outer = [(r, z + HZ) for (r, z) in [(0.0, 5.66), (0.16, 5.64), (0.3, 5.56), (0.41, 5.4), (0.46, 5.22), (0.47, 5.06),
                                         (0.5, 5.02), (0.7, 4.94), (0.77, 4.9)]]
    inner = [(r, z + HZ) for (r, z) in [(0.74, 4.885), (0.68, 4.905), (0.49, 4.975), (0.44, 5.02), (0.43, 5.22),
                                         (0.38, 5.38), (0.28, 5.52), (0.15, 5.6), (0.0, 5.62)]]
    rings = []
    for (r, z) in outer + inner:
        if r <= 1e-6:
            rings.append([(0, 0, z)]); continue
        rings.append([(r * math.cos(TAU * k / 28), r * math.sin(TAU * k / 28), z) for k in range(28)])
    helm = loft("Helm", rings, iron, cap0=False, cap1=False, sharp_deg=60)
    def helm_wear(co, n):
        c = co.copy()
        c.z += 0.035 * math.exp(-(c.x / 0.05) ** 2) * max(0.0, (c.z - 4.85) / 0.6)              # comb ridge front-back
        d = (c - V((0.26, -0.22, 5.25))).length
        c -= n * 0.07 * math.exp(-(d / 0.12) ** 2)                                               # a deep dent
        d2 = (c - V((-0.6, 0.35, 4.72))).length
        c.z += 0.05 * math.exp(-(d2 / 0.15) ** 2)                                                # bent brim
        return c
    K.deform(helm, helm_wear)
    helm.data.transform(Matrix.Translation((0, 0, 4.75)) @ Matrix.Rotation(math.radians(9), 4, "Y") @
                        Matrix.Rotation(math.radians(-5), 4, "X") @ Matrix.Translation((0, 0, -4.75)))
    R.add("Head", helm)
    for part in ("Torso", "Head"):                             # lift the stuffed figure up the post to ~5.8 studs
        for o in R.pieces[part] + R.highs[part]:
            o.data.transform(Matrix.Translation((0, 0, LIFT)))
    return dict(height=round(5.46 + LIFT, 2))


LIFT = 0.3


# =====================================================================================================  bake
def bake(R, glow=False):
    """Cycles bakes high -> low into one 1024 atlas: colour (albedo x AO), roughness, tangent normal, metal and the
    glow mask (both baked from the materials' emission expressions)."""
    import numpy as np
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.use_denoising = False
    bk = sc.render.bake
    bk.use_clear = False; bk.margin = 6; bk.use_selected_to_active = True
    bk.cage_extrusion = 0.012; bk.max_ray_distance = 0.03
    kinds = ["color", "rough", "normal", "ao", "metal"] + (["glow"] if glow else [])
    imgs = {}
    for k in kinds:
        im = bpy.data.images.new(f"{R.name}_{k}", BAKE, BAKE, alpha=False, float_buffer=(k == "normal"))
        im.generated_color = (0.5, 0.5, 1, 1) if k == "normal" else ((1, 1, 1, 1) if k == "ao" else (0, 0, 0, 1))
        if k != "color":
            im.colorspace_settings.name = "Non-Color"
        imgs[k] = im
    tgt = bpy.data.materials.new("bake_target"); tgt.use_nodes = True
    tn = tgt.node_tree.nodes.new("ShaderNodeTexImage"); tgt.node_tree.nodes.active = tn
    for o in R.mesh_parts():
        o.data.materials.clear(); o.data.materials.append(tgt)
    for h in R.hi.values():
        h.hide_render = False
    def run(kind, img, samples, selected=True, color_only=False):
        tn.image = img; sc.cycles.samples = samples; bk.use_selected_to_active = selected
        if color_only:
            bk.use_pass_direct = False; bk.use_pass_indirect = False; bk.use_pass_color = True
        if selected:
            for part in R.order:
                bpy.ops.object.select_all(action="DESELECT")
                R.hi[part].select_set(True); R.objs[part].select_set(True)
                bpy.context.view_layer.objects.active = R.objs[part]
                bpy.ops.object.bake(type=kind)
        else:
            bpy.ops.object.select_all(action="DESELECT")
            for o in R.mesh_parts():
                o.select_set(True)
            bpy.context.view_layer.objects.active = R.mesh_parts()[0]
            bpy.ops.object.bake(type=kind)
    def surface(mode):
        """route each high material's output to its BSDF (None) or to its __metal / __glow emission."""
        for m in {m for h in R.hi.values() for m in h.data.materials if m}:
            nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            for l in list(out.inputs["Surface"].links):
                nt.links.remove(l)
            src = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED") if mode is None else nt.nodes.get("__" + mode)
            nt.links.new(src.outputs[0], out.inputs["Surface"])
    t0 = time.time()
    surface(None)
    run("DIFFUSE", imgs["color"], 4, color_only=True)
    run("ROUGHNESS", imgs["rough"], 4)
    run("NORMAL", imgs["normal"], 4)
    surface("metal"); run("EMIT", imgs["metal"], 1)
    if glow:
        surface("glow"); run("EMIT", imgs["glow"], 1)
    surface(None)
    for h in R.hi.values():
        h.hide_render = True
    sc.world = sc.world or bpy.data.worlds.new("w")
    run("AO", imgs["ao"], 48, selected=False)
    print(f"BAKE {R.name}: {time.time() - t0:.0f}s")
    def arr(im):
        return np.array(im.pixels[:], dtype=np.float32).reshape(BAKE, BAKE, 4)
    col = arr(imgs["color"]); ao = arr(imgs["ao"])
    col[..., :3] *= (0.35 + 0.65 * ao[..., :3])
    imgs["color"].pixels = col.ravel()
    paths = {}
    for k, im in imgs.items():
        if k == "ao":
            continue
        pth = os.path.join(OUT, f"{R.name}_{k if k != 'glow' else 'emissive'}.png")
        if k == "normal":
            n8 = bpy.data.images.new(f"{R.name}_normal8", BAKE, BAKE, alpha=False)
            n8.colorspace_settings.name = "Non-Color"; n8.pixels = im.pixels[:]
            n8.filepath_raw = pth; n8.file_format = "PNG"; n8.save(); imgs[k] = n8
        else:
            im.filepath_raw = pth; im.file_format = "PNG"; im.save()
        paths[k] = pth
    return imgs, paths


def final_material(R, imgs, glow=False, glow_strength=0.22):
    m, nt, b = K.node_mat(R.name + "_Metal")
    def tex(im, nonc):
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = im
        if nonc:
            im.colorspace_settings.name = "Non-Color"
        return n
    nt.links.new(tex(imgs["color"], False).outputs["Color"], b.inputs["Base Color"])
    nt.links.new(tex(imgs["rough"], True).outputs["Color"], b.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex(imgs["normal"], True).outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(tex(imgs["metal"], True).outputs["Color"], b.inputs["Metallic"])
    if glow:
        g = tex(imgs["glow"], True)
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        nt.links.new(g.outputs["Color"], mul.inputs[6]); mul.inputs[7].default_value = (*GLOW_TINT, 1)
        nt.links.new(mul.outputs[2], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = glow_strength
    for o in R.mesh_parts():
        o.data.materials.clear(); o.data.materials.append(m)
    return m


# =====================================================================================================  export
def export_weapon(R, info):
    """GLB: the weapon mesh (rest, grip at the origin) + an empty named Grip; studio json for verify_glbs with the
    grip / weld numbers."""
    import subprocess
    R.rest()
    o = R.objs[NAME]
    ex = bpy.data.collections.new("export"); bpy.context.scene.collection.children.link(ex)
    o.name = NAME + "_rig"
    flat = bpy.data.objects.new(NAME, o.data); flat.matrix_world = o.matrix_world.copy(); ex.objects.link(flat)
    grip = bpy.data.objects.new("Grip", None); grip.empty_display_type = "ARROWS"; grip.empty_display_size = 0.3
    ex.objects.link(grip)
    bpy.ops.object.select_all(action="DESELECT"); flat.select_set(True); grip.select_set(True)
    raw = os.path.join(OUT, f"{NAME}_raw.glb"); glb = os.path.join(OUT, f"{NAME}.glb")
    bpy.ops.export_scene.gltf(filepath=raw, export_format="GLB", use_selection=True, export_apply=True,
                              export_animations=False, export_yup=True, export_image_format="AUTO")
    zm = os.path.join(ENEMIES, "..", "town", "village", "tools", "glb_zero_metal.py")
    print(subprocess.run(["py", zm, raw, glb, "Metal"], capture_output=True, text=True).stdout.strip())
    os.remove(raw)
    lo = [1e9] * 3; hi = [-1e9] * 3
    for v in flat.data.vertices:
        r = K.rb(flat.matrix_world @ v.co)
        for k in range(3):
            lo[k] = min(lo[k], r[k]); hi[k] = max(hi[k], r[k])
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    g = [round(-x, 4) for x in c]
    data = dict(glbs=[dict(file=f"{NAME}.glb", min=lo, max=hi)], colliders=[], doorways=[],
                tris=K.tris(flat), measured_length=round(hi[1] - lo[1], 3),
                frame="Roblox mesh-local: origin = Grip (centre of the fist), +Y up the blade/shaft, X = blade width",
                grip=dict(node="Grip", pos_in_glb=[0, 0, 0], offset_from_meshpart_centre=g,
                          axes="+Y toward the tip, X across the blade, Z through the flat"),
                weld=dict(part0="RightHand (or LeftHand)", C0="CFrame.new(0, -0.06, 0) * CFrame.Angles(-math.pi/2, 0, 0)",
                          C1=f"CFrame.new({g[0]}, {g[1]}, {g[2]})",
                          note="blade leaves the fist on the thumb side (hand -Z): forward with the arm down, up with the "
                               "arm raised forward. If the importer half-turns meshes (as with the enemies), use "
                               "C1 * CFrame.Angles(0, math.pi, 0)."),
                **info)
    json.dump(data, open(os.path.join(OUT, f"{NAME}_studio.json"), "w"), indent=1)
    bpy.data.objects.remove(flat); bpy.data.objects.remove(grip)
    o.name = NAME
    print(f"EXPORT {NAME}: bbox {lo} .. {hi}, grip offset from MeshPart centre {g}")
    return data


LOOK_DETAIL = {"IronboundLongsword": ((0, 0, 0.2), 1.6), "WizardStaff": ((0, 0, 3.0), 1.4),
               "RogueDagger": ((0, 0, 0.35), 1.2), "TrainingDummy": ((0, 0, 4.1), 2.6)}


def look(R, path):
    """look-dev still of the procedural (pre-bake) model: Cycles, a key + rim + a dim violet-blue fill."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.device = "CPU"
    sc.render.resolution_x, sc.render.resolution_y = 1400, 900
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.022, 0.035, 1)
    lo = V((1e9,) * 3); hi = V((-1e9,) * 3)
    for o in R.mesh_parts():
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            lo = V([min(a, b) for a, b in zip(lo, p)]); hi = V([max(a, b) for a, b in zip(hi, p)])
    c = (lo + hi) / 2; size = max(hi - lo)
    for nm, loc, e, col in (("Key", (1.0, 1.2, 1.2), 18, (1.0, 0.86, 0.72)), ("Rim", (-1.3, -1.2, 1.0), 14, (0.55, 0.65, 1.0)),
                            ("Fill", (-1.2, 1.0, 0.1), 4, (0.6, 0.5, 1.0))):
        L = bpy.data.lights.new(nm, "AREA"); L.energy = e * size ** 2; L.color = col; L.size = size * 0.5
        lo_ = bpy.data.objects.new(nm, L); sc.collection.objects.link(lo_)
        lo_.location = c + V(loc) * size
        lo_.rotation_euler = (c - lo_.location).to_track_quat("-Z", "Y").to_euler()
    for h in R.hi.values():
        h.hide_render = True
    shots = []
    det = LOOK_DETAIL.get(NAME)
    views = [("front", V((0.3, 1.0, 0.12)), c, size), ("back", V((-0.55, -0.9, 0.2)), c, size)]
    if det:
        views.append(("detail", V((0.45, 1.0, 0.25)), V(det[0]), det[1]))
    for tag, d, tgt, sz in views:
        cd = bpy.data.cameras.new("c"); cd.lens = 50
        co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co)
        co.location = tgt + d.normalized() * sz * 2.6
        co.rotation_euler = (tgt - co.location).to_track_quat("-Z", "Y").to_euler()
        sc.camera = co
        sc.render.filepath = path.replace(".png", f"_{tag}.png"); bpy.ops.render.render(write_still=True)
        shots.append(sc.render.filepath)
    return shots


# =====================================================================================================  main
SPECS = {
    "IronboundLongsword": dict(build=build_longsword, weapon=True),
    "WizardStaff": dict(build=build_staff, weapon=True, glow=True),
    "RogueDagger": dict(build=build_dagger, weapon=True),
    "TrainingDummy": dict(build=build_dummy, weapon=False),
}


def dummy_rig(R):
    R.define("Base", "HumanoidRootPart", "Root", (0, 0, 0))
    R.define("Torso", "Base", "Waist", (0, 0, 2.45 + LIFT))
    R.define("Head", "Torso", "Neck", (0, 0, 4.42 + LIFT))


def dummy_anims(R):
    """idle: almost still (a slow sag-sway of the head); hit: the body rocks back on the post, the head whips and
    lags, two damped bounces, settled at 0.8 s (EnemyService plays it on damage; it never dies)."""
    R.action("idle", [(0.0, {}, (0, 0, 0)), (1.6, dict(Head=(0, 2.0, -3.0), Torso=(0.6, 0, 0)), (0, 0, 0)),
                      (3.2, {}, (0, 0, 0))], loop=True, priority="Idle")
    R.action("hit", [(0.0, {}, (0, 0, 0)),
                     (0.08, dict(Torso=(9.0, 0, 2.0), Head=(-6.0, 0, 0)), (0, 0, 0)),
                     (0.2, dict(Torso=(11.0, 0, 3.0), Head=(14.0, 3.0, 5.0)), (0, 0, 0)),
                     (0.37, dict(Torso=(-5.0, 0, -1.5), Head=(-9.0, -2.0, -3.0)), (0, 0, 0)),
                     (0.53, dict(Torso=(2.5, 0, 0.5), Head=(5.0, 1.0, 1.0)), (0, 0, 0)),
                     (0.8, {}, (0, 0, 0))], markers=[("impact", 0.0)], priority="Action")


def main():
    BE.reset()
    S = SPECS[NAME]
    if S["weapon"]:
        R = K.Rig(NAME, 0.0, (1.0, 1.0, 1.0))
        R.define(NAME, "HumanoidRootPart", "Root", (0, 0, 0))
    else:
        R = K.Rig(NAME, 0.0, (2.0, 2.0, 1.0))
        dummy_rig(R)
    info = S["build"](R)
    R.build()
    tot = sum(K.tris(o) for o in R.mesh_parts())
    print(f"PROP {NAME}: {tot} tris, parts " + ", ".join(f"{p}={K.tris(R.objs[p])}" for p in R.order))
    if MODE == "look":
        print("LOOK", look(R, os.path.join(OUT, f"look_{NAME}.png")))
        return
    BE.uv_atlas(R, None)
    imgs, paths = bake(R, glow=S.get("glow", False))
    final_material(R, imgs, glow=S.get("glow", False))
    if S["weapon"]:
        data = export_weapon(R, dict(info, tris_total=tot, maps={k: os.path.basename(v) for k, v in paths.items()},
                                     emissive=(dict(mask=f"{NAME}_emissive.png", tint=[round(c * 255) for c in GLOW_TINT], strength=1.0,
                                                    note="SurfaceAppearance.EmissiveMaskContent = the mask; only the "
                                                         "crystal is white in it") if S.get("glow") else None)))
    else:
        dummy_anims(R)
        rig = BE.rig_data(R); anims = BE.anim_data(R)
        errs = {n: BE.check_motor_math(R, rig, anims, n) for n in anims}
        print("MOTOR MATH max error per anim:", {n: round(e, 5) for n, e in errs.items()})
        assert max(errs.values()) < 1e-3, errs
        fl = BE.floor_check(R, rig, anims)
        print("FLOOR lowest y per anim (y, part, t):", {n: (round(v[0], 3), v[1], v[2]) for n, v in fl.items()})
        R.rest()
        BE.export(R, imgs, rig, anims, "Metal")
        sj = os.path.join(OUT, f"{NAME}_studio.json"); d = json.load(open(sj))
        d.update(tris=tot, parts={p: K.tris(R.objs[p]) for p in R.order}, height=info["height"],
                 maps={k: os.path.basename(v) for k, v in paths.items()},
                 frame="Roblox model-local: origin = the ground point under the base centre (HumanoidRootPart pivot), faces -Z",
                 note="Rigid parts Base / Torso / Head; build the Motor6Ds with EnemyRigBuilder (B.Build(model, "
                      "TrainingDummyData)); anims idle + hit. Keep tags TrainingDummy + Enemy and the Humanoid.")
        json.dump(d, open(sj, "w"), indent=1)
    for h in R.hi.values():
        bpy.data.objects.remove(h)
    for m in [m for m in bpy.data.materials if m.users == 0]:
        bpy.data.materials.remove(m)
    BE.save_clean_blend(os.path.join(OUT, f"{NAME}.blend"))
    print(f"DONE {NAME}: {tot} tris")


main()
