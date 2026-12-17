"""build_enemies.py - the three Sunken Crypt enemies for Dark Fantasy 3 (plan item 4, bodies half).

  blender -b --factory-startup --python-exit-code 1 -P build_enemies.py -- <CryptGhoul|BoneArcher|CryptWraith> [preview|full]

preview = geometry + flat materials + a quick turnaround (shape check); full (default) = + bake 1024 PBR, animations,
GLB, rig/anim JSON, blend.  Outputs go to art/enemies/<Name>/.

Bodies are RIGID parts on Motor6Ds with R15 names (the AI's death code breaks the joints and the parts tumble), the
HumanoidRootPart centre sits HipHeight + 1 above the ground point (EnemyService pivots the model there).
"""
import sys, os, math, random, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion, noise
import enemykit as K
V = Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NAME = ARGS[0] if ARGS else "CryptGhoul"
MODE = ARGS[1] if len(ARGS) > 1 else "full"
OUT = os.path.join(HERE, NAME)
LIB = os.environ.get("ENEMY_LIB") == "1"         # imported as a library (art/props/combat/build_combat.py)
if not LIB:
    os.makedirs(OUT, exist_ok=True)
TAU = math.pi * 2


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def lerp(a, b, t):
    return a + (b - a) * t


def chain(p0, p1, n):
    p0 = V(p0); p1 = V(p1)
    return [p0.lerp(p1, i / (n - 1)) for i in range(n)]


def bez(pts, n):
    """sample a Catmull-Rom spline through control points pts, n samples."""
    P = [V(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    segs = len(P) - 3
    for i in range(n):
        t = i / (n - 1) * segs
        k = min(int(t), segs - 1); u = t - k
        p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return out


def along(pts):
    """cumulative arc parameter 0..1 for a point list."""
    d = [0.0]
    for a, b in zip(pts, pts[1:]):
        d.append(d[-1] + (b - a).length)
    return [x / d[-1] for x in d]


def nearest_on(pts, co):
    """(index, t along polyline 0..1, closest point, tangent) for co."""
    best = None
    s = along(pts)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ab = b - a
        t = max(0.0, min(1.0, (co - a).dot(ab) / max(ab.length_squared, 1e-9)))
        p = a + ab * t
        d = (co - p).length_squared
        if best is None or d < best[0]:
            best = (d, i, lerp(s[i], s[i + 1], t), p, ab.normalized())
    return best[1:]


def shape_tube(o, spine, fn):
    """reshape a tube around its spine: fn(s, lat, fwd, up_dir) -> new offset; lat = +x side, fwd = facing side."""
    def f(co, n):
        i, s, p, tan = nearest_on(spine, co)
        d = co - p
        side = V((1, 0, 0))
        fwd = tan.cross(side).normalized()           # perpendicular to the spine, on the facing (+Y-ish) side
        if fwd.y < 0:
            fwd = -fwd
        return p + fn(s, d.dot(side), d.dot(fwd), d - side * d.dot(side) - fwd * d.dot(fwd), side, fwd)
    K.deform(o, f)


# =====================================================================================================  materials
def pbr(name, c1, c2, rough=(0.6, 0.75), scale=6.0, bump=0.25, bump_scale=40.0, c3=None, metal=0.0, mottle=3.0):
    """procedural region material (Cycles, object coords): two-colour noise mix (+ optional dark mottling c3),
    roughness range, fine bump.  Baked to the 1024 atlas later."""
    m, nt, b = K.node_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = scale; n1.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].position = 0.65; ramp.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    if c3 is not None:
        n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = mottle; n2.inputs["Detail"].default_value = 3
        nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
        r2 = nt.nodes.new("ShaderNodeValToRGB")
        r2.color_ramp.elements[0].position = 0.55; r2.color_ramp.elements[1].position = 0.72
        r2.color_ramp.elements[0].color = (0, 0, 0, 1); r2.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(n2.outputs["Fac"], r2.inputs["Fac"])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        nt.links.new(r2.outputs["Color"], mix.inputs[0]); nt.links.new(col, mix.inputs[6])
        mix.inputs[7].default_value = (*c3, 1)
        col = mix.outputs[2]
    nt.links.new(col, b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = rough
    nt.links.new(n1.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = metal
    if bump:
        n3 = nt.nodes.new("ShaderNodeTexNoise"); n3.inputs["Scale"].default_value = bump_scale; n3.inputs["Detail"].default_value = 8
        nt.links.new(tc.outputs["Object"], n3.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.02
        nt.links.new(n3.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    m.diffuse_color = (*c1, 1)
    return m


def ghoul_mats():
    return dict(
        skin=pbr("g_skin", (0.12, 0.13, 0.135), (0.19, 0.2, 0.2), rough=(0.5, 0.72), scale=5, bump=0.3, bump_scale=55,
                 c3=(0.085, 0.08, 0.095), mottle=2.5),
        horn=pbr("g_horn", (0.3, 0.26, 0.18), (0.1, 0.08, 0.06), rough=(0.35, 0.55), scale=14, bump=0.1),
        cloth=pbr("g_cloth", (0.045, 0.04, 0.035), (0.085, 0.075, 0.06), rough=(0.85, 0.95), scale=9, bump=0.4, bump_scale=90,
                  c3=(0.025, 0.025, 0.025), mottle=4),
        rope=pbr("g_rope", (0.11, 0.09, 0.065), (0.06, 0.05, 0.035), rough=(0.85, 0.95), scale=30, bump=0.5, bump_scale=120),
        eye=pbr("g_eye", (0.14, 0.145, 0.13), (0.09, 0.095, 0.09), rough=(0.2, 0.3), scale=20, bump=0.0),
    )


# =====================================================================================================  limb helpers
def spine_frame(a, b, front=(0, 1, 0)):
    """unit along (a->b) and a perpendicular 'front' in the plane of front."""
    s_ = (V(b) - V(a)).normalized()
    f = V(front) - s_ * s_.dot(V(front))
    return s_, f.normalized()


def limb(m, a, b, r0, r1, bulge=None, n=3):
    """a tapered limb segment a->b (capsule chain) + an optional muscle belly bulge=(t, (rx, ralong, rz), offset vec)."""
    a = V(a); b = V(b)
    pts = [a.lerp(b, i / n) for i in range(n + 1)]
    m.chain(pts, [lerp(r0, r1, i / n) for i in range(n + 1)])
    if bulge:
        t, rr, off = bulge
        d = (b - a).normalized()
        m.ellip(a.lerp(b, t) + V(off), rr, rot=K.look_quat(d, V(off) if V(off).length > 1e-6 else V((0, 1, 0)).cross(d)))


def finger(m, base, d, curl, lens, radii, bend=(14, 26, 30)):
    """knuckled finger from base along d, each segment bending toward curl; returns (tip, tip dir)."""
    p = V(base); d = V(d).normalized(); c = V(curl).normalized()
    axis = d.cross(c).normalized()
    pts = [p]
    for L, ang in zip(lens, bend):
        d = (Matrix.Rotation(math.radians(ang), 3, axis) @ d).normalized()
        p = p + d * L
        pts.append(p)
    m.chain(pts, radii)
    for q, r in zip(pts[1:-1], radii[1:-1]):
        m.ball(q, r * 1.12)                            # knuckles
    return pts[-1], d


def claw(base, d, curl, L, r):
    d = V(d).normalized()
    return K.cone("claw", base - d * r, base + d * L, r, 0.002, segs=6, rings=3, bend=V(curl).normalized() * L * 0.45)


# =====================================================================================================  CRYPT GHOUL
def ghoul(R):
    """hunched, gaunt, long-armed corpse-eater: stretched grey-blue skin over ribs, spine and scapulae, a long
    skull with deep sockets and a hanging jaw of yellowed teeth, knuckled fingers with short black claws, a rag
    loincloth on a rope belt.  ~5.7 tall hunched (6.6 if it stood up)."""
    M = ghoul_mats()
    rnd = random.Random(11)
    piv = dict(root=(0, 0.0, 2.88), waist=(0, 0.06, 3.16), neck=(0, 1.02, 4.9),
               shL=(-0.8, 0.66, 4.4), elL=(-1.08, 0.84, 3.1), wrL=(-1.08, 1.06, 1.82),
               hipL=(-0.44, 0.02, 2.74), knL=(-0.56, 0.5, 1.62), anL=(-0.5, -0.14, 0.46))
    def mx(p):
        return (-p[0], p[1], p[2])
    X = V((1, 0, 0))
    # ------------------------------------------------ UpperTorso: waist, rib cage, ribs, scapulae, spine, clavicles
    m = K.Meta("torso", res=0.02)
    cl = bez([(0, 0.0, 3.08), (0, 0.18, 3.55), (0, 0.46, 4.08), (0, 0.76, 4.52), (0, 0.98, 4.84)], 13)
    m.chain(cl[:6], [0.29, 0.28, 0.27, 0.29, 0.33, 0.38])
    s_, fr = spine_frame(cl[3], cl[11])
    rc = V((0, 0.6, 4.3)) + fr * 0.06
    RC = (0.6, 0.62, 0.43)                             # rib cage half sizes: lateral, along the spine, front-back
    m.ellip(rc, RC, rot=K.look_quat(s_, fr))
    def cage(l, a, out=0.0):
        """point on the rib cage at spine offset l (from rc) and angle a (0 = sternum, pi = spine), left side x<0 for a>0."""
        k = max(0.0, 1 - (l / RC[1]) ** 2) ** 0.5
        return rc + s_ * l + X * (-math.sin(a) * (RC[0] * k + out)) + fr * (math.cos(a) * (RC[2] * k + out))
    for i in range(7):                                 # ribs: sloping arcs from the spine round to the sternum
        l0 = -0.36 + i * 0.115
        reach = 0.12 if i >= 2 else 0.55                # the two lowest are short floating ribs
        for sx in (-1, 1):
            pts = []
            for j in range(9):
                a = math.pi * (1 - j / 8) * (1 - reach * 0.9) + 0.12 + reach * 1.6
                l = l0 - 0.26 * (1 - math.cos(math.pi - a)) / 2 * (1 if i < 5 else 0.7) + rnd.uniform(-0.01, 0.01)
                p = cage(l, a, out=-0.005)
                pts.append(V((p.x * -sx if False else (p.x if sx < 0 else -p.x), p.y, p.z)))
            m.chain(pts, [0.034] * 8 + [0.026])
            if i < 6:                                  # intercostal hollows on the flanks
                for j in (3, 4, 5):
                    a = math.pi * (1 - j / 8) * 0.92 + 0.12
                    l = l0 + 0.057 - 0.26 * (1 - math.cos(math.pi - a)) / 2
                    p = cage(l, a, out=0.03)
                    p = V((p.x if sx < 0 else -p.x, p.y, p.z))
                    m.ball(p, 0.045, neg=True)
    m.capsule(cage(0.42, 0.0, 0.0), cage(-0.28, 0.0, 0.0), 0.05)   # sternum
    for sx in (-1, 1):                                 # scapulae: thin plates on the back
        c = cage(0.02, math.pi * 0.76, 0.0); c = V((c.x if sx < 0 else -c.x, c.y, c.z))
        m.ellip(c, (0.22, 0.27, 0.05), rot=K.look_quat(s_, (c - rc).normalized()))
    for k in range(11):                                # spine knobs down the back, into the waist
        t = 0.05 + k * 0.07
        p = cl[min(int(t * 12), 11)].lerp(cl[min(int(t * 12) + 1, 12)], (t * 12) % 1)
        s2, f2 = spine_frame(cl[max(int(t * 12) - 1, 0)], cl[min(int(t * 12) + 1, 12)])
        rr = 0.27 if t < 0.35 else RC[2] * 0.95
        m.ball(p - f2 * rr, 0.055 if t > 0.3 else 0.05)
    bel = cl[3] + fr * 0.42 + V((0, 0, -0.05))         # sunken belly under the ribs
    m.ball(bel, 0.17, neg=True)
    for sx in (-1, 1):
        sh = V(piv["shL"]) if sx < 0 else V(mx(piv["shL"]))
        nb = V((sx * 0.12, 0.86, 4.9))
        dtr = (sh - nb).normalized()
        m.ellip(nb.lerp(sh, 0.45) + V((0, -0.06, -0.06)), (0.36, 0.2, 0.11),
                rot=V((1, 0, 0)).rotation_difference(dtr), stiff=1.6)          # trapezius: a sloping mass, not a bar
        m.ball(sh + V((sx * -0.03, -0.02, -0.02)), 0.15)                           # shoulder head
        c0 = cage(0.56, 0.16, -0.03); c1 = cage(0.5, 0.75, -0.02)
        c0 = V((c0.x if sx < 0 else -c0.x, c0.y, c0.z)); c1 = V((c1.x if sx < 0 else -c1.x, c1.y, c1.z))
        m.chain([c0, c1, sh + V((sx * -0.06, 0.06, 0.04))], [0.04, 0.036, 0.04])     # clavicle, lying on the chest
    R.add("UpperTorso", m.mesh(3500, mat=M["skin"], seed=1))
    # ------------------------------------------------ LowerTorso: pelvis, hip bones, rope belt, rag loincloth
    m = K.Meta("pelvis", res=0.02)
    m.ellip((0, 0.0, 2.92), (0.42, 0.3, 0.27))
    m.ball((0, 0.03, 3.14), 0.27)
    m.ball((0, -0.24, 2.98), 0.13)
    for sx in (-1, 1):
        m.ball((sx * 0.35, 0.1, 3.1), 0.1)
        m.ball((sx * 0.4, 0.02, 2.78), 0.17)
    R.add("LowerTorso", m.mesh(1200, mat=M["skin"], seed=2))
    belt = []
    for k in range(2):                                 # twisted rope: two strands
        pts = []; rad = []
        for i in range(33):
            a = i / 32 * TAU
            tw = a * 6 + k * TAU / 2
            pts.append(V((math.sin(a) * (0.46 + 0.025 * math.cos(tw)), math.cos(a) * (0.34 + 0.025 * math.cos(tw)) + 0.02,
                          3.08 + 0.025 * math.sin(tw) - 0.03 * math.cos(a))))
            rad.append(0.028)
        belt.append(K.tube("rope", pts, rad, segs=5, cap_start=False, cap_end=False))
    rope = K.join(belt, "rope"); K.assign(rope, M["rope"]); R.add("LowerTorso", rope)
    def rag(a0, a1, rbelt, L0, seed, flare):
        rr = random.Random(seed)
        nu = 12
        cuts = [L0 * rr.uniform(0.6, 1.0) for _ in range(nu + 1)]
        for j in range(2, nu, 4):                      # torn notches
            cuts[j] *= 0.55
        def f(u, v):
            a = lerp(a0, a1, u)
            L = lerp(cuts[min(int(u * nu), nu)], cuts[min(int(u * nu) + 1, nu)], (u * nu) % 1)
            hang = v * L
            r = rbelt + flare * v + 0.02 * noise.noise(V((u * 6, v * 4, seed)))
            sag = 0.03 * math.sin(u * math.pi * 3 + seed) * v
            return V((math.sin(a) * r * 1.22, math.cos(a) * r + 0.02, 3.06 - hang + sag))
        o = K.grid_surface("rag", f, nu, 8, thick=0.022)
        K.displace_noise(o, 0.025, 5.0, seed)
        K.assign(o, M["cloth"])
        return o
    R.add("LowerTorso", rag(-0.75, 0.75, 0.355, 0.95, 3, 0.2))
    R.add("LowerTorso", rag(math.pi - 0.95, math.pi + 0.95, 0.36, 0.8, 5, 0.12))
    # ------------------------------------------------ Head: long skull, sockets, cheekbones, neck + tendons; hanging jaw
    m = K.Meta("skull", res=0.012)
    m.ellip((0, 1.34, 5.38), (0.29, 0.36, 0.32), rot=(-0.2, 0, 0))     # long cranium
    m.ellip((0, 1.6, 5.17), (0.155, 0.15, 0.12), rot=(0.2, 0, 0))      # upper jaw
    m.capsule((-0.14, 1.65, 5.41), (0.14, 1.65, 5.41), 0.045)          # brow ridge
    for sx in (-1, 1):
        m.ball((sx * 0.17, 1.56, 5.25), 0.07)                          # cheekbones
        m.capsule((sx * 0.17, 1.56, 5.25), (sx * 0.25, 1.34, 5.24), 0.045)  # zygomatic arch
        m.ball((sx * 0.115, 1.72, 5.31), 0.095, neg=True)              # eye sockets
        m.ball((sx * 0.28, 1.42, 5.37), 0.075, neg=True)               # temple hollows
        m.ball((sx * 0.135, 1.66, 5.1), 0.055, neg=True)               # hollow cheeks
        m.capsule((sx * 0.15, 1.32, 5.16), (sx * 0.06, 1.04, 4.9), 0.038)   # neck tendons
    m.ball((0, 1.77, 5.2), 0.042, neg=True)                            # nasal cavity
    m.capsule((0, 0.96, 4.84), (0, 1.24, 5.14), 0.135)                 # neck
    R.add("Head", m.mesh(2300, mat=M["skin"], seed=3))
    m = K.Meta("jaw", res=0.012)
    for sx in (-1, 1):
        pts = [V((sx * 0.21, 1.38, 5.15)), V((sx * 0.19, 1.43, 4.98)), V((sx * 0.14, 1.62, 4.9)), V((sx * 0.05, 1.74, 4.87))]
        m.chain(pts, [0.048, 0.052, 0.047, 0.05])
    m.ball((0, 1.76, 4.87), 0.056)
    m.ellip((0, 1.55, 4.93), (0.12, 0.18, 0.045))                      # floor of the mouth
    R.add("Head", m.mesh(700, mat=M["skin"], seed=4))
    teeth = []
    for k in range(10):                                                # uneven yellowed teeth, a few missing
        if k in (2, 7):
            continue
        a = -0.95 + 1.9 * k / 9
        tx, ty = 0.14 * math.sin(a), 1.58 + 0.15 * math.cos(a)
        L = rnd.uniform(0.07, 0.12) * (1.3 if k in (3, 6) else 1)
        teeth.append(K.cone("tu", (tx, ty, 5.09), (tx * 1.02, ty + 0.012, 5.09 - L), 0.021, 0.004, segs=6, rings=2))
    for k in range(9):
        if k == 4:
            continue
        a = -0.9 + 1.8 * k / 8
        bx, by = 0.12 * math.sin(a), 1.6 + 0.13 * math.cos(a)
        L = rnd.uniform(0.05, 0.1)
        teeth.append(K.cone("tl", (bx, by, 4.9), (bx, by + 0.01, 4.9 + L), 0.02, 0.004, segs=6, rings=2))
    t = K.join(teeth, "teeth"); K.assign(t, M["horn"]); R.add("Head", t)
    for sx in (-1, 1):                                                 # dull, filmed eyes deep in the sockets (no glow)
        e = K.ellipsoid("eye", (sx * 0.112, 1.635, 5.3), 0.032, segs=10, rings=6); K.assign(e, M["eye"]); R.add("Head", e)
    # ------------------------------------------------ arms: deltoid, bicep, bony elbow, sinewy forearm, long hands
    for side, sx in (("Left", -1), ("Right", 1)):
        P = (lambda k: V(piv[k])) if sx < 0 else (lambda k: V(mx(piv[k])))
        sh, el, wr = P("shL"), P("elL"), P("wrL")
        d1 = (el - sh).normalized(); d2 = (wr - el).normalized()
        m = K.Meta("uarm", res=0.016)
        m.ellip(sh + V((sx * 0.06, 0, -0.08)), (0.17, 0.26, 0.18), rot=K.look_quat(d1, X * sx))
        limb(m, sh, el, 0.12, 0.1, bulge=(0.45, (0.11, 0.24, 0.1), V((0, 0.05, 0))))
        m.ellip(sh.lerp(el, 0.55) + V((0, -0.05, 0)), (0.1, 0.26, 0.09), rot=K.look_quat(d1, V((0, -1, 0))))
        m.ball(el + V((0, -0.05, 0.02)), 0.105)                 # olecranon
        R.add(side + "UpperArm", m.mesh(700, mat=M["skin"], seed=5 + sx))
        m = K.Meta("farm", res=0.016)
        m.ball(el, 0.1)
        limb(m, el, wr, 0.1, 0.062, bulge=(0.28, (0.105, 0.3, 0.09), V((sx * 0.03, 0.03, 0))))
        m.capsule(el + d2 * 0.1 + V((0, -0.06, 0)), wr + V((0, -0.03, 0)), 0.035)   # ulna ridge
        m.ball(wr + V((sx * 0.03, 0, 0)), 0.06)
        R.add(side + "LowerArm", m.mesh(600, mat=M["skin"], seed=7 + sx))
        # hand: palm faces the body; fingers spread front-to-back and curl inward
        curl = X * -sx
        fwd = V((0, 1, 0))
        m = K.Meta("hand", res=0.011)
        pc = wr + d2 * 0.2
        m.ellip(pc, (0.13, 0.2, 0.06), rot=K.look_quat(d2, X))
        m.capsule(wr, pc, 0.06)
        claws = []
        for f in range(4):
            off = (f - 1.5) * 0.072 + 0.02
            base = pc + d2 * 0.17 + fwd * off + curl * 0.01
            lens = [(0.17, 0.2, 0.19, 0.15)[f], (0.13, 0.15, 0.14, 0.11)[f], (0.1, 0.11, 0.1, 0.08)[f]]
            tip, td = finger(m, base, d2 + fwd * off * 0.8, curl, lens, [0.038, 0.034, 0.029, 0.024],
                             bend=(12 + 4 * f, 22 + rnd.uniform(-4, 6), 26))
            claws.append(claw(tip, td, curl, 0.11, 0.023))
        tb = pc + fwd * 0.13 + curl * 0.04 - d2 * 0.08
        tip, td = finger(m, tb, d2 * 0.6 + fwd * 0.6 + curl * 0.25, curl, [0.13, 0.1, 0.08], [0.045, 0.04, 0.033, 0.026],
                         bend=(10, 18, 20))
        claws.append(claw(tip, td, curl, 0.1, 0.024))
        R.add(side + "Hand", m.mesh(1000, mat=M["skin"], seed=9 + sx))
        c = K.join(claws, "claws"); K.assign(c, M["horn"]); R.add(side + "Hand", c)
        # ------------------------------------------------ legs: wiry thigh, bony knee, calf, long three-toed feet
        hp, kn, an = P("hipL"), P("knL"), P("anL")
        d3 = (kn - hp).normalized(); d4 = (an - kn).normalized()
        m = K.Meta("thigh", res=0.018)
        m.ball(hp + d3 * 0.06, 0.14)
        limb(m, hp + d3 * 0.06, kn, 0.14, 0.105, bulge=(0.45, (0.13, 0.36, 0.12), V((0, 0.06, 0))))
        m.ellip(hp.lerp(kn, 0.5) + V((0, -0.06, 0)), (0.11, 0.34, 0.1), rot=K.look_quat(d3, V((0, -1, 0))))
        m.ball(kn + V((0, 0.07, 0.03)), 0.1)                    # kneecap
        R.add(side + "UpperLeg", m.mesh(750, mat=M["skin"], seed=11 + sx))
        m = K.Meta("shin", res=0.016)
        m.ball(kn, 0.11)
        limb(m, kn, an, 0.1, 0.065)
        m.ellip(kn.lerp(an, 0.3) + V((0, -0.07, 0)), (0.1, 0.26, 0.1), rot=K.look_quat(d4, V((0, -1, 0))))   # calf
        m.capsule(kn + d4 * 0.1 + V((0, 0.07, 0)), an + V((0, 0.05, 0)), 0.04)       # shin bone ridge
        m.ball(an, 0.075)
        R.add(side + "LowerLeg", m.mesh(600, mat=M["skin"], seed=13 + sx))
        m = K.Meta("foot", res=0.012)
        heel = V((an.x, an.y - 0.04, 0.115))
        m.capsule(an, heel, 0.085)
        m.ball(heel, 0.095)
        mt = V((an.x + sx * 0.02, an.y + 0.46, 0.1))
        m.capsule(an + V((0, 0.04, -0.04)), mt, 0.085)
        m.capsule(heel, mt, 0.075)
        fclaws = []
        for t_ in range(3):
            ox = (t_ - 1) * 0.085
            base = mt + V((ox * 1.1 * -sx, 0.02, -0.02))
            tip, td = finger(m, base, V((ox * 0.5 * -sx, 1, -0.02)), V((0, 0, -1)), [0.14, 0.1, 0.07],
                             [0.05, 0.044, 0.037, 0.03], bend=(-6, 10, 18))
            fclaws.append(claw(tip, td, V((0, 0, -0.4)), 0.1, 0.028))
        R.add(side + "Foot", m.mesh(650, mat=M["skin"], seed=15 + sx))
        c = K.join(fclaws, "fclaws"); K.assign(c, M["horn"]); R.add(side + "Foot", c)
    # ------------------------------------------------ rig
    R.define("LowerTorso", "HumanoidRootPart", "Root", piv["root"])
    R.define("UpperTorso", "LowerTorso", "Waist", piv["waist"])
    R.define("Head", "UpperTorso", "Neck", piv["neck"])
    for side, sx in (("Left", -1), ("Right", 1)):
        P = (lambda k: piv[k]) if sx < 0 else (lambda k: mx(piv[k]))
        R.define(side + "UpperArm", "UpperTorso", side + "Shoulder", P("shL"))
        R.define(side + "LowerArm", side + "UpperArm", side + "Elbow", P("elL"))
        R.define(side + "Hand", side + "LowerArm", side + "Wrist", P("wrL"))
        R.define(side + "UpperLeg", "LowerTorso", side + "Hip", P("hipL"))
        R.define(side + "LowerLeg", side + "UpperLeg", side + "Knee", P("knL"))
        R.define(side + "Foot", side + "LowerLeg", side + "Ankle", P("anL"))




# =====================================================================================================  preview
def preview(R):
    sc = bpy.context.scene
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.07, 1)
    for (loc, e) in (((4, 5, 7), 900), ((-5, 2, 4), 250), ((0, -6, 6), 500)):
        L = bpy.data.lights.new("l", "AREA"); L.energy = e; L.size = 3
        lo = bpy.data.objects.new("l", L); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (V((0, 0, 3)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 900, 1000
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 50
    hz = max(v.co.z for o in R.mesh_parts() for v in o.data.vertices for _ in [0]) if False else None
    head = R.objs.get("Head")
    hc = (head.matrix_world.translation + V((0, 0.35, 0.3))) if head else V((0, 0, 3))
    for nm, d, tgt, dist in (("front", (0.0, 1, 0.12), V((0, 0, 3.2)), 14), ("q34", (0.75, 0.8, 0.2), V((0, 0, 3.2)), 14),
                             ("side", (1, 0.0, 0.1), V((0, 0, 3.2)), 14), ("head", (0.5, 1, 0.15), hc, 3.2),
                             ("back", (-0.6, -1, 0.3), V((0, 0, 3.2)), 14)):
        dv = V(d).normalized()
        cam.location = tgt + dv * dist
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(OUT, f"preview_{nm}.png")
        bpy.ops.render.render(write_still=True)


# =====================================================================================================  BONE ARCHER
def archer_mats():
    return dict(
        bone=pbr("a_bone", (0.15, 0.135, 0.11), (0.24, 0.22, 0.18), rough=(0.55, 0.8), scale=7, bump=0.35, bump_scale=60,
                 c3=(0.07, 0.065, 0.055), mottle=3.5),
        iron=pbr("a_iron", (0.11, 0.105, 0.1), (0.2, 0.19, 0.18), rough=(0.45, 0.7), scale=9, bump=0.3, bump_scale=45,
                 c3=(0.13, 0.06, 0.03), mottle=5),
        leather=pbr("a_leather", (0.05, 0.034, 0.024), (0.085, 0.06, 0.04), rough=(0.6, 0.8), scale=12, bump=0.25,
                    bump_scale=70, c3=(0.03, 0.025, 0.02), mottle=6),
        cloth=pbr("a_cloth", (0.03, 0.032, 0.036), (0.06, 0.062, 0.066), rough=(0.85, 0.95), scale=8, bump=0.4,
                  bump_scale=90, c3=(0.02, 0.02, 0.022), mottle=4),
        wood=pbr("a_wood", (0.07, 0.042, 0.024), (0.12, 0.075, 0.042), rough=(0.5, 0.7), scale=40, bump=0.15),
        sinew=pbr("a_sinew", (0.12, 0.105, 0.08), (0.08, 0.07, 0.055), rough=(0.6, 0.7), scale=30, bump=0.0),
        feather=pbr("a_feather", (0.09, 0.09, 0.095), (0.16, 0.16, 0.165), rough=(0.7, 0.85), scale=25, bump=0.2),
    )


ARCHER_METAL = {"a_iron": 0.8}


def long_bone(m, a, b, r, rend, twin=None):
    """a bone shaft a->b with knobbed ends; twin = lateral axis for double condyles at b."""
    a = V(a); b = V(b)
    m.capsule(a, b, r)
    m.ball(a, rend)
    if twin is not None:
        t = V(twin).normalized() * rend * 0.55
        m.ball(b + t, rend * 0.8); m.ball(b - t, rend * 0.8)
    else:
        m.ball(b, rend)


def bone_finger(m, base, d, curl, lens, r, bend):
    tip, td = finger(m, base, d, curl, lens, [r, r * 0.9, r * 0.8, r * 0.7], bend=bend)
    return tip, td


def archer(R):
    """a tall armoured skeleton archer: real bones (skull with deep empty sockets, separate ribs, vertebrae, pelvis,
    paired forearm and shin bones), a dented rusted kettle helm, a pauldron of three lames, a broken breastplate scrap,
    tassets on a leather belt, a leather bracer, a torn cloak and a quiver.  The bow (and its string halves and the
    arrow) are added after the body (they need the solved draw pose)."""
    M = archer_mats()
    R.mats = M
    rnd = random.Random(23)
    piv = dict(root=(0, 0, 3.0), waist=(0, -0.08, 3.35), neck=(0, -0.02, 5.12),
               shL=(-0.66, -0.04, 4.9), elL=(-0.76, -0.06, 3.86), wrL=(-0.8, 0.0, 2.95),
               hipL=(-0.3, 0.0, 2.95), knL=(-0.33, 0.04, 1.6), anL=(-0.34, -0.06, 0.3))
    R.piv = piv
    def mx(p):
        return (-p[0], p[1], p[2])
    X = V((1, 0, 0))
    # ------------------------------------------------ UpperTorso: separate ribs on a vertebral column, sternum, clavicles, scapulae
    m = K.Meta("ribs", res=0.011)
    rc = V((0, 0.06, 4.38)); RC = (0.47, 0.5, 0.34)
    s_ = V((0, 0, 1)); fr = V((0, 1, 0))
    def cage(l, a, out=0.0, sx=-1):
        k = max(0.0, 1 - (l / RC[1]) ** 2) ** 0.5
        p = rc + s_ * l + X * (-math.sin(a) * (RC[0] * k + out)) + fr * (math.cos(a) * (RC[2] * k + out))
        return p if sx < 0 else V((-p.x, p.y, p.z))
    for i in range(9):
        l0 = -0.42 + i * 0.1
        reach = 0.75 if i == 0 else (0.45 if i == 1 else 0.06)
        for sx in (-1, 1):
            if i == 3 and sx == 1:                     # a broken rib
                reach = 0.5
            pts = []
            for j in range(9):
                a = math.pi * (1 - j / 8) * (1 - reach * 0.85) + 0.18 + reach * 2.2
                l = l0 - 0.24 * (1 - math.cos(math.pi - a)) / 2 + 0.01 * math.sin(j * 1.7 + i)
                pts.append(cage(l, a, sx=sx))
            m.chain(pts, [0.03] * 8 + [0.024])
    m.capsule(cage(0.42, 0.0), cage(-0.12, 0.0), 0.035)                 # sternum
    m.ellip(cage(0.44, 0.0) + V((0, 0, 0.02)), (0.09, 0.03, 0.07), rot=(0, 0, 0))
    for k in range(15):                                                 # vertebrae: bodies + spinous processes
        z = 3.38 + k * 0.115
        y = -0.16 + 0.04 * math.sin((z - 3.3) / 1.8 * math.pi) - (0.06 if z > 3.9 else 0)
        m.ellip((0, y, z), (0.07, 0.065, 0.045))
        m.capsule((0, y - 0.04, z), (0, y - 0.15, z - 0.05), 0.022)
        if z > 3.85:
            for sx in (-1, 1):
                m.capsule((sx * 0.02, y - 0.03, z), (sx * 0.1, y - 0.06, z + 0.01), 0.018)
    for sx in (-1, 1):
        sh = V(piv["shL"]) if sx < 0 else V(mx(piv["shL"]))
        m.chain([V((sx * 0.06, 0.34, 4.86)), V((sx * 0.35, 0.22, 4.93)), sh + V((sx * -0.05, 0.06, 0.04))], [0.03, 0.026, 0.03])
        c = V((sx * 0.34, -0.3, 4.56))
        m.ellip(c, (0.17, 0.04, 0.24), rot=(0, 0, sx * 0.35))          # scapula
        m.ellip(c + V((0, -0.04, 0.12)), (0.15, 0.03, 0.02))            # its spine ridge
        m.ball(sh + V((sx * -0.08, 0.0, 0.0)), 0.06)                   # glenoid
    R.add("UpperTorso", m.mesh(3400, mat=M["bone"], seed=21, detail=((0.003, 30.0), (0.006, 9.0))))
    # broken breastplate scrap over the upper left chest (rusted iron) + leather baldric
    def plate(name, fn, nu, nv, th, mat, seed=0, amp=0.01):
        o = K.grid_surface(name, fn, nu, nv, thick=th)
        if amp:
            K.displace_noise(o, amp, 4.0, seed)
        K.assign(o, mat)
        return o
    br = random.Random(9)
    jag = [br.uniform(0.0, 0.22) + (0.12 if j % 3 == 1 else 0) for j in range(11)]
    def breast(u, v):
        a = lerp(-0.05, 1.15, u)
        zb = 4.3 + jag[min(int(u * 10), 10)] + 0.15 * u                 # broken lower edge, higher toward the side
        z = lerp(4.84 - 0.06 * u, zb, v)
        rr = 0.43 + 0.06 * math.sin(v * math.pi) - 0.03 * u
        return V((-math.sin(a) * rr * 1.06, 0.1 + math.cos(a) * rr * 0.88, z))
    R.add("UpperTorso", plate("breast", breast, 10, 6, 0.03, M["iron"], 1, 0.012))
    bal = [V((math.sin(a) * 0.52, 0.06 + math.cos(a) * 0.38, 4.35 + 0.42 * math.cos(a + 0.75))) for a in [i / 24 * TAU for i in range(25)]]
    o = K.tube("baldric", bal, [(0.012, 0.055)] * 25, segs=4, cap_start=False, cap_end=False); K.assign(o, M["leather"])
    R.add("UpperTorso", o)
    # quiver on the back, arrows over the right shoulder
    qa = V((-0.28, -0.52, 3.6)); qb = V((0.24, -0.5, 4.95))
    qd = (qb - qa).normalized()
    qv = K.tube("quiver", [qa.lerp(qb, i / 6) for i in range(7)], [0.13, 0.14, 0.14, 0.14, 0.145, 0.15, 0.15], segs=10, cap_end=False)
    K.displace_noise(qv, 0.01, 6.0, 3); K.assign(qv, M["leather"]); R.add("UpperTorso", qv)
    arrows = []; fl = []
    for k in range(6):
        o2 = V((math.cos(k * 2.1) * 0.08, 0, math.sin(k * 2.1) * 0.08))
        b0 = qb + o2 - qd * 0.3; b1 = qb + o2 + qd * 0.45 + V((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 0))
        arrows.append(K.tube("shaft", [b0, b1], [0.012, 0.012], segs=4))
        for f in range(3):
            ang = f * TAU / 3 + k
            n = qd.cross(V((math.cos(ang), math.sin(ang), 0))).normalized() * 0.045
            fl.append(K.grid_surface("fl", lambda u, v, b1=b1, n=n: b1 - qd * (0.05 + 0.2 * u) + n * v * (1 - 0.4 * u), 2, 1))
    o = K.join(arrows, "shafts"); K.assign(o, M["wood"]); R.add("UpperTorso", o)
    o = K.join(fl, "fletch"); K.assign(o, M["feather"]); R.add("UpperTorso", o)
    # torn cloak from the shoulders down the back
    cr = random.Random(5)
    hem = [cr.uniform(0.75, 1.0) for _ in range(15)]
    for j in range(1, 14, 3):
        hem[j] *= 0.6
    def cloak(u, v):
        a = lerp(math.pi * 0.55, math.pi * 1.45, u)
        L = lerp(hem[min(int(u * 14), 14)], hem[min(int(u * 14) + 1, 14)], (u * 14) % 1) * 2.4
        z = 4.98 - v * L
        r = 0.56 + 0.22 * v + 0.03 * noise.noise(V((u * 5, v * 3, 1)))
        return V((math.sin(a) * r * 1.05, -0.06 + math.cos(a) * r * 0.82 - 0.06 * v, z + 0.04 * math.sin(u * 9) * v))
    o = K.grid_surface("cloak", cloak, 14, 10, thick=0.025); K.displace_noise(o, 0.03, 4, 7); K.assign(o, M["cloth"])
    R.add("UpperTorso", o)
    # ------------------------------------------------ LowerTorso: pelvis, belt, two tassets
    m = K.Meta("pelvis", res=0.012)
    for sx in (-1, 1):
        m.ellip((sx * 0.27, -0.02, 3.2), (0.2, 0.08, 0.18), rot=(0.2, sx * 0.5, sx * -0.35))   # iliac wings
        m.ball((sx * 0.3, 0.02, 2.96), 0.085)                                                # sockets
        m.capsule((sx * 0.3, 0.02, 2.96), (sx * 0.14, 0.14, 2.86), 0.04)
        m.capsule((sx * 0.3, 0.0, 2.92), (sx * 0.2, -0.04, 2.78), 0.035)                     # ischium
        m.capsule((sx * 0.2, -0.04, 2.78), (sx * 0.08, 0.14, 2.84), 0.03)
    m.capsule((-0.1, 0.16, 2.86), (0.1, 0.16, 2.86), 0.035)
    m.ellip((0, -0.16, 3.12), (0.12, 0.05, 0.17), rot=(-0.3, 0, 0))                            # sacrum
    m.ellip((0, -0.12, 3.32), (0.07, 0.065, 0.045))                                            # last lumbar
    R.add("LowerTorso", m.mesh(900, mat=M["bone"], seed=22, detail=((0.003, 30.0), (0.006, 9.0))))
    belt = [V((math.sin(a) * 0.44, -0.02 + math.cos(a) * 0.33, 3.18 - 0.05 * math.cos(a))) for a in [i / 24 * TAU for i in range(25)]]
    o = K.tube("belt", belt, [(0.06, 0.014)] * 25, segs=4, cap_start=False, cap_end=False); K.assign(o, M["leather"])
    o.data.transform(Matrix.Identity(4)); R.add("LowerTorso", o)
    for sx in (-1, 1):
        def tasset(u, v, sx=sx):
            a = sx * lerp(0.15, 0.95, u)
            r = 0.4 + 0.1 * v
            return V((math.sin(a) * r * 1.1, math.cos(a) * r * 0.9 - 0.02, 3.14 - v * (0.55 if sx < 0 else 0.42)))
        R.add("LowerTorso", plate("tasset", tasset, 5, 4, 0.025, M["iron"], 4 + sx, 0.012))
        for k in range(2):                                                                 # rivets
            a = sx * (0.35 + k * 0.4)
            o = K.ellipsoid("rivet", (math.sin(a) * 0.45, math.cos(a) * 0.37, 3.08), 0.018, segs=6, rings=4)
            K.assign(o, M["iron"]); R.add("LowerTorso", o)
    # ------------------------------------------------ Head: skull, mandible, teeth, cervical vertebrae; kettle helm
    m = K.Meta("skull", res=0.009)
    hc = V((0, 0.02, 5.56))
    m.ellip(hc, (0.25, 0.3, 0.27), rot=(-0.12, 0, 0))
    m.ellip(hc + V((0, 0.24, -0.2)), (0.14, 0.12, 0.1))                 # maxilla
    m.capsule(hc + V((-0.13, 0.27, -0.0)), hc + V((0.13, 0.27, -0.0)), 0.04)   # brow
    for sx in (-1, 1):
        m.ball(hc + V((sx * 0.105, 0.3, -0.06)), 0.078, neg=True)       # deep empty sockets
        m.ball(hc + V((sx * 0.16, 0.26, -0.13)), 0.05)                  # cheekbones
        m.capsule(hc + V((sx * 0.16, 0.26, -0.13)), hc + V((sx * 0.24, 0.04, -0.12)), 0.03)
        m.ball(hc + V((sx * 0.26, 0.0, -0.05)), 0.05, neg=True)         # temporal fossa
    m.ellip(hc + V((0, 0.36, -0.15)), (0.03, 0.04, 0.05), neg=True)     # nasal opening
    for k in range(4):                                                  # cervical vertebrae
        z = 5.08 + k * 0.08
        m.ellip((0, -0.04 + k * 0.01, z), (0.06, 0.055, 0.03))
        m.capsule((0, -0.08 + k * 0.01, z), (0, -0.15 + k * 0.01, z - 0.03), 0.018)
    R.add("Head", m.mesh(2000, mat=M["bone"], seed=23, detail=((0.003, 30.0), (0.006, 9.0))))
    m = K.Meta("mandible", res=0.009)
    for sx in (-1, 1):
        m.chain([hc + V((sx * 0.2, 0.04, -0.15)), hc + V((sx * 0.19, 0.06, -0.3)), hc + V((sx * 0.13, 0.26, -0.34)),
                 hc + V((sx * 0.04, 0.35, -0.34))], [0.03, 0.034, 0.03, 0.032])
    m.ball(hc + V((0, 0.36, -0.34)), 0.036)
    R.add("Head", m.mesh(500, mat=M["bone"], seed=24, detail=((0.003, 30.0),)))
    teeth = []
    for k in range(12):
        a = -1.0 + 2.0 * k / 11
        if k in (3, 9):
            continue
        tx, ty = 0.11 * math.sin(a), 0.22 + 0.12 * math.cos(a)
        teeth.append(K.cone("tu", hc + V((tx, ty, -0.24)), hc + V((tx, ty + 0.005, -0.3)), 0.016, 0.009, segs=5, rings=1))
        if k not in (5, 6):
            teeth.append(K.cone("tl", hc + V((tx * 0.92, ty - 0.005, -0.36)), hc + V((tx * 0.92, ty, -0.31)), 0.015, 0.008, segs=5, rings=1))
    o = K.join(teeth, "teeth"); K.assign(o, M["bone"]); R.add("Head", o)
    def helm(u, v):
        a = u * TAU
        if v < 0.7:                                                       # dome
            ph = v / 0.7 * math.pi / 2
            r = math.cos(math.pi / 2 - ph) if False else math.sin(ph)
            z = hc.z + 0.07 + 0.36 * math.cos(ph)
            rr = r
            return V((math.sin(a) * 0.33 * rr, hc.y + 0.02 + math.cos(a) * 0.36 * rr, z))
        w = (v - 0.7) / 0.3                                              # brim, sloping down, a little warped
        rr = 1.0 + 0.55 * w
        return V((math.sin(a) * 0.33 * rr, hc.y + 0.02 + math.cos(a) * 0.36 * rr,
                  hc.z + 0.07 - 0.12 * w + 0.025 * math.sin(a * 3) * w))
    o = K.grid_surface("helm", helm, 24, 9, closed_u=True, thick=0.03)
    K.deform(o, lambda co, n: co + n * (-0.035 * max(0.0, 1 - (co - (hc + V((0.2, 0.1, 0.35)))).length / 0.14)))  # a dent
    K.displace_noise(o, 0.008, 5.0, 9); K.assign(o, M["iron"]); R.add("Head", o)
    o = K.tube("helmband", [V((math.sin(a) * 0.335, hc.y + 0.02 + math.cos(a) * 0.365, hc.z + 0.1)) for a in [i / 24 * TAU for i in range(25)]],
               [(0.012, 0.035)] * 25, segs=4, cap_start=False, cap_end=False)
    K.assign(o, M["leather"]); R.add("Head", o)
    # ------------------------------------------------ arms (left = bow fist, right = draw hook)
    for side, sx in (("Left", -1), ("Right", 1)):
        P = (lambda k: V(piv[k])) if sx < 0 else (lambda k: V(mx(piv[k])))
        sh, el, wr = P("shL"), P("elL"), P("wrL")
        m = K.Meta("humerus", res=0.01)
        m.ball(sh + V((sx * -0.02, 0, 0)), 0.085)
        long_bone(m, sh + V((0, 0, -0.05)), el, 0.04, 0.05, twin=X)
        m.ball(sh + V((sx * 0.02, 0.06, -0.05)), 0.045)                  # tubercle
        R.add(side + "UpperArm", m.mesh(450, mat=M["bone"], seed=30 + sx, detail=((0.003, 30.0),)))
        m = K.Meta("forearm", res=0.01)
        m.capsule(el + V((sx * -0.03, -0.02, 0)), wr + V((sx * -0.03, -0.01, 0)), 0.028)   # ulna
        m.capsule(el + V((sx * 0.04, 0.02, -0.04)), wr + V((sx * 0.03, 0.03, 0)), 0.03)    # radius
        m.ball(el + V((sx * -0.03, -0.05, 0.02)), 0.045)                                    # olecranon
        m.ball(wr + V((sx * 0.02, 0.01, 0.02)), 0.04)
        R.add(side + "LowerArm", m.mesh(500, mat=M["bone"], seed=32 + sx, detail=((0.003, 30.0),)))
        m = K.Meta("hand", res=0.008)
        if sx < 0:                                                       # fist round a vertical grip (axis Z) ahead of the wrist
            gc = wr + V((0, 0.05, -0.2))
            R.grip = gc
            m.ellip(wr + V((0, 0.0, -0.08)), (0.06, 0.07, 0.07))         # carpals
            for f in range(4):
                z = gc.z + 0.09 - f * 0.055
                pts = [wr + V((sx * 0.03, -0.02 + f * 0.0, -0.12 - f * 0.04))]
                for kk in range(4):
                    ang = -1.2 + kk * 0.75
                    pts.append(V((gc.x + math.cos(ang) * 0.075 * -sx * -1, gc.y + math.sin(ang) * 0.075, z)))
                m.chain(pts, [0.02, 0.019, 0.017, 0.015, 0.013])
            tb = wr + V((sx * -0.05, 0.05, -0.12))
            m.chain([tb, gc + V((sx * -0.06, 0.07, 0.08)), gc + V((sx * -0.02, 0.1, 0.1))], [0.022, 0.019, 0.016])
        else:                                                            # draw hand: three fingers hooked
            curl = V((0, 1, 0))
            m.ellip(wr + V((0, 0.0, -0.08)), (0.06, 0.07, 0.07))
            for f in range(4):
                off = (f - 1.5) * 0.04
                base = wr + V((off, 0.01, -0.14))
                for kk in range(1):
                    m.capsule(wr + V((off * 0.6, 0, -0.06)), base, 0.016)
                bone_finger(m, base, V((0, 0, -1)), curl, [0.08, 0.06, 0.05], 0.018, bend=(20, 60, 50))
            m.chain([wr + V((-0.05, 0.03, -0.06)), wr + V((-0.08, 0.1, -0.12)), wr + V((-0.07, 0.15, -0.17))], [0.022, 0.019, 0.016])
            R.grip_r_local = V((0, 0.1, -0.24))                         # where the string sits in the hooked fingers
        R.add(side + "Hand", m.mesh(800, mat=M["bone"], seed=34 + sx, detail=((0.002, 40.0),)))
        # legs
        hp, kn, an = P("hipL"), P("knL"), P("anL")
        m = K.Meta("femur", res=0.01)
        m.ball(hp + V((sx * -0.03, 0, 0.0)), 0.075)
        m.capsule(hp, hp + V((sx * 0.1, -0.02, -0.08)), 0.045)
        long_bone(m, hp + V((sx * 0.1, -0.02, -0.12)), kn, 0.05, 0.065, twin=X)
        m.ellip(kn + V((0, 0.08, 0.04)), (0.045, 0.025, 0.055))           # patella
        R.add(side + "UpperLeg", m.mesh(500, mat=M["bone"], seed=36 + sx, detail=((0.003, 30.0),)))
        m = K.Meta("shin", res=0.01)
        m.ellip(kn + V((0, 0, -0.06)), (0.09, 0.07, 0.05))
        m.capsule(kn + V((0, 0.02, -0.06)), an + V((0, 0.01, 0.04)), 0.045)              # tibia
        m.capsule(kn + V((sx * 0.08, -0.03, -0.09)), an + V((sx * 0.07, -0.02, 0.02)), 0.022)  # fibula
        m.ball(an + V((sx * -0.03, 0.0, 0.02)), 0.045); m.ball(an + V((sx * 0.07, -0.02, 0.0)), 0.035)
        R.add(side + "LowerLeg", m.mesh(500, mat=M["bone"], seed=38 + sx, detail=((0.003, 30.0),)))
        m = K.Meta("foot", res=0.008)
        heel = V((an.x, an.y - 0.12, 0.07))
        m.ellip(an + V((0, -0.02, -0.12)), (0.07, 0.09, 0.07))                            # talus/calcaneus
        m.capsule(an + V((0, -0.04, -0.15)), heel, 0.06)
        for t_ in range(5):
            ox = (t_ - 2) * 0.045 * -sx
            mb = an + V((ox * 0.5, 0.08, -0.16))
            mh = V((an.x + ox, an.y + 0.42 - abs(t_ - 1) * 0.03, 0.04))
            m.capsule(mb, mh, 0.02 if t_ else 0.026)
            bone_finger(m, mh, V((ox * 0.3, 1, -0.05)), V((0, 0, -1)), [0.08, 0.05] if t_ else [0.09, 0.06], 0.018 if t_ else 0.024,
                        bend=(5, 15))
        R.add(side + "Foot", m.mesh(650, mat=M["bone"], seed=40 + sx, detail=((0.002, 40.0),)))
        if sx < 0:                                                       # armour on the bow side
            pc_ = sh + V((0.0, 0.0, -0.02))
            def paul(u, v, k=0):
                a0 = -0.5 if k == 0 else 0.35 + 0.36 * k
                a = lerp(a0, 0.85 + 0.36 * k, v)                 # from the top of the shoulder round and down the arm
                w = lerp(-1, 1, u)
                r = 0.15 + 0.018 * k + 0.02 * (1 - w * w)
                return pc_ + V((-math.sin(a) * r, w * (0.15 + 0.02 * k) * (1 - 0.15 * v), math.cos(a) * r))
            for k in range(3):
                R.add(side + "UpperArm", plate("paul", lambda u, v, k=k: paul(u, v, k), 6, 5, 0.02, M["iron"], 11 + k, 0.006))
            def bracer(u, v):
                a = u * TAU
                c = el.lerp(wr, lerp(0.25, 0.85, v))
                r = lerp(0.085, 0.07, v)
                return c + V((math.cos(a) * r, math.sin(a) * r, 0))
            o = K.grid_surface("bracer", bracer, 12, 3, closed_u=True, thick=0.02); K.assign(o, M["leather"])
            R.add(side + "LowerArm", o)
            def greave(u, v):
                a = lerp(-1.1, 1.1, u)
                c = kn.lerp(an, lerp(0.12, 0.8, v))
                return c + V((math.sin(a) * 0.085, 0.02 + math.cos(a) * 0.08, 0))
            R.add(side + "LowerLeg", plate("greave", greave, 6, 4, 0.022, M["iron"], 15, 0.006))
    # ------------------------------------------------ rig (body); bow, strings and arrow come in archer_post
    R.define("LowerTorso", "HumanoidRootPart", "Root", piv["root"])
    R.define("UpperTorso", "LowerTorso", "Waist", piv["waist"])
    R.define("Head", "UpperTorso", "Neck", piv["neck"])
    for side, sx in (("Left", -1), ("Right", 1)):
        P = (lambda k: piv[k]) if sx < 0 else (lambda k: mx(piv[k]))
        R.define(side + "UpperArm", "UpperTorso", side + "Shoulder", P("shL"))
        R.define(side + "LowerArm", side + "UpperArm", side + "Elbow", P("elL"))
        R.define(side + "Hand", side + "LowerArm", side + "Wrist", P("wrL"))
        R.define(side + "UpperLeg", "LowerTorso", side + "Hip", P("hipL"))
        R.define(side + "LowerLeg", side + "UpperLeg", side + "Knee", P("knL"))
        R.define(side + "Foot", side + "LowerLeg", side + "Ankle", P("anL"))
    # the bow is a part of its own on the left fist, built now (rest pose: vertical, string behind)
    M_ = M
    g = R.grip
    BOW_HALF = 2.05
    def bow_pt(s):
        """centre line of the recurve bow at s in [-1, 1] (bow-local: z along the bow, +y = the back, away from the string)."""
        z = s * BOW_HALF
        y = 0.16 * (abs(s) ** 1.6) * -1 + 0.0
        if abs(s) > 0.82:                                                 # recurved tips
            y += 0.55 * (abs(s) - 0.82) ** 1.3
        return V((0, -y * -1 if False else y, z))
    pts = [bow_pt(-1 + 2 * i / 40) for i in range(41)]
    rad = []
    for i in range(41):
        s = abs(-1 + 2 * i / 40)
        rad.append((0.045 if s < 0.12 else lerp(0.04, 0.016, (s - 0.12) / 0.88), 0.06 if s < 0.12 else lerp(0.05, 0.02, (s - 0.12) / 0.88)))
    bw = K.tube("bow", [g + p for p in pts], rad, segs=8)
    K.assign(bw, M_["wood"])
    grip = K.tube("gripwrap", [g + V((0, 0, -0.16 + 0.32 * i / 6)) for i in range(7)], [(0.055, 0.07)] * 7, segs=8)
    K.assign(grip, M_["leather"])
    R.add("Bow", K.join([bw, grip], "bow"))
    tip_top = g + bow_pt(1.0); tip_bot = g + bow_pt(-1.0)
    R.bow_tips = (tip_top, tip_bot)
    R.define("Bow", "LeftHand", "BowGrip", g)


def archer_post(R):
    """after build: solve the full-draw pose, then add the string halves (Bow) and the arrow (RightHand) so that at
    full draw both halves meet the hooked fingers and the arrow lies from the fingers across the bow grip."""
    M = R.mats
    full = archer_draw_pose(R, 1.0)
    R.apply_pose(full)
    bow = R.objs["Bow"]; rh = R.objs["RightHand"]
    nock = rh.matrix_world @ R.grip_r_local                       # world, full draw
    Bw = bow.matrix_world
    nock_l = Bw.inverted() @ nock                                 # bow-local (rest axes)
    g = R.parts["Bow"]["pivot"]
    tt, tb = R.bow_tips
    R.string = {}
    halves = []
    for nm, tip, rest_dir in (("StringTop", tt, V((0, 0, -1))), ("StringBottom", tb, V((0, 0, 1)))):
        tl = tip - g
        h = (nock_l - tl).length
        R.string[nm] = rest_dir.rotation_difference((nock_l - tl).normalized())
        o = K.tube(nm, [tip, tip + rest_dir * h], [0.011, 0.011], segs=5)
        K.assign(o, M["sinew"])
        halves.append((nm, tip, o))
    nockless = (nock_l - ((tt - g) + (tb - g)) / 2)
    print(f"ARCHER draw: nock {nock_l[:]} (bow local), draw length {nockless.length:.2f}")
    R.rest()
    for nm, tip, o in halves:
        R.attach(nm, "Bow", nm, tip, o)
    # arrow: from the fingers, across the bow grip, 0.35 past it; built in draw space then mapped to the rest hand
    R.apply_pose(full)
    gw = R.objs["Bow"].matrix_world @ V((0, 0.0, 0.06))
    d = (gw - nock).normalized()
    L = (gw - nock).length + 0.4
    shaft = K.tube("ar_shaft", [nock + d * 0.02, nock + d * L], [0.014, 0.014], segs=5)
    head = K.cone("ar_head", nock + d * (L - 0.02), nock + d * (L + 0.16), 0.035, 0.002, segs=4, rings=1)
    K.assign(shaft, M["wood"]); K.assign(head, M["iron"])
    fl = []
    side = d.cross(V((0, 0, 1))).normalized()
    for f in range(3):
        n = (Matrix.Rotation(f * TAU / 3, 3, d) @ side) * 0.05
        fl.append(K.grid_surface("fl", lambda u, v, n=n: nock + d * (0.06 + 0.22 * u) + n * v * (1 - 0.5 * u), 2, 1))
    fo = K.join(fl, "fl"); K.assign(fo, M["feather"])
    arrow = K.join([shaft, head, fo], "Arrow")
    Mh_draw = rh.matrix_world.copy()
    R.rest()
    Mh_rest = Matrix.Translation(R.parts["RightHand"]["pivot"])
    arrow.data.transform(Mh_rest @ Mh_draw.inverted())
    R.attach("Arrow", "RightHand", "ArrowGrip", R.parts["RightHand"]["pivot"] + R.grip_r_local, arrow)
    R.draw_full = full


def archer_draw_pose(R, k, follow=0.0):
    """pose at draw fraction k (0 = bow raised, string at rest, 1 = full draw); follow = release follow-through."""
    pose = LR(UpperTorso=(0, 0, lerp(-10, -38, min(1, k * 1.4))), Head=(4, 0, lerp(10, 36, min(1, k * 1.4))),
              LowerTorso=(0, 0, -6), UpperLeg=(0, 0, 0))
    pose["LeftUpperLeg"] = (6, -6, 0); pose["RightUpperLeg"] = (-8, 4, 0); pose["RightLowerLeg"] = (-6, 0, 0)
    R.apply_pose(pose)
    ush = R.objs["LeftUpperArm"].matrix_world.translation
    aim = V((0, 1, -0.02)).normalized()
    reach = R.objs["LeftLowerArm"].location.length + R.objs["LeftHand"].location.length
    R.ik2(pose, "LeftUpperArm", "LeftLowerArm", "LeftHand", ush + aim * reach * 0.96, ush + V((-1, 0.3, -1.2)))
    # bow hand: world rotation = identity (bow vertical, string toward the archer), slight cant
    pose["LeftHand"] = R.world_rot_eul("LeftHand", pose, Euler((0, math.radians(-8), 0)).to_quaternion())
    R.apply_pose(pose)
    bowc = R.objs["Bow"].matrix_world.translation if "Bow" in R.objs else R.objs["LeftHand"].matrix_world @ (R.grip - R.parts["LeftHand"]["pivot"])
    draw = lerp(0.45, 2.15, k) + follow * 0.35
    rsh = R.objs["RightUpperArm"].matrix_world.translation
    # right hand: fingers point along the aim (+Y); the hook point must land on the nock spot
    q_hand = V((0, 0, -1)).rotation_difference(aim) @ Quaternion(V((0, 0, 1)), math.radians(0))
    hook_off = q_hand @ R.grip_r_local
    nock_t = bowc - aim * draw + V((follow * 0.25, 0, follow * 0.06))
    wrist_t = nock_t - hook_off
    R.ik2(pose, "RightUpperArm", "RightLowerArm", "RightHand", wrist_t, rsh + V((1.2, -0.6, 0.5)))
    pose["RightHand"] = R.world_rot_eul("RightHand", pose, q_hand)
    return pose


# =====================================================================================================  animation helpers
def LR(**kw):
    """pose shorthand: keys like UpperArm=(rx, ry, rz) apply to Left with ry, rz mirrored for Right; L_x / R_x for one side."""
    out = {}
    for k, v in kw.items():
        if k.startswith("L_"):
            out["Left" + k[2:]] = v
        elif k.startswith("R_"):
            out["Right" + k[2:]] = v
        elif k in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot"):
            out["Left" + k] = v
            out["Right" + k] = (v[0], -v[1], -v[2])
        else:
            out[k] = v
    return out


def ghoul_anims(R):
    root0 = (0, 0, 0)
    rest_lean = dict(UpperTorso=(-4, 0, 0))
    R.action("idle", [
        (0.0, LR(**rest_lean, Head=(0, 0, 3), UpperArm=(2, 0, 0), LowerArm=(4, 0, 0)), (0, 0, 0)),
        (1.2, LR(UpperTorso=(-7, 0, 0), Head=(4, 0, -4), UpperArm=(-2, 2, 0), LowerArm=(8, 0, 0), Hand=(6, 0, 0)), (0, 0, -0.05)),
        (2.4, LR(**rest_lean, Head=(0, 0, 3), UpperArm=(2, 0, 0), LowerArm=(4, 0, 0)), (0, 0, 0)),
    ], loop=True, priority="Idle")
    T = 0.7
    def step(ph):
        """walk pose at phase 0..1 (0 = left heel strike, 0.5 = right heel strike)."""
        def leg(p):
            # p = this leg's phase: 0 contact front, 0.25 pushing, 0.5 toe-off back, 0.75 swing (lifted)
            th = 26 * math.cos(p * TAU)
            kn = -8 - (42 * math.sin((p - 0.5) * TAU / 1.0 * 1.0) if 0.5 <= p < 1.0 else 6 * math.sin(p * TAU))
            ft = -12 * math.cos(p * TAU) + (12 if 0.4 < p < 0.6 else 0)
            return (th, 0, 0), (kn, 0, 0), (ft, 0, 0)
        lu, ll, lf = leg(ph % 1); ru, rl, rf = leg((ph + 0.5) % 1)
        sw = 20 * math.cos(ph * TAU)
        bob = -0.08 * abs(math.cos(ph * TAU)) + 0.03
        return (dict(LeftUpperLeg=lu, LeftLowerLeg=ll, LeftFoot=lf, RightUpperLeg=ru, RightLowerLeg=rl, RightFoot=rf,
                     LeftUpperArm=(-sw, 3, 0), RightUpperArm=(sw, -3, 0), LeftLowerArm=(10 + 6 * math.sin(ph * TAU), 0, 0),
                     RightLowerArm=(10 - 6 * math.sin(ph * TAU), 0, 0), UpperTorso=(-9, 0, 6 * math.cos(ph * TAU)),
                     LowerTorso=(0, 0, -5 * math.cos(ph * TAU)), Head=(6, 0, -4 * math.cos(ph * TAU))), (0, 0, bob))
    R.action("walk", [(T * k / 8, *step(k / 8)) for k in range(9)], loop=True, priority="Movement")
    # windup: rears up and lifts both arms high for an overhead slam (0.8 s, holds the tension at the end)
    wu_mid = LR(UpperTorso=(10, 0, 0), Head=(-12, 0, 0), UpperArm=(120, 18, 0), LowerArm=(55, 0, 0), Hand=(-20, 0, 0),
                UpperLeg=(10, 0, 0), LowerLeg=(-14, 0, 0), Foot=(4, 0, 0))
    wu_end = LR(UpperTorso=(16, 0, 0), Head=(-16, 0, 0), UpperArm=(150, 14, 0), LowerArm=(62, 0, 0), Hand=(-26, 0, 0),
                UpperLeg=(14, 0, 0), LowerLeg=(-20, 0, 0), Foot=(6, 0, 0))
    R.action("windup", [(0.0, LR(**rest_lean), root0), (0.35, wu_mid, (0, -0.1, -0.08)), (0.8, wu_end, (0, -0.16, -0.12))],
             priority="Action")
    hitp = LR(UpperTorso=(-42, 0, 0), Head=(18, 0, 0), UpperArm=(48, 6, 0), LowerArm=(14, 0, 0), Hand=(10, 0, 0),
              UpperLeg=(30, 0, 0), LowerLeg=(-38, 0, 0), Foot=(8, 0, 0), L_UpperLeg=(34, 0, 0), R_UpperLeg=(6, 0, 0))
    R.action("attack", [(0.0, wu_end, (0, -0.16, -0.12)), (0.14, hitp, (0, 0.35, -0.42)), (0.32, hitp, (0, 0.33, -0.4)),
                        (0.75, LR(**rest_lean), root0)], markers=[("strike", 0.14)], priority="Action")
    R.action("hit", [(0.0, LR(**rest_lean), root0),
                     (0.08, LR(UpperTorso=(12, 0, -6), Head=(-18, 0, 8), UpperArm=(-14, 10, 0), LowerArm=(20, 0, 0)), (0, -0.2, 0.02)),
                     (0.4, LR(**rest_lean), root0)], priority="Action")
    R.action("death", [(0.0, LR(**rest_lean), root0),
                       (0.25, LR(UpperTorso=(14, 0, 8), Head=(-24, 0, 10), UpperArm=(-20, 20, 0), LowerArm=(10, 0, 0),
                                 UpperLeg=(6, 0, 0), LowerLeg=(-10, 0, 0)), (0, -0.15, 0)),
                       # elbows fold as it collapses so the forearms land flat and the palms plant on the floor (no part
                       # below y 0 at any frame: floor_check replays the JSON at 30 fps)
                       (0.8, LR(UpperTorso=(-30, 0, 10), Head=(20, 0, 14), UpperArm=(30, 30, 0), LowerArm=(40, 0, 0), Hand=(20, 0, 0),
                                UpperLeg=(70, 0, 0), LowerLeg=(-110, 0, 0), Foot=(30, 0, 0)), (0, 0.1, -1.1)),
                       (1.3, LR(UpperTorso=(-62, 0, 14), Head=(30, 0, 24), UpperArm=(70, 40, 0), LowerArm=(70, 0, 0),
                                Hand=(30, 0, 0), UpperLeg=(85, 0, 0), LowerLeg=(-135, 0, 0), Foot=(40, 0, 0)), (0, 0.35, -1.75)),
                       (1.6, LR(UpperTorso=(-66, 0, 14), Head=(26, 0, 30), UpperArm=(80, 44, 0), LowerArm=(70, 0, 0),
                                Hand=(30, 0, 0), UpperLeg=(85, 0, 0), LowerLeg=(-135, 0, 0), Foot=(40, 0, 0)), (0, 0.38, -1.8))],
             priority="Action")


def string_pose(R, pose):
    """add StringTop/StringBottom rotations to pose so both halves aim at the hooked fingers."""
    R.apply_pose(pose)
    nock = R.objs["RightHand"].matrix_world @ R.grip_r_local
    Bw = R.objs["Bow"].matrix_world
    nl = Bw.inverted() @ nock
    g = R.parts["Bow"]["pivot"]
    for nm, rest_dir in (("StringTop", V((0, 0, -1))), ("StringBottom", V((0, 0, 1)))):
        tl = R.parts[nm]["pivot"] - g
        q = rest_dir.rotation_difference((nl - tl).normalized())
        pose[nm] = tuple(math.degrees(x) for x in q.to_euler("XYZ"))
    return pose


def archer_anims(R):
    rest = dict(UpperArm=(0, 3, 0), LowerArm=(6, 0, 0))
    def P(**kw):
        d = dict(rest); d.update(kw); return LR(**d)
    R.action("idle", [
        (0.0, P(UpperTorso=(-2, 0, 0)), (0, 0, 0)),
        (1.0, P(UpperTorso=(-3, 0, 3), Head=(-4, 0, 14)), (0, 0, -0.03)),
        (2.0, P(UpperTorso=(-2, 0, -2), Head=(3, 4, -8)), (0, 0, 0)),
        (3.0, P(UpperTorso=(-2, 0, 0)), (0, 0, 0)),
    ], loop=True, priority="Idle")
    T = 0.6
    def step(ph):
        def leg(p):
            th = 24 * math.cos(p * TAU)
            kn = -6 - (48 * math.sin((p - 0.5) * TAU) if 0.5 <= p < 1.0 else 4 * math.sin(p * TAU))
            ft = -10 * math.cos(p * TAU) + (14 if 0.4 < p < 0.6 else 0)
            return (th, 0, 0), (kn, 0, 0), (ft, 0, 0)
        lu, ll, lf = leg(ph % 1); ru, rl, rf = leg((ph + 0.5) % 1)
        sw = 18 * math.cos(ph * TAU)
        bob = -0.07 * abs(math.cos(ph * TAU)) + 0.03
        return (dict(LeftUpperLeg=lu, LeftLowerLeg=ll, LeftFoot=lf, RightUpperLeg=ru, RightLowerLeg=rl, RightFoot=rf,
                     LeftUpperArm=(-sw * 0.6, 3, 0), RightUpperArm=(sw, -3, 0), LeftLowerArm=(8, 0, 0),
                     RightLowerArm=(10 - 6 * math.sin(ph * TAU), 0, 0), UpperTorso=(-4, 0, 5 * math.cos(ph * TAU)),
                     LowerTorso=(0, 0, -5 * math.cos(ph * TAU)), Head=(2, 0, -4 * math.cos(ph * TAU))), (0, 0, bob))
    R.action("walk", [(T * k / 8, *step(k / 8)) for k in range(9)], loop=True, priority="Movement")
    nockp = string_pose(R, archer_draw_pose(R, 0.0))
    midp = string_pose(R, archer_draw_pose(R, 0.55))
    full = string_pose(R, archer_draw_pose(R, 1.0))
    R.action("windup", [(0.0, P(), (0, 0, 0)), (0.3, nockp, (0, 0, 0)), (0.6, midp, (0, 0, 0)), (0.9, full, (0, 0, 0))],
             markers=[("nock", 0.0)], priority="Action")
    fol = archer_draw_pose(R, 1.0, follow=1.0)                    # strings snap back to rest
    fol2 = dict(fol); fol2["UpperTorso"] = (fol["UpperTorso"][0] - 3, 0, fol["UpperTorso"][2] + 4)
    R.action("attack", [(0.0, full, (0, 0, 0)), (0.05, fol, (0, -0.04, 0)), (0.3, fol2, (0, -0.05, 0)), (0.7, P(), (0, 0, 0))],
             markers=[("release", 0.05), ("reload", 0.7)], priority="Action")
    R.action("hit", [(0.0, P(), (0, 0, 0)),
                     (0.08, LR(UpperTorso=(14, 0, 8), Head=(-16, 6, -10), UpperArm=(-10, 14, 0), LowerArm=(18, 0, 0)), (0, -0.18, 0.02)),
                     (0.4, P(), (0, 0, 0))], priority="Action")
    R.action("death", [(0.0, P(), (0, 0, 0)),
                       (0.2, LR(UpperTorso=(12, 0, -10), Head=(-20, 0, 14), UpperArm=(-12, 24, 0), LowerArm=(14, 0, 0)), (0, -0.1, 0)),
                       (0.45, LR(UpperTorso=(-6, 0, -12), Head=(4, 0, 17), UpperArm=(9, 32, 0), LowerArm=(22, 0, 0),
                                 UpperLeg=(40, 0, 0), LowerLeg=(-66, 0, 0), Foot=(22, 0, 0)), (0, 0.03, -0.3)),   # knees go first
                       (0.7, LR(UpperTorso=(-24, 0, -14), Head=(26, 0, 20), UpperArm=(30, 40, 0), LowerArm=(30, 0, 0),
                                UpperLeg=(75, 0, 0), LowerLeg=(-120, 0, 0), Foot=(40, 0, 0)), (0, 0.15, -1.04)),     # lifted: feet stay over y 0
                       (1.2, LR(UpperTorso=(-55, 0, -18), Head=(40, 0, 30), UpperArm=(80, 50, 0), LowerArm=(40, 0, 0),
                                Hand=(20, 0, 0), UpperLeg=(88, 0, 0), LowerLeg=(-150, 0, 0), Foot=(50, 0, 0)), (0, 0.4, -1.98)),
                       (1.5, LR(UpperTorso=(-60, 0, -20), Head=(46, 0, 34), UpperArm=(84, 54, 0), LowerArm=(44, 0, 0),
                                Hand=(24, 0, 0), UpperLeg=(88, 0, 0), LowerLeg=(-150, 0, 0), Foot=(50, 0, 0)), (0, 0.42, -1.98))],
             priority="Action")


# =====================================================================================================  CRYPT WRAITH
WRAITH_EYE = (0.42, 0.3, 0.85)


def wraith_mats():
    return dict(
        robe=pbr("w_robe", (0.018, 0.019, 0.025), (0.042, 0.044, 0.054), rough=(0.85, 0.97), scale=6, bump=0.45,
                 bump_scale=80, c3=(0.012, 0.012, 0.014), mottle=3),
        skin=pbr("w_skin", (0.09, 0.095, 0.105), (0.15, 0.155, 0.165), rough=(0.45, 0.65), scale=6, bump=0.3,
                 bump_scale=60, c3=(0.06, 0.055, 0.07), mottle=3),
        void=pbr("w_void", (0.006, 0.006, 0.008), (0.014, 0.014, 0.018), rough=(0.7, 0.9), scale=8, bump=0.2),
        claw=pbr("w_claw", (0.05, 0.045, 0.04), (0.11, 0.1, 0.085), rough=(0.3, 0.5), scale=14, bump=0.1),
    )


def wraith(R):
    """a floating hooded spectre: a deep cowl with a dark, barely-there gaunt face and two cold violet eyes (the only
    glow), a heavy rotted robe and mantle, the hem torn into strips that drift (Tatter1..10 parts), wide bell sleeves
    and long grey clawed hands.  Hem ~1 stud off the floor."""
    M = wraith_mats(); R.mats = M
    rnd = random.Random(31)
    piv = dict(root=(0, 0, 3.95), waist=(0, 0, 4.35), neck=(0, 0.14, 6.0),
               shL=(-0.66, 0.04, 5.72), elL=(-0.92, 0.3, 4.72), wrL=(-0.98, 0.62, 3.9))
    def mx(p):
        return (-p[0], p[1], p[2])
    def folds(a, k=7, amp=0.035, ph=0.0):
        return amp * math.sin(a * k + ph) + amp * 0.5 * math.sin(a * (k * 2 + 3) + ph * 1.7)
    # ------------------------------------------------ LowerTorso: the robe below the waist, flaring, hem at ~2.3
    sk = [rnd.uniform(0.0, 0.3) * (1 if j % 3 else 0.2) for j in range(37)]
    def skirt(u, v):
        a = u * TAU
        z = lerp(4.45, 2.25 + lerp(sk[int(u * 36)], sk[min(int(u * 36) + 1, 36)], (u * 36) % 1), v)
        r = lerp(0.42, 0.86, v ** 0.8) + folds(a, 9, 0.03 + 0.05 * v, v * 2)
        return V((math.sin(a) * r, math.cos(a) * r * 0.9 + 0.08 * v, z))
    o = K.grid_surface("skirt", skirt, 36, 10, closed_u=True, thick=0.03); K.displace_noise(o, 0.02, 3, 1); K.assign(o, M["robe"])
    R.add("LowerTorso", o)
    # tatters: separate strips hanging from the hem (pivot at their top) so they can drift
    tat = []
    for i in range(10):
        a0 = (i + rnd.uniform(-0.35, 0.35)) / 10 * TAU
        w = rnd.uniform(0.2, 0.55); L = rnd.uniform(0.55, 1.45) * (0.75 if abs(math.cos(a0)) > 0.85 else 1.0)
        splay = rnd.uniform(0.05, 0.3); tw = rnd.uniform(-0.6, 0.6); cut = rnd.uniform(0.25, 0.75)
        def strip(u, v, a0=a0, w=w, L=L, splay=splay, tw=tw, cut=cut):
            r0 = 0.86 + 0.03
            taper = 1 - 0.8 * v ** 1.4
            a = a0 + (u - cut) * w / r0 * taper + tw * 0.25 * v * v
            r = r0 + splay * v + folds(a, 9, 0.03, 2) + 0.06 * math.sin(v * 3 + i) * v
            z = 2.36 - v * L * (1 - 0.35 * abs(u - cut) * v)
            return V((math.sin(a) * r, math.cos(a) * r * 0.9 + 0.08, z))
        o = K.grid_surface(f"tatter{i}", strip, 3, 6, thick=0.02); K.displace_noise(o, 0.03, 4, 10 + i); K.assign(o, M["robe"])
        top = strip(0.5, 0.0)
        tat.append((f"Tatter{i + 1}", top, o))
    # ------------------------------------------------ UpperTorso: robe chest, mantle with a torn edge
    def chest(u, v):
        a = u * TAU
        z = lerp(4.3, 5.85, v)
        rx = lerp(0.44, 0.62, v ** 0.7); ry = lerp(0.38, 0.4, v)
        return V((math.sin(a) * rx + folds(a, 6, 0.02), math.cos(a) * ry + 0.05 + 0.08 * v, z))
    o = K.grid_surface("chest", chest, 28, 8, closed_u=True, thick=0.03); K.assign(o, M["robe"]); R.add("UpperTorso", o)
    mh = [rnd.uniform(0.75, 1.0) * (0.55 if j % 4 == 2 else 1) for j in range(41)]
    def mantle(u, v):
        a = u * TAU
        L = lerp(mh[int(u * 40)], mh[min(int(u * 40) + 1, 40)], (u * 40) % 1) * 1.15
        z = 6.0 - v * L
        r = lerp(0.36, 0.92, v ** 0.6) + folds(a, 8, 0.04 * v, 1)
        return V((math.sin(a) * r * 1.05, math.cos(a) * r * 0.78 + 0.1, z - 0.15 * v * max(0, math.cos(a))))
    o = K.grid_surface("mantle", mantle, 40, 8, closed_u=True, thick=0.025); K.displace_noise(o, 0.025, 4, 3); K.assign(o, M["robe"])
    R.add("UpperTorso", o)
    # ------------------------------------------------ Head: deep cowl (front folded inward into a dark cavity), gaunt face, eyes
    hc = V((0, 0.28, 6.38))
    def hood(u, v):
        a = u * TAU                                                    # a = 0 front
        ph = v * math.pi                                               # 0 top .. pi bottom
        rx = 0.44; ry = 0.5; rz = 0.5
        x = math.sin(a) * math.sin(ph) * rx * (1 + 0.25 * (ph / math.pi))
        y = math.cos(a) * math.sin(ph) * ry - 0.04
        z = math.cos(ph) * rz
        if ph < 0.9:                                                   # heavy cloth: the crown sags forward over the face
            y += 0.2 * (0.9 - ph)
            z -= 0.06 * (0.9 - ph)
        # the cowl: the front, below the brow, folds deep inward
        aa = abs(math.atan2(math.sin(a), math.cos(a)))
        q = min(1.0, max(0.0, (ph - 0.55) / 1.5))
        hw = 0.12 + 0.62 * math.sin(q * math.pi / 2) ** 0.8               # pointed-arch opening, widest at the jaw
        fa = min(1.0, max(0.0, (hw - aa) / 0.22)) ** 1.5
        fa *= min(1.0, max(0.0, (2.55 - ph) / 0.35))
        y -= fa * 0.75
        x *= 1 - 0.25 * fa
        if ph > 2.2:                                                   # open into the robe below
            s = (ph - 2.2) / (math.pi - 2.2)
            x *= 1 + 0.6 * s; y = y * (1 + 0.4 * s) - 0.05 * s; z -= 0.15 * s
        return hc + V((x, y, z + folds(a, 5, 0.012)))
    o = K.grid_surface("hood", hood, 40, 22, closed_u=True, thick=0.03); K.displace_noise(o, 0.012, 5, 5); K.assign(o, M["robe"])
    R.add("Head", o)
    m = K.Meta("face", res=0.012)                                     # sunken face deep in the hood: barely lit
    fc = hc + V((0, -0.14, -0.08))
    m.ellip(fc, (0.14, 0.15, 0.2))
    for sx in (-1, 1):
        m.ball(fc + V((sx * 0.062, 0.14, 0.04)), 0.05, neg=True)
        m.ball(fc + V((sx * 0.085, 0.1, -0.03)), 0.03)                 # cheekbones under taut skin
    m.ball(fc + V((0, 0.12, -0.12)), 0.04, neg=True)                  # sunken mouth
    R.add("Head", m.mesh(700, mat=M["void"], seed=31))
    eyes = []
    for sx in (-1, 1):
        eyes.append(K.ellipsoid("eye", fc + V((sx * 0.062, 0.125, 0.035)), (0.02, 0.01, 0.012), segs=8, rings=5))
    eo = K.join(eyes, "Eyes")
    glow = glow_material("CryptWraith_Glow", WRAITH_EYE, 2.0)
    K.assign(eo, glow)
    R.eye_obj = eo
    # ------------------------------------------------ arms: sleeves (upper, bell-mouthed forearm), long clawed hands
    for side, sx in (("Left", -1), ("Right", 1)):
        P = (lambda k: V(piv[k])) if sx < 0 else (lambda k: V(mx(piv[k])))
        sh, el, wr = P("shL"), P("elL"), P("wrL")
        def sleeve(u, v, a0=sh, a1=el, r0=0.2, r1=0.2, hem=None):
            ax = (a1 - a0).normalized()
            n1 = ax.cross(V((0, 1, 0)) if abs(ax.y) < 0.9 else V((1, 0, 0))).normalized(); n2 = ax.cross(n1)
            a = u * TAU
            r = lerp(r0, r1, v ** 1.5) + folds(a, 5, 0.02 + 0.03 * v)
            t = v
            if hem:
                t += hem[min(int(u * 20), 20)] * v
            c = a0.lerp(a1, t)
            return c + n1 * math.cos(a) * r + n2 * math.sin(a) * r
        o = K.grid_surface("sleeveU", lambda u, v: sleeve(u, v, sh + V((sx * -0.05, 0, 0.1)), el + (el - sh).normalized() * 0.1, 0.22, 0.2),
                           16, 5, closed_u=True, thick=0.025)
        K.assign(o, M["robe"]); R.add(side + "UpperArm", o)
        hem = [rnd.uniform(-0.05, 0.22) for _ in range(21)]
        o = K.grid_surface("sleeveL", lambda u, v: sleeve(u, v, el - (el - sh).normalized() * 0.05, wr + (wr - el).normalized() * 0.05,
                                                          0.21, 0.36, hem), 20, 6, closed_u=True, thick=0.025)
        K.displace_noise(o, 0.02, 4, 20 + sx); K.assign(o, M["robe"]); R.add(side + "LowerArm", o)
        d2 = (wr - el).normalized()
        curl = V((-sx, 0, 0)) * 0.6 + V((0, 0, -1)) * 0.0 + V((0, 1, 0)) * 0.0
        curl = (V((-sx, 0.0, 0.0))).normalized()
        fwd = V((0, 1, 0))
        m = K.Meta("whand", res=0.01)
        m.capsule(wr - d2 * 0.25, wr + d2 * 0.05, 0.055)                  # the wrist out of the sleeve
        pc = wr + d2 * 0.2
        m.ellip(pc, (0.1, 0.17, 0.045), rot=K.look_quat(d2, V((1, 0, 0))))
        claws = []
        for f in range(4):
            off = (f - 1.5) * 0.058
            base = pc + d2 * 0.14 + fwd * off
            tip, td = finger(m, base, d2 + fwd * off * 1.2, curl, [0.2, 0.16, 0.12], [0.028, 0.025, 0.021, 0.017],
                             bend=(8, 16 + 3 * f, 20))
            claws.append(claw(tip, td, curl, 0.16, 0.019))
        tb = pc + fwd * 0.1 + curl * 0.03 - d2 * 0.08
        tip, td = finger(m, tb, d2 * 0.5 + fwd * 0.7 + curl * 0.3, curl, [0.12, 0.1, 0.08], [0.032, 0.028, 0.023, 0.018], bend=(8, 14, 16))
        claws.append(claw(tip, td, curl, 0.13, 0.02))
        R.add(side + "Hand", m.mesh(900, mat=M["skin"], seed=33 + sx, detail=((0.003, 35.0), (0.006, 10.0))))
        c = K.join(claws, "claws"); K.assign(c, M["claw"]); R.add(side + "Hand", c)
    R.define("LowerTorso", "HumanoidRootPart", "Root", piv["root"])
    R.define("UpperTorso", "LowerTorso", "Waist", piv["waist"])
    R.define("Head", "UpperTorso", "Neck", piv["neck"])
    for side, sx in (("Left", -1), ("Right", 1)):
        P = (lambda k: piv[k]) if sx < 0 else (lambda k: mx(piv[k]))
        R.define(side + "UpperArm", "UpperTorso", side + "Shoulder", P("shL"))
        R.define(side + "LowerArm", side + "UpperArm", side + "Elbow", P("elL"))
        R.define(side + "Hand", side + "LowerArm", side + "Wrist", P("wrL"))
    for nm, top, o in tat:
        R.add(nm, o)
        R.define(nm, "LowerTorso", nm + "Joint", top)


def wraith_post(R):
    """Eyes: their own part (plain glow material, not in the baked atlas), welded to the Head by a Motor6D."""
    eo = R.eye_obj
    c = sum((v.co for v in eo.data.vertices), V()) / len(eo.data.vertices)
    R.attach("Eyes", "Head", "EyesJoint", c, eo, K.copy_obj(eo))
    R.glow_parts = ["Eyes"]


W_DEATH_TAT = (   # per-tatter (rx, ry, 0) at the death keys 0.9 / 1.4, solved so each lies on the floor, not through it
    dict(Tatter1=(-84.9, 3.8, 0), Tatter2=(-61.9, 32.8, 0), Tatter3=(13.7, -73.7, 0), Tatter4=(-7.0, -54.5, 0),
         Tatter5=(-16.0, -12.0, 0), Tatter6=(0, 0, 0), Tatter7=(-5.6, 8.3, 0), Tatter8=(-14.2, 42.7, 0),
         Tatter9=(-39.5, -63.8, 0), Tatter10=(-54.6, -58.5, 0)),
    dict(Tatter1=(-74.9, 3.4, 0), Tatter2=(-53.0, 28.1, 0), Tatter3=(12.8, -68.8, 0), Tatter4=(-5.1, -39.7, 0),
         Tatter5=(0, 0, 0), Tatter6=(0, 0, 0), Tatter7=(0, 0, 0), Tatter8=(-7.9, 23.7, 0),
         Tatter9=(-31.6, -51.0, 0), Tatter10=(-47.8, -51.2, 0)),
)


def wraith_anims(R):
    tats = [p for p in R.order if p.startswith("Tatter")]
    def drift(t, amp=6, back=0.0, speed=1.0):
        d = {}
        for i, p in enumerate(tats):
            ph = i * 1.7
            d[p] = (-back + amp * math.sin(t * TAU * speed / 2.0 + ph), amp * 0.5 * math.cos(t * TAU * speed / 2.0 + ph * 0.7), 0)
        return d
    def P(t, back=0.0, amp=6, **kw):
        d = drift(t, amp, back); d.update(LR(**kw)); return d
    base = dict(UpperArm=(8, 6, 0), LowerArm=(14, 0, 0), Hand=(6, 0, 0), UpperTorso=(-6, 0, 0), Head=(4, 0, 0))
    R.action("idle", [(t, P(t, **dict(base, UpperTorso=(-6 - 2 * math.sin(t * math.pi), 0, 0),
                                       UpperArm=(8 + 3 * math.sin(t * math.pi + 1), 6, 0))),
                       (0, 0, 0.14 * math.sin(t * math.pi))) for t in (0.0, 0.5, 1.0, 1.5, 2.0)],
             loop=True, priority="Idle")
    # "walk" = the float: leaning into the drift, arms trailing, the rags streaming back
    fl = dict(UpperTorso=(-16, 0, 0), Head=(10, 0, 0), UpperArm=(-22, 10, 0), LowerArm=(18, 0, 0), Hand=(-10, 0, 0),
              LowerTorso=(-6, 0, 0))
    R.action("walk", [(t, P(t, back=30, amp=10, **dict(fl, UpperTorso=(-16 - 2 * math.sin(t * math.pi * 1.25), 0, 0))),
                       (0, 0, 0.1 * math.sin(t * math.pi * 1.25))) for t in (0.0, 0.4, 0.8, 1.2, 1.6)],
             loop=True, priority="Movement")
    # windup 0.45: rears up, claws spread wide and high, head cocked
    wu = dict(UpperTorso=(14, 0, 0), Head=(-10, 0, 8), UpperArm=(70, 40, 0), LowerArm=(40, 0, 0), Hand=(-30, 0, 0),
              LowerTorso=(8, 0, 0))
    R.action("windup", [(0.0, P(0, **base), (0, 0, 0)), (0.3, P(0.3, back=-10, **wu), (0, -0.4, 0.4)),
                        (0.45, P(0.45, back=-14, **dict(wu, UpperTorso=(18, 0, 0))), (0, -0.5, 0.5))], priority="Action")
    at = dict(UpperTorso=(-38, 0, 0), Head=(18, 0, 0), UpperArm=(95, -10, 0), LowerArm=(4, 0, 0), Hand=(10, 0, 0),
              LowerTorso=(-14, 0, 0))
    R.action("attack", [(0.0, P(0, back=-14, **dict(wu, UpperTorso=(18, 0, 0))), (0, -0.5, 0.5)),
                        (0.12, P(0.12, back=40, amp=4, **at), (0, 1.6, -0.5)),
                        (0.3, P(0.3, back=35, amp=4, **at), (0, 1.7, -0.55)),
                        (0.7, P(0.7, **base), (0, 0, 0))], markers=[("strike", 0.12)], priority="Action")
    R.action("hit", [(0.0, P(0, **base), (0, 0, 0)),
                     (0.08, P(0.08, back=-25, **dict(base, UpperTorso=(18, 0, -10), Head=(-20, 0, 12), UpperArm=(-10, 30, 0))), (0, -0.5, 0.15)),
                     (0.4, P(0.4, **base), (0, 0, 0))], priority="Action")
    R.action("death", [(0.0, P(0, **base), (0, 0, 0)),
                       (0.25, P(0.25, back=-20, **dict(base, UpperTorso=(20, 0, 0), Head=(-30, 0, 0), UpperArm=(60, 50, 0))), (0, -0.2, 0.3)),
                       # the robe settles ON the floor (root stops at -1.98, not -3.05) and each tatter swings out/under
                       # until it lies flat; claws plant.  No part below y 0 at any frame (floor_check, 30 fps)
                       (0.9, P(0.9, back=-40, amp=3, **dict(base, UpperTorso=(-40, 0, 10), Head=(30, 0, 20), UpperArm=(30, 30, 0),
                                                              LowerArm=(40, 0, 0), LowerTorso=(-20, 0, 0), **W_DEATH_TAT[0])), (0, 0.3, -2.0)),
                       (1.4, P(1.4, back=-60, amp=0, **dict(base, UpperTorso=(-70, 0, 15), Head=(40, 0, 25), UpperArm=(15, 60, 0),
                                                            LowerArm=(50, 0, 0), Hand=(10, 0, 0), R_UpperArm=(-5, -60, 0), LowerTorso=(-30, 0, 0),
                                                            **W_DEATH_TAT[1])), (0, 0.6, -1.98))],
             priority="Action")


# =====================================================================================================  UV, bake
BAKE = 1024
ANGLE = float(os.environ.get("UV_ANGLE", "80"))


def uv_atlas(R, weights=None):
    """one atlas for every part: smart-project all parts together, weight texel density (e.g. Head x1.5), pack."""
    import bmesh
    parts = R.mesh_parts()
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(ANGLE), island_margin=0.002, scale_to_bounds=False, area_weight=1.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in parts:                                     # density weights: scale islands about their own centres
        w = (weights or {}).get(o.name, 1.0)
        # smart_project packs per call, so islands across objects are already at one density; re-weight then pack
        if w != 1.0:
            uv = o.data.uv_layers.active.data
            for d in uv:
                d.uv = d.uv * w
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.004, rotate=True, scale=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake_maps(R, metal_of=None):
    """Cycles bakes high -> low into one 1024 atlas: colour (diffuse colour x baked AO), roughness, tangent normal,
    metal (emission of each high material's metal value).  Returns dict of saved PNG paths."""
    import numpy as np
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = False
    bk = sc.render.bake
    bk.use_clear = False; bk.margin = 6; bk.use_selected_to_active = True
    bk.cage_extrusion = 0.025; bk.max_ray_distance = 0.06
    imgs = {}
    for k in ("color", "rough", "normal", "ao", "metal"):
        im = bpy.data.images.new(f"{R.name}_{k}", BAKE, BAKE, alpha=False, float_buffer=(k == "normal"))
        im.generated_color = (0.5, 0.5, 1, 1) if k == "normal" else ((1, 1, 1, 1) if k == "ao" else (0, 0, 0, 1))
        if k != "color":
            im.colorspace_settings.name = "Non-Color"
        imgs[k] = im
    tgt = bpy.data.materials.new("bake_target"); tgt.use_nodes = True
    tn = tgt.node_tree.nodes.new("ShaderNodeTexImage")
    tgt.node_tree.nodes.active = tn
    for o in R.mesh_parts():
        o.data.materials.clear(); o.data.materials.append(tgt)
    for h in R.hi.values():
        h.hide_render = False
    def run(kind, img, samples, selected=True, filt=None):
        tn.image = img
        sc.cycles.samples = samples
        bk.use_selected_to_active = selected
        if filt:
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
    t0 = time.time()
    run("DIFFUSE", imgs["color"], 4, filt=True)
    run("ROUGHNESS", imgs["rough"], 4)
    run("NORMAL", imgs["normal"], 4)
    # metal: swap each high material for an emission of its metal value
    saved = {}
    for part, h in R.hi.items():
        saved[part] = list(h.data.materials)
        for i, m in enumerate(saved[part]):
            v = (metal_of or {}).get(m.name, 0.0)
            em = bpy.data.materials.get(f"emit_{v:.2f}")
            if em is None:
                em, nt, b = K.node_mat(f"emit_{v:.2f}")
                nt.nodes.remove(b)
                e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (v, v, v, 1)
                nt.links.new(e.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
            h.data.materials[i] = em
    run("EMIT", imgs["metal"], 1)
    for part, h in R.hi.items():
        for i, m in enumerate(saved[part]):
            h.data.materials[i] = m
    # AO on the shipped lows only (highs hidden), the whole body together so limbs shade the torso
    for h in R.hi.values():
        h.hide_render = True
    sc.world = sc.world or bpy.data.worlds.new("w")
    run("AO", imgs["ao"], 48, selected=False)
    print(f"BAKE {R.name}: {time.time() - t0:.0f}s")
    # colour x AO (softened), saved as PNGs
    def arr(im):
        return np.array(im.pixels[:], dtype=np.float32).reshape(BAKE, BAKE, 4)
    col = arr(imgs["color"]); ao = arr(imgs["ao"])
    col[..., :3] *= (0.3 + 0.7 * ao[..., :3])
    imgs["color"].pixels = col.ravel()
    paths = {}
    for k, im in imgs.items():
        if k == "ao":
            continue
        pth = os.path.join(OUT, f"{R.name}_{k}.png")
        im.filepath_raw = pth; im.file_format = "PNG"
        if k == "normal":
            n8 = bpy.data.images.new(f"{R.name}_normal8", BAKE, BAKE, alpha=False)
            n8.colorspace_settings.name = "Non-Color"
            n8.pixels = im.pixels[:]
            n8.filepath_raw = pth; n8.file_format = "PNG"; n8.save()
            imgs[k] = n8
        else:
            im.save()
        paths[k] = pth
    return imgs, paths


def final_material(R, imgs, metal=False):
    """the one shipped material: baked colour / roughness / normal (+ metal map only for creatures with real metal)."""
    m, nt, b = K.node_mat(R.name + ("_Metal" if metal else ""))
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
    if metal:
        nt.links.new(tex(imgs["metal"], True).outputs["Color"], b.inputs["Metallic"])
    else:
        b.inputs["Metallic"].default_value = 0.0
    keep = getattr(R, "glow_parts", [])
    for o in R.mesh_parts():
        if o.name in keep:
            continue
        o.data.materials.clear(); o.data.materials.append(m)
    return m


def glow_material(name, color, strength):
    m, nt, b = K.node_mat(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    b.inputs["Roughness"].default_value = 0.5
    return m


# =====================================================================================================  rig / anim data
MROB = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))       # Blender -> Roblox axes (proper rotation)


def part_box(o):
    """world bbox centre + size of a part at rest, Roblox frame."""
    ws = [o.matrix_world @ v.co for v in o.data.vertices]
    lo = V([min(w[i] for w in ws) for i in range(3)]); hi = V([max(w[i] for w in ws) for i in range(3)])
    return (lo + hi) / 2, hi - lo


def rig_data(R):
    R.rest()
    rootc = V((0, 0, R.hip + R.root_size[1] / 2))
    cen = {"HumanoidRootPart": rootc}
    parts = {}
    for p in R.order:
        c, sz = part_box(R.objs[p])
        cen[p] = c
        parts[p] = dict(size=[round(abs(x), 4) for x in K.rb(sz)], centre=K.rb(c))
    for p in R.order:
        P = R.parts[p]
        piv = P["pivot"]
        parts[p].update(parent=P["parent"], joint=P["joint"], pivot=K.rb(piv),
                        C0=K.rb(piv - cen[P["parent"]]), C1=K.rb(piv - cen[p]))
    return dict(name=R.name, hipHeight=R.hip, frame="Roblox model-local: origin = ground point, faces -Z",
                root=dict(size=list(R.root_size), centre=K.rb(rootc)), order=R.order, parts=parts,
                glow=getattr(R, "glow_parts", []))


def anim_data(R):
    out = {}
    for name, A in R.anims.items():
        kfs = []
        for (t, pose, root) in A["keys"]:
            poses = {}
            for p in R.order:
                r = pose.get(p, (0, 0, 0))
                q = Euler([math.radians(x) for x in r], "XYZ").to_quaternion()
                pos = K.rb(V(root)) if R.parts[p]["parent"] == "HumanoidRootPart" else [0, 0, 0]
                if any(abs(x) > 1e-6 for x in r) or any(abs(x) > 1e-6 for x in pos):
                    poses[p] = dict(pos=pos, quat=K.rb_quat(q))
            kfs.append(dict(t=round(t, 4), poses=poses))
        out[name] = dict(length=round(A["length"], 4), loop=A["loop"], priority=A["priority"],
                         markers=[dict(name=n, t=t) for n, t in A["markers"]], easing="Cubic InOut", keyframes=kfs)
    return out


def check_motor_math(R, rig, anims, name):
    """rebuild every part's CFrame from the JSON (Part1 = Part0 * C0 * Transform * C1^-1, Roblox frame) at each
    keyframe and compare with Blender's evaluated world matrices (mapped to Roblox).  Returns the max error."""
    R.use_action(name)
    sc = bpy.context.scene
    worst = 0.0
    def cf(pos, quat=None):
        m = (Quaternion((quat[3], quat[0], quat[1], quat[2])).to_matrix().to_4x4() if quat else Matrix.Identity(4))
        m.translation = V(pos)
        return m
    M4 = MROB.to_4x4()
    for kf in anims[name]["keyframes"]:
        sc.frame_set(round(kf["t"] * 30))
        bpy.context.view_layer.update()
        world = {"HumanoidRootPart": cf(rig["root"]["centre"])}
        for p in R.order:
            P = rig["parts"][p]
            ps = kf["poses"].get(p)
            T = cf(ps["pos"], ps["quat"]) if ps else Matrix.Identity(4)
            world[p] = world[P["parent"]] @ cf(P["C0"]) @ T @ cf(P["C1"]).inverted()
            # Blender: part centre = object world matrix @ (rest centre - pivot), in the object's local frame
            o = R.objs[p]
            cb = o.matrix_world @ (V(K.rb_inv(P["centre"])) - V(K.rb_inv(P["pivot"])))
            mb = M4 @ o.matrix_world.to_3x3().to_4x4() @ M4.inverted()
            err = (V(world[p].translation) - V(K.rb(cb))).length
            rerr = max(abs(a - b) for ra, rb_ in zip(world[p].to_3x3(), mb.to_3x3()) for a, b in zip(ra, rb_))
            if max(err, rerr) > 1e-3:
                print(f"  MISMATCH {name} t={kf['t']} frame={sc.frame_current} {p}: pos {err:.4f} rot {rerr:.4f}")
            worst = max(worst, err, rerr)
    return worst


def floor_check(R, rig, anims, names=None, fps=30):
    """replay the anim JSON the way Roblox plays it (per joint: position lerp + rotation slerp with Cubic InOut easing
    between keyframes, Part1 = Part0 * C0 * Transform * C1^-1) at fps and return, per anim, the lowest vertex y in the
    model frame (ground = 0) with the part and time where it happens."""
    def cf(pos, quat=None):
        m = (Quaternion((quat[3], quat[0], quat[1], quat[2])).to_matrix().to_4x4() if quat else Matrix.Identity(4))
        m.translation = V(pos)
        return m
    def ease(a):
        return 4 * a ** 3 if a < 0.5 else 1 - (-2 * a + 2) ** 3 / 2
    R.rest()
    local = {}
    for p in R.order:
        o = R.objs[p]; c = V(rig["parts"][p]["centre"])
        local[p] = [V(K.rb(o.matrix_world @ v.co)) - c for v in o.data.vertices]
    out = {}
    for name in (names or anims):
        A = anims[name]; kfs = A["keyframes"]
        lowest = (1e9, None, None)
        n = int(round(A["length"] * fps))
        for i in range(n + 1):
            t = min(i / fps, A["length"])
            k = max(j for j in range(len(kfs)) if kfs[j]["t"] <= t + 1e-9)
            k2 = min(k + 1, len(kfs) - 1)
            span = kfs[k2]["t"] - kfs[k]["t"]
            a = ease((t - kfs[k]["t"]) / span) if span > 1e-9 else 0.0
            world = {"HumanoidRootPart": cf(rig["root"]["centre"])}
            for p in R.order:
                P = rig["parts"][p]
                p0 = kfs[k]["poses"].get(p); p1 = kfs[k2]["poses"].get(p)
                q0 = Quaternion((p0["quat"][3], *p0["quat"][:3])) if p0 else Quaternion()
                q1 = Quaternion((p1["quat"][3], *p1["quat"][:3])) if p1 else Quaternion()
                x0 = V(p0["pos"]) if p0 else V((0, 0, 0)); x1 = V(p1["pos"]) if p1 else V((0, 0, 0))
                q = q0.slerp(q1, a); T = q.to_matrix().to_4x4(); T.translation = x0.lerp(x1, a)
                world[p] = world[P["parent"]] @ cf(P["C0"]) @ T @ cf(P["C1"]).inverted()
                y = min((world[p] @ v).y for v in local[p])
                if os.environ.get("FLOOR_DEBUG") == name and y < 0.15 and any(abs(t - kf["t"]) < 1e-6 for kf in kfs):
                    print(f"   {name} t={t:.2f} {p}: {y:.3f}")
                if y < lowest[0]:
                    lowest = (y, p, round(t, 3))
        out[name] = lowest
    return out


# =====================================================================================================  export
def export(R, imgs, rig, anims, metal_regex=None):
    """GLB (flat, rest pose, Roblox-ready) + zero-metal pass, studio json for verify_glbs, rig/anim JSON, Luau data
    module, blend."""
    R.rest()
    for o in R.mesh_parts():
        o.animation_data_clear() if False else None
    # flatten: copies of the parts at rest with world transforms, no parents (Roblox gets one MeshPart per part)
    ex = bpy.data.collections.new("export"); bpy.context.scene.collection.children.link(ex)
    flat = []
    for p in R.order:
        o = R.objs[p]
        c = bpy.data.objects.new(p, o.data)
        c.matrix_world = o.matrix_world.copy()
        ex.objects.link(c); flat.append(c)
    for o in list(R.objs.values()):
        o.name = o.name + "_rig"
    for c, p in zip(flat, R.order):
        c.name = p
    bpy.ops.object.select_all(action="DESELECT")
    for c in flat:
        c.select_set(True)
    raw = os.path.join(OUT, f"{R.name}_raw.glb")
    bpy.ops.export_scene.gltf(filepath=raw, export_format="GLB", use_selection=True, export_apply=True,
                              export_animations=False, export_yup=True, export_image_format="AUTO")
    glb = os.path.join(OUT, f"{R.name}.glb")
    zm = os.path.join(HERE, "..", "town", "village", "tools", "glb_zero_metal.py")
    import subprocess
    cmd = ["py", zm, raw, glb] + ([metal_regex] if metal_regex else [])
    print(subprocess.run(cmd, capture_output=True, text=True).stdout.strip())
    os.remove(raw)
    lo = [1e9] * 3; hi = [-1e9] * 3
    for c in flat:
        for v in c.data.vertices:
            r = K.rb(c.matrix_world @ v.co)
            for k in range(3):
                lo[k] = min(lo[k], r[k]); hi[k] = max(hi[k], r[k])
    json.dump(dict(glbs=[dict(file=f"{R.name}.glb", min=lo, max=hi)], colliders=[], doorways=[]),
              open(os.path.join(OUT, f"{R.name}_studio.json"), "w"), indent=1)
    json.dump(rig, open(os.path.join(OUT, f"{R.name}_rig.json"), "w"), indent=1)
    json.dump(anims, open(os.path.join(OUT, f"{R.name}_anims.json"), "w"), indent=1)
    open(os.path.join(OUT, f"{R.name}Data.luau"), "w").write(
        "-- generated by art/enemies/build_enemies.py: rig + animations for " + R.name + " (Roblox frame)\n"
        "return " + to_luau(dict(rig=rig, anims=anims)) + "\n")
    for c in flat:
        bpy.data.objects.remove(c)
    for o in list(R.objs.values()):
        o.name = o.name[:-4]
    print(f"EXPORT {R.name}: bbox {lo} .. {hi}")


def to_luau(v, ind=0):
    pad = "\t" * (ind + 1)
    if isinstance(v, dict):
        if not v:
            return "{}"
        items = []
        for k, x in v.items():
            key = k if (isinstance(k, str) and k.isidentifier()) else f'["{k}"]'
            items.append(f"{pad}{key} = {to_luau(x, ind + 1)},")
        return "{\n" + "\n".join(items) + "\n" + "\t" * ind + "}"
    if isinstance(v, (list, tuple)):
        if all(isinstance(x, (int, float)) for x in v):
            return "{ " + ", ".join(repr(round(x, 5)) if isinstance(x, float) else str(x) for x in v) + " }"
        return "{\n" + "\n".join(f"{pad}{to_luau(x, ind + 1)}," for x in v) + "\n" + "\t" * ind + "}"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return '"' + v.replace('"', '\\"') + '"'
    if v is None:
        return "nil"
    return repr(round(v, 5)) if isinstance(v, float) else str(v)


SPECS = {
    "CryptGhoul": dict(build=ghoul, hip=2.2, root=(2.4, 2.0, 1.4), anims=ghoul_anims, weights={"Head": 1.5},
                       metal={}, metal_regex=None),
    "BoneArcher": dict(build=archer, post=archer_post, hip=2.2, root=(2.0, 2.0, 1.0), anims=archer_anims,
                       weights={"Head": 1.6, "StringTop": 0.3, "StringBottom": 0.3}, metal=ARCHER_METAL,
                       metal_regex="Metal"),
    "CryptWraith": dict(build=wraith, post=wraith_post, hip=3.2, root=(2.0, 2.0, 1.0), anims=wraith_anims,
                        weights={"Head": 1.4}, metal={}, metal_regex=None),
}


def save_clean_blend(path):
    """write only the data blocks (no window manager / file-browser state, which holds the user's home path) with the
    baked maps as RELATIVE external PNGs (packed images keep their original absolute path)."""
    d = os.path.dirname(path)
    for im in bpy.data.images:
        if im.packed_file:
            im.unpack(method="USE_ORIGINAL")
        if im.filepath_raw:
            im.filepath_raw = os.path.join(d, os.path.basename(bpy.path.abspath(im.filepath_raw)))
    blocks = set()
    for coll in (bpy.data.scenes, bpy.data.objects, bpy.data.collections, bpy.data.meshes, bpy.data.materials,
                 bpy.data.images, bpy.data.actions, bpy.data.worlds, bpy.data.lights, bpy.data.cameras):
        blocks |= set(coll)
    bpy.data.libraries.write(path, blocks, path_remap="RELATIVE_ALL", fake_user=True, compress=True)


def main():
    reset()
    S = SPECS[NAME]
    R = K.Rig(NAME, S["hip"], S["root"])
    S["build"](R)
    R.build()
    if S.get("post"):
        S["post"](R)
        R.rest()
    tot = sum(K.tris(o) for o in R.mesh_parts())
    zmin = min((o.matrix_world @ v.co).z for o in R.mesh_parts() for v in o.data.vertices)
    print(f"GROUND {NAME}: lowest point z = {zmin:.3f}")
    print(f"ENEMY {NAME}: {tot} tris, {len(R.order)} parts: " + ", ".join(f"{p}={K.tris(R.objs[p])}" for p in R.order))
    if MODE == "preview":
        preview(R)
        return
    if MODE == "anims":                                      # animation-only refresh: GLB, maps and rig untouched
        S["anims"](R)
        rig = rig_data(R); anims = anim_data(R)
        if os.environ.get("SWEEP"):
            exec(open(os.environ["SWEEP"]).read(), dict(globals(), R=R, rig=rig))
            return
        old = json.load(open(os.path.join(OUT, f"{NAME}_rig.json")))
        drift = max(abs(a - b) for p in rig["parts"] for k in ("centre", "C0", "C1")
                    for a, b in zip(rig["parts"][p][k], old["parts"][p][k]))
        print(f"RIG vs committed: max drift {drift:.6f}")
        assert drift < 1e-3 and rig["order"] == old["order"], "rig changed: a full rebuild is needed"
        errs = {n: check_motor_math(R, rig, anims, n) for n in anims}
        print("MOTOR MATH max error per anim:", {n: round(e, 5) for n, e in errs.items()})
        assert max(errs.values()) < 1e-3, errs
        fl = floor_check(R, rig, anims)
        print("FLOOR lowest y per anim (y, part, t):", {n: (round(v[0], 3), v[1], v[2]) for n, v in fl.items()})
        if "--write" in ARGS:
            rig = old                                        # keep the committed rig byte-identical
            json.dump(anims, open(os.path.join(OUT, f"{NAME}_anims.json"), "w"), indent=1)
            open(os.path.join(OUT, f"{NAME}Data.luau"), "w").write(
                "-- generated by art/enemies/build_enemies.py: rig + animations for " + R.name + " (Roblox frame)\n"
                "return " + to_luau(dict(rig=rig, anims=anims)) + "\n")
            print(f"WROTE {NAME}_anims.json + {NAME}Data.luau")
        return
    glow = {p: list(R.objs[p].data.materials) for p in R.order}
    uv_atlas(R, S.get("weights"))
    imgs, paths = bake_maps(R, S.get("metal"))
    final_material(R, imgs, metal=bool(S.get("metal_regex")))
    for p in getattr(R, "glow_parts", []):                  # glow parts keep their plain material (no maps)
        R.objs[p].data.materials.clear()
        for m in glow[p]:
            R.objs[p].data.materials.append(m)
    S["anims"](R)
    rig = rig_data(R); anims = anim_data(R)
    errs = {n: check_motor_math(R, rig, anims, n) for n in anims}
    print("MOTOR MATH max error per anim:", {n: round(e, 5) for n, e in errs.items()})
    assert max(errs.values()) < 1e-3, errs
    R.rest()
    export(R, imgs, rig, anims, S.get("metal_regex"))
    for h in R.hi.values():
        bpy.data.objects.remove(h)
    save_clean_blend(os.path.join(OUT, f"{NAME}.blend"))
    print(f"DONE {NAME}: {tot} tris")


if not LIB:
    main()
