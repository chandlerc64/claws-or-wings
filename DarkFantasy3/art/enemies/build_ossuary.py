"""build_ossuary.py - the Drowned Ossuary's own enemies for Dark Fantasy 3 (plan item 9 follow-up): DrownedThrall,
OssuaryCrawler and the boss Bellwarden.  Same package format and rig contract as the Sunken Crypt enemies
(build_enemies.py / enemykit.py / studio/EnemyRigBuilder.luau), built on that library.

  blender -b --factory-startup --python-exit-code 1 -P build_ossuary.py -- <DrownedThrall|OssuaryCrawler|Bellwarden> [preview|full|anims]

preview = geometry + flat materials + a turnaround (shape check); full (default) = + bake 1024 PBR, animations, motor
maths + floor check, GLB (glb_zero_metal), rig/anim JSON, Data.luau, blend.  anims = animation-only refresh (see
build_enemies.py).  Outputs go to art/enemies/<Name>/.

Frame: 1 Blender unit = 1 stud, Z up, faces +Y, right = +X, origin = the ground point under the feet centre.
Roblox-local (x, y, z) = Blender (x, z, -y).  HumanoidRootPart centre = HipHeight + 1 above the ground point.
"""
import sys, os, math, random, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["ENEMY_LIB"] = "1"
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion, noise
import enemykit as K
import build_enemies as BE
from build_enemies import pbr, limb, finger, claw, LR, lerp, bez, long_bone, glow_material
V = Vector
TAU = 2 * math.pi
X = V((1, 0, 0))

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NAME = ARGS[0] if ARGS else "DrownedThrall"
MODE = ARGS[1] if len(ARGS) > 1 else "full"
OUT = os.path.join(HERE, NAME)
os.makedirs(OUT, exist_ok=True)
BE.OUT = OUT
BE.NAME = NAME
BE.MODE = MODE
BE.ARGS = ARGS


def mx(p):
    return (-p[0], p[1], p[2])


def sided(piv, sx):
    return (lambda k: V(piv[k])) if sx < 0 else (lambda k: V(mx(piv[k])))


def humanoid_rig(R, piv):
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


def wrap_band(name, c0, c1, r0, r1, turns, width, seed, mat, n=22, lift=0.012, sag=0.0):
    """a strip of burial cloth wound in a spiral round a limb or the trunk from c0 to c1 (radii r0 -> r1): a flat sheet
    of cloth (half-width `width`) with a frayed, uneven edge, lying on the body."""
    c0 = V(c0); c1 = V(c1)
    d = (c1 - c0).normalized()
    a_ = d.cross(V((0, 0, 1)) if abs(d.z) < 0.9 else V((0, 1, 0))).normalized()
    b_ = d.cross(a_).normalized()
    rr = random.Random(seed)
    ph = rr.uniform(0, TAU)
    def centre(t):
        ang = ph + t * turns * TAU
        rad_ = a_ * math.cos(ang) + b_ * math.sin(ang)
        r = lerp(r0, r1, t) + lift + 0.012 * noise.noise(V((t * 9, seed, 0)))
        return c0.lerp(c1, t) + rad_ * r - V((0, 0, sag * math.sin(t * math.pi))), rad_
    def f(u, v):
        p, rad_ = centre(v)
        p2, _ = centre(min(1.0, v + 0.01)); p1, _ = centre(max(0.0, v - 0.01))
        tan = (p2 - p1).normalized()
        across = tan.cross(rad_).normalized()
        fray = 1 + 0.22 * noise.noise(V((v * 23, u * 3, seed))) + 0.12 * math.sin(v * 61 + seed)
        w = width * fray
        bulge = 0.025 * math.sin(u * math.pi)                         # the cloth stands off the skin a little mid-band
        return p + across * ((u - 0.5) * 2 * w) + rad_ * bulge
    o = K.grid_surface(name, f, 2, max(8, int(n * 0.75)), thick=0.018)
    K.displace_noise(o, 0.008, 9.0, seed)
    K.assign(o, mat)
    return o


def strip(name, top, down, length, width, seed, mat, curl=0.0, nv=4, thick=0.014, twist=0.0):
    """a hanging torn strip (cloth or weed ribbon) from top, falling along down."""
    top = V(top); down = V(down).normalized()
    side = down.cross(V((0, 1, 0)) if abs(down.y) < 0.9 else V((1, 0, 0))).normalized()
    out = down.cross(side).normalized()
    rr = random.Random(seed)
    tear = rr.uniform(0.7, 1.0)
    def f(u, v):
        L = length * (tear if u > 0.5 else 1.0) ** (v * 2)
        w = width * (1 - 0.55 * v) * (1 + 0.15 * math.sin(v * 7 + seed))
        ang = twist * v
        sd = side * math.cos(ang) + out * math.sin(ang)
        p = top + down * (v * L) + sd * ((u - 0.5) * w) + out * (curl * v * v + 0.03 * math.sin(v * 9 + seed))
        return p
    o = K.grid_surface(name, f, 2, nv, thick=thick)
    K.displace_noise(o, 0.012, 7.0, seed)
    K.assign(o, mat)
    return o


def barnacles(name, centre, normal, count, spread, seed, mat, size=0.05):
    """a cluster of acorn barnacles: short truncated cones with an open crater, on a surface patch."""
    rr = random.Random(seed)
    n = V(normal).normalized()
    t1 = n.cross(V((0, 0, 1)) if abs(n.z) < 0.9 else V((1, 0, 0))).normalized()
    t2 = n.cross(t1)
    out = []
    for k in range(count):
        a = rr.uniform(0, TAU); r = spread * math.sqrt(rr.random())
        c = V(centre) + (t1 * math.cos(a) + t2 * math.sin(a)) * r
        s = size * rr.uniform(0.6, 1.3)
        h = s * rr.uniform(0.7, 1.2)
        pts = [c - n * s * 0.4, c + n * h * 0.5, c + n * h, c + n * h * 0.82]
        o = K.tube("barn", pts, [s, s * 0.85, s * 0.5, s * 0.28], segs=5, cap_start=True, cap_end=True)
        out.append(o)
    o = K.join(out, name)
    K.assign(o, mat)
    return o



def _noanim(R):
    """drop the last-keyed action from every part: with an action assigned, the depsgraph re-applies its curves and
    a pose set by hand (IK, chain solving) reads back wrong."""
    for o in R.mesh_parts():
        if o.animation_data and o.animation_data.action:
            o.animation_data.action = None


def plant_leg(R, pose, root, side, ankle, pole=None, foot_q=None):
    """IK the leg so the ankle pivot lands on `ankle` (model space), knee toward pole (default: ahead); the foot's
    world rotation = foot_q (default identity: flat on the floor, toes ahead)."""
    _noanim(R)
    a = V(ankle)
    R.ik2(pose, side + "UpperLeg", side + "LowerLeg", side + "Foot", a, V(pole) if pole else a + V((0, 3.0, 1.5)), root)
    pose[side + "Foot"] = R.world_rot_eul(side + "Foot", pose, foot_q or Quaternion())
    R.apply_pose(pose, root)
    got = R.objs[side + "Foot"].matrix_world.translation
    if (got - a).length > 0.03:
        print(f"IKMISS {side} leg: target {tuple(round(x, 2) for x in a)} got {tuple(round(x, 2) for x in got)}")
    return pose


def plant_hand(R, pose, root, side, wrist, pole, hand_q=None):
    """IK the arm so the wrist pivot lands on `wrist`, elbow toward pole; hand world rotation hand_q (default: fingers
    ahead and down, the palm on the floor)."""
    _noanim(R)
    R.ik2(pose, side + "UpperArm", side + "LowerArm", side + "Hand", V(wrist), V(pole), root)
    q = hand_q or Euler((math.radians(75), 0, 0)).to_quaternion()
    pose[side + "Hand"] = R.world_rot_eul(side + "Hand", pose, q)
    return pose


def kneel_feet(sx, ank_back, ank_z):
    """feet for a kneel: the instep on the floor, the sole turned up, toes pointing back."""
    return Euler((math.radians(172), 0, 0)).to_quaternion()


# =====================================================================================================  DROWNED THRALL
def drowned_skin(name, c1, c2, c3, seam=(0.055, 0.03, 0.035), rough=(0.48, 0.72), wrinkle=0.35, seams=0.6, mottle=3.2):
    """waterlogged skin: grey-green with livid mottling (pbr), plus split seams (noise-warped cell edges, shown only in
    patches) that darken the colour and cut into the bump, and macerated wrinkles (distorted wave bands) in the bump.
    Wet: low roughness.  All in the material, so the high-to-low normal bake carries it."""
    m = pbr(name, c1, c2, rough=rough, scale=4.5, bump=0.4, bump_scale=60, c3=c3, mottle=mottle)
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    tc = next(n for n in N if n.type == "TEX_COORD")
    bump = next(n for n in N if n.type == "BUMP")
    fine = bump.inputs["Height"].links[0].from_socket
    # split seams: voronoi edges on warped coords, masked to patches
    warp = N.new("ShaderNodeTexNoise"); warp.inputs["Scale"].default_value = 3.0; warp.inputs["Detail"].default_value = 2
    L.new(tc.outputs["Object"], warp.inputs["Vector"])
    vadd = N.new("ShaderNodeVectorMath"); vadd.operation = "MULTIPLY_ADD"; vadd.inputs[1].default_value = (0.35, 0.35, 0.35)
    L.new(warp.outputs["Color"], vadd.inputs[0]); L.new(tc.outputs["Object"], vadd.inputs[2])
    vor = N.new("ShaderNodeTexVoronoi"); vor.feature = "DISTANCE_TO_EDGE"; vor.inputs["Scale"].default_value = 3.2
    L.new(vadd.outputs[0], vor.inputs["Vector"])
    edge = N.new("ShaderNodeMapRange"); edge.inputs["From Min"].default_value = 0.0; edge.inputs["From Max"].default_value = 0.035
    edge.inputs["To Min"].default_value = 1.0; edge.inputs["To Max"].default_value = 0.0
    L.new(vor.outputs["Distance"], edge.inputs["Value"])
    patch = N.new("ShaderNodeTexNoise"); patch.inputs["Scale"].default_value = 1.6; patch.inputs["Detail"].default_value = 1
    L.new(tc.outputs["Object"], patch.inputs["Vector"])
    pm = N.new("ShaderNodeMapRange"); pm.inputs["From Min"].default_value = 0.57; pm.inputs["From Max"].default_value = 0.63
    L.new(patch.outputs["Fac"], pm.inputs["Value"])
    sm = N.new("ShaderNodeMath"); sm.operation = "MULTIPLY"
    L.new(edge.outputs["Result"], sm.inputs[0]); L.new(pm.outputs["Result"], sm.inputs[1])
    sm2 = N.new("ShaderNodeMath"); sm2.operation = "MULTIPLY"; sm2.inputs[1].default_value = seams
    L.new(sm.outputs[0], sm2.inputs[0])
    base = b.inputs["Base Color"].links[0].from_socket
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(sm2.outputs[0], mix.inputs[0]); L.new(base, mix.inputs[6]); mix.inputs[7].default_value = (*seam, 1)
    L.new(mix.outputs[2], b.inputs["Base Color"])
    # macerated wrinkles
    wave = N.new("ShaderNodeTexWave"); wave.inputs["Scale"].default_value = 16.0; wave.inputs["Distortion"].default_value = 14.0
    wave.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Object"], wave.inputs["Vector"])
    h1 = N.new("ShaderNodeMath"); h1.operation = "MULTIPLY_ADD"; h1.inputs[1].default_value = wrinkle
    L.new(wave.outputs["Fac"], h1.inputs[0]); L.new(fine, h1.inputs[2])
    h2 = N.new("ShaderNodeMath"); h2.operation = "MULTIPLY_ADD"; h2.inputs[1].default_value = -1.2
    L.new(sm2.outputs[0], h2.inputs[0]); L.new(h1.outputs[0], h2.inputs[2])
    L.new(h2.outputs[0], bump.inputs["Height"])
    bump.inputs["Strength"].default_value = 0.55
    return m


def thrall_mats():
    return dict(
        skin=drowned_skin("t_skin", (0.026, 0.036, 0.024), (0.048, 0.06, 0.04), (0.02, 0.018, 0.024), wrinkle=0.06),
        mac=drowned_skin("t_mac", (0.05, 0.056, 0.044), (0.08, 0.084, 0.066), (0.03, 0.028, 0.03), wrinkle=0.45, seams=0.3,
                         rough=(0.5, 0.74)),                        # macerated hands and feet: paler, washerwoman wrinkles
        wrap=pbr("t_wrap", (0.026, 0.021, 0.014), (0.05, 0.042, 0.028), rough=(0.45, 0.75), scale=10, bump=0.55, bump_scale=110,
                 c3=(0.014, 0.014, 0.011), mottle=5),
        weed=pbr("t_weed", (0.025, 0.045, 0.025), (0.07, 0.1, 0.045), rough=(0.28, 0.45), scale=14, bump=0.2, bump_scale=60),
        hair=pbr("t_hair", (0.022, 0.022, 0.02), (0.05, 0.05, 0.042), rough=(0.25, 0.4), scale=30, bump=0.3, bump_scale=150),
        barn=pbr("t_barn", (0.2, 0.195, 0.18), (0.11, 0.11, 0.105), rough=(0.6, 0.8), scale=30, bump=0.5, bump_scale=90,
                 c3=(0.12, 0.12, 0.13), mottle=8),
        mussel=pbr("t_mussel", (0.018, 0.022, 0.035), (0.06, 0.07, 0.1), rough=(0.18, 0.35), scale=25, bump=0.25, bump_scale=80),
        nail=pbr("t_nail", (0.05, 0.05, 0.045), (0.11, 0.1, 0.085), rough=(0.3, 0.5), scale=20, bump=0.0),
        eye=pbr("t_eye", (0.14, 0.15, 0.145), (0.1, 0.11, 0.11), rough=(0.35, 0.5), scale=20, bump=0.0),     # milky film, dim
        mouth=pbr("t_mouth", (0.012, 0.01, 0.012), (0.025, 0.018, 0.02), rough=(0.6, 0.8), scale=20, bump=0.0),
    )


def drape(name, pts, w, mat, seed=0, thick=0.012, around=None):
    """a flat ribbon (weed strand, hair lock) laid along a polyline: over a shoulder, down a back.  It lies flat on the
    surface whose outward normal is (point - around), or (when around is None) faces front/back."""
    rr = random.Random(seed)
    P = [V(p) + V((rr.uniform(-0.02, 0.02), rr.uniform(-0.02, 0.02), 0)) for p in pts]
    n = len(P)
    def at(v):
        x = v * (n - 1); i = min(int(x), n - 2); t = x - i
        return P[i].lerp(P[i + 1], t), (P[i + 1] - P[i]).normalized()
    def f(u, v):
        p, tan = at(v)
        nrm = (p - V(around)).normalized() if around is not None else (V((0, 1, 0)) if abs(tan.y) < 0.7 else V((0, 0, 1)))
        side = tan.cross(nrm)
        side = side.normalized() if side.length > 1e-4 else V((1, 0, 0))
        ww = w * (1 - 0.6 * v ** 1.5) * (1 + 0.2 * math.sin(v * 17 + seed))
        return p + side * ((u - 0.5) * 2 * ww)
    o = K.grid_surface(name, f, 1, n - 1, thick=thick)
    K.assign(o, mat)
    return o


def mussels(name, centre, normal, count, spread, seed, mat, size=0.08):
    """a clump of blue-black mussels: long narrow shells, roughly radiating from the clump's root."""
    rr = random.Random(seed)
    n = V(normal).normalized()
    t1 = n.cross(V((0, 0, 1)) if abs(n.z) < 0.9 else V((1, 0, 0))).normalized()
    t2 = n.cross(t1)
    out = []
    for k in range(count):
        a = rr.uniform(0, TAU); r = spread * math.sqrt(rr.random())
        d = (t1 * math.cos(a) + t2 * math.sin(a))
        c = V(centre) + d * r + n * size * 0.35
        s = size * rr.uniform(0.75, 1.25)
        o = K.ellipsoid("mus", V((0, 0, 0)), (s * 0.42, s, s * 0.3), segs=6, rings=4)
        ax = (d * 0.8 + n * 0.5).normalized()
        q = K.look_quat(ax, n)
        o.data.transform(Matrix.Translation(c) @ q.to_matrix().to_4x4())
        out.append(o)
    o = K.join(out, name)
    K.assign(o, mat)
    return o


def thrall(R):
    """a drowned corpse a century under black water: bloated but sagging, sodden grey-green skin with livid mottling,
    split seams and macerated wrinkled hands and feet; a slack, sunken face with the jaw dropped open, filmed eyes deep
    in their sockets and lank black hair; rotted burial wraps wound round torso and limbs, torn and hanging; river weed
    draped over the shoulders; barnacle and mussel crusts on the shoulders, back and forearms.  ~6.5 studs."""
    M = thrall_mats()
    piv = dict(root=(0, 0.05, 3.15), waist=(0, 0.1, 3.6), neck=(0, 0.42, 5.6),
               shL=(-1.02, 0.12, 5.22), elL=(-1.3, 0.3, 3.95), wrL=(-1.3, 0.55, 2.72),
               hipL=(-0.52, 0.02, 3.0), knL=(-0.6, 0.2, 1.62), anL=(-0.6, -0.04, 0.38))
    # ------------------------------------------------ UpperTorso: slack sagging chest, sloping shoulders, hunched back
    m = K.Meta("chest", res=0.03)
    m.ellip((0, 0.1, 4.55), (0.95, 0.7, 0.85))                     # barrel chest
    m.ellip((0, -0.27, 4.95), (0.8, 0.55, 0.6))                    # hunched upper back
    m.ellip((0, 0.4, 4.15), (0.82, 0.52, 0.55))                    # upper belly
    for sx in (-1, 1):
        m.ellip((sx * 0.42, 0.52, 4.3), (0.36, 0.3, 0.38), rot=(0.55, 0, 0))   # sagging, drooping pectorals
        m.ellip((sx * 0.62, 0.0, 5.18), (0.55, 0.38, 0.28), rot=(0, sx * 0.35, 0))  # trapezius / sloping shoulders
        m.ball((sx * 0.95, 0.1, 5.15), 0.36)                       # shoulder heads
        m.capsule((sx * 0.25, 0.7, 4.0), (sx * 0.7, 0.55, 4.02), 0.07, neg=True)   # fold under the hanging breast
        m.capsule((sx * 0.86, 0.05, 4.0), (sx * 0.8, 0.35, 3.9), 0.06, neg=True)   # flank skin fold
    m.capsule((0, 0.2, 5.25), (0, 0.38, 5.65), 0.33)               # thick neck root
    m.ellip((0, 0.58, 3.85), (0.6, 0.25, 0.25))
    R.add("UpperTorso", m.mesh(1850, mat=M["skin"], seed=1, detail=((0.01, 16.0), (0.02, 5.0))))
    # crusts: barnacles and mussels on both shoulders and the upper back
    R.add("UpperTorso", barnacles("barnU", (0.55, -0.55, 5.1), (0.4, -0.8, 0.45), 9, 0.3, 3, M["barn"], 0.1))
    R.add("UpperTorso", barnacles("barnU2", (-0.95, 0.0, 5.45), (-0.5, 0, 0.85), 7, 0.24, 4, M["barn"], 0.095))
    R.add("UpperTorso", barnacles("barnU3", (0.9, 0.15, 5.48), (0.45, 0.1, 0.9), 6, 0.22, 6, M["barn"], 0.09))
    R.add("UpperTorso", mussels("musU", (-0.45, -0.68, 5.1), (-0.3, -0.9, 0.3), 7, 0.22, 7, M["mussel"], 0.15))
    R.add("UpperTorso", mussels("musU2", (0.82, -0.2, 5.4), (0.6, -0.4, 0.7), 5, 0.14, 8, M["mussel"], 0.14))
    # burial wraps: broad rotted bands wound round the chest, crossing
    for k, (z0, z1, tw) in enumerate(((3.85, 4.35, 1.0), (4.3, 4.75, 1.0), (4.0, 4.95, 0.9))):
        R.add("UpperTorso", wrap_band("cwrap", (0, 0.13, z0), (0, 0.1, z1), 0.97, 0.96, tw, 0.17, 10 + k, M["wrap"], n=28,
                                      lift=0.02))
    # torn wrap ends and weed: weed strands draped over each shoulder (front and back), wrap tatters down the back
    WEED = {-1: ((0.48, 4.3, 0.62, 0.075, 1.2), (0.78, 4.75, 0.7, 0.045, 0.7), (0.95, 5.0, 1.05, 0.035, 1.5)),
            1: ((0.62, 4.5, 0.4, 0.06, 1.6), (0.88, 4.2, 0.95, 0.05, 0.9))}
    for sx in (-1, 1):
        for j, (fx, fz, bx, w, L) in enumerate(WEED[sx]):
            rj = random.Random(90 + j + 7 * (sx > 0))
            mid = fx + rj.uniform(-0.12, 0.12)
            pts = [V((sx * fx, 0.9, fz)), V((sx * (fx + mid) / 2, 0.8, (fz + 5.4) / 2)), V((sx * mid, 0.45, 5.55)),
                   V((sx * (mid + 0.03), 0.0, 5.63)), V((sx * (mid + bx) / 2, -0.5, 5.4)), V((sx * bx, -0.86, 4.85)),
                   V((sx * bx * 1.08, -0.9, 4.8 - L))]
            R.add("UpperTorso", drape("weed", pts, w, M["weed"], seed=30 + j + (sx > 0) * 5, around=(sx * 0.5, 0.0, 4.6)))
    hang = [((-1.05, -0.2, 5.3), (-0.15, -0.3, -1), 1.6, 0.26, "wrap"), ((0.4, -0.72, 5.0), (0.05, -0.25, -1), 2.0, 0.3, "wrap"),
            ((-0.5, -0.74, 4.8), (0, -0.2, -1), 1.4, 0.24, "wrap"), ((0.9, 0.5, 4.2), (0.25, 0.2, -1), 1.2, 0.18, "wrap"),
            ((-0.7, 0.62, 3.95), (-0.15, 0.25, -1), 0.9, 0.16, "wrap")]
    for k, (top, dn, L, w, mt) in enumerate(hang):
        R.add("UpperTorso", strip("hang", top, dn, L, w, 20 + k, M[mt], curl=-0.12))
    # ------------------------------------------------ LowerTorso: the distended, hanging belly, hips, loin wraps
    m = K.Meta("belly", res=0.03)
    m.ellip((0, 0.45, 3.35), (0.95, 0.85, 0.85))                   # distended belly, sagging low
    m.ellip((0, -0.05, 3.15), (0.85, 0.55, 0.55))                  # hips
    m.ellip((0, -0.35, 3.0), (0.55, 0.35, 0.45))                   # buttocks
    for sx in (-1, 1):
        m.ball((sx * 0.55, 0.05, 2.95), 0.36)
    m.capsule((-0.6, 0.9, 2.72), (0.6, 0.9, 2.72), 0.08, neg=True)  # the belly's overhang crease
    m.ball((0, 1.22, 3.4), 0.06, neg=True)                         # navel
    R.add("LowerTorso", m.mesh(1300, mat=M["skin"], seed=2, detail=((0.01, 16.0), (0.02, 5.0))))
    for k in range(3):
        R.add("LowerTorso", wrap_band("lwrap", (0, 0.2, 2.7 + k * 0.3), (0, 0.15, 2.98 + k * 0.3), 0.99, 1.0, 1.0,
                                      0.16, 30 + k, M["wrap"], n=26, lift=0.02))
    for k, a in enumerate((-0.5, 0.15, 0.7, 2.6, 3.3, 3.9)):
        top = V((math.sin(a) * 0.95, 0.2 + math.cos(a) * 0.75, 2.85))
        R.add("LowerTorso", strip("loin", top, (math.sin(a) * 0.25, math.cos(a) * 0.25, -1), 0.7 + 0.15 * (k % 3), 0.34, 40 + k,
                                  M["wrap"], curl=0.1))
    R.add("LowerTorso", barnacles("barnL", (0.7, -0.35, 3.25), (0.7, -0.6, 0.1), 5, 0.15, 5, M["barn"], 0.06))
    # ------------------------------------------------ Head: swollen, sagging, slack; jaw dropped, eyes filmed and sunk
    hc = V((0, 0.78, 6.0))
    m = K.Meta("head", res=0.016)
    m.ellip(hc + V((0, -0.08, 0.08)), (0.39, 0.48, 0.44))           # swollen cranium, long
    m.ellip(hc + V((0, 0.18, -0.2)), (0.38, 0.3, 0.3))             # puffy face
    for sx in (-1, 1):
        m.ellip(hc + V((sx * 0.27, 0.2, -0.42)), (0.15, 0.16, 0.24), rot=(0.2, 0, 0))   # jowls hanging below the jaw line
        m.ball(hc + V((sx * 0.17, 0.4, 0.02)), 0.1)                # heavy brow
        m.ellip(hc + V((sx * 0.16, 0.45, -0.1)), (0.115, 0.11, 0.1), neg=True)   # deep, hollow sockets
        m.ball(hc + V((sx * 0.3, 0.33, 0.06)), 0.07, neg=True)     # sunken temples
        m.ball(hc + V((sx * 0.42, -0.02, -0.06)), 0.09)            # ears, swollen
        m.ellip(hc + V((sx * 0.17, 0.42, -0.21)), (0.08, 0.05, 0.035))   # sagging lower lids / eye bags
    m.ellip(hc + V((0, 0.47, -0.13)), (0.055, 0.06, 0.09))         # collapsed, flattened nose
    m.ball(hc + V((0, 0.52, -0.2)), 0.04, neg=True)                # nostril pit
    m.ellip(hc + V((0.01, 0.43, -0.44)), (0.1, 0.12, 0.09), neg=True)            # the slack gape: a dark centre ...
    for sx in (-1, 1):                                                             # ... dragged down at the corners
        m.capsule(hc + V((0.01, 0.45, -0.43)), hc + V((sx * 0.19, 0.36, -0.54 - 0.03 * (sx > 0))), 0.06, neg=True)
    m.capsule(V(piv["neck"]) + V((0, -0.05, -0.1)), hc + V((0, -0.1, -0.25)), 0.3)  # neck
    R.add("Head", m.mesh(1350, mat=M["skin"], seed=3, detail=((0.007, 20.0), (0.014, 6.0))))
    m = K.Meta("jaw", res=0.014)                                     # the lower jaw, dropped and hanging
    m.ellip(hc + V((0.04, 0.29, -0.68)), (0.24, 0.18, 0.1), rot=(0.5, 0.12, 0))
    for sx in (-1, 1):
        m.capsule(hc + V((sx * 0.3, 0.05, -0.3)), hc + V((sx * 0.19, 0.27, -0.62)), 0.08)
    m.ellip(hc + V((0, 0.12, -0.7)), (0.28, 0.2, 0.15))             # slack double chin
    R.add("Head", m.mesh(450, mat=M["skin"], seed=4, detail=((0.007, 20.0),)))
    mo = K.ellipsoid("mouth", hc + V((0, 0.27, -0.47)), (0.19, 0.07, 0.12), segs=8, rings=5); K.assign(mo, M["mouth"])
    R.add("Head", mo)
    for sx in (-1, 1):                                               # the sockets: empty, a dark hollow deep inside
        e = K.ellipsoid("socket", hc + V((sx * 0.16, 0.37, -0.1)), (0.075, 0.03, 0.06), segs=8, rings=4)
        K.assign(e, M["mouth"]); R.add("Head", e)
    rr = random.Random(7)
    teeth = []
    for k in range(7):                                               # a few loose, uneven teeth left
        if k in (1, 3, 4):
            continue
        a = -0.8 + 1.6 * k / 6
        tx, ty = 0.11 * math.sin(a), 0.34 + 0.1 * math.cos(a)
        tz = -0.3 if k % 2 else -0.56
        dz = -rr.uniform(0.04, 0.07) if k % 2 else rr.uniform(0.03, 0.06)
        teeth.append(K.cone("t", hc + V((tx, ty, tz)), hc + V((tx + rr.uniform(-0.01, 0.01), ty, tz + dz)), 0.022, 0.012, segs=5, rings=1))
    o = K.join(teeth, "teeth"); K.assign(o, M["nail"]); R.add("Head", o)
    # a rotted shroud strip over the back of the head
    def shroud(u, v):
        a = lerp(-1.1, 1.1, u)
        ph = lerp(0.2, 1.6, v)
        r = 0.49 + 0.02 * math.sin(u * 13)
        return hc + V((math.sin(a) * r * math.cos(ph * 0.6), -math.sin(ph) * r * 0.95 - 0.05 + 0.15 * max(0, ph - 1.2),
                       math.cos(a) * r * math.cos(ph) * 0.95 + 0.04 - 0.3 * max(0, ph - 1.0)))
    o = K.grid_surface("shroud", shroud, 8, 6, thick=0.02); K.displace_noise(o, 0.02, 6, 8); K.assign(o, M["wrap"])
    R.add("Head", o)
    # lank, wet hair: thin locks from the crown, plastered over the scalp and hanging past the cheeks and nape
    rr = random.Random(11)
    for k in range(18):
        a = lerp(-2.6, 2.6, k / 17) + rr.uniform(-0.1, 0.1)          # around the crown, front to back
        root = hc + V((math.sin(a) * 0.2, math.cos(a) * 0.2 + 0.02, 0.5))
        pts = [root]
        for j in range(1, 7):
            t = j / 6
            r_ = 0.2 + 0.3 * min(1, t * 2.2)
            z = 0.5 - 1.25 * t
            pts.append(hc + V((math.sin(a) * (r_ + 0.03 * t) + rr.uniform(-0.02, 0.02),
                               math.cos(a) * r_ * (0.9 if math.cos(a) > 0 else 1.0) + 0.02, z)))
        if math.cos(a) > 0.55:                                           # keep the face clear: front locks part aside
            continue
        R.add("Head", drape("hair", pts, 0.04, M["hair"], seed=60 + k, thick=0.008, around=hc))
    R.add("Head", strip("hweed", hc + V((0.3, -0.25, 0.3)), (0.3, -0.3, -1), 0.9, 0.09, 50, M["weed"], curl=0.05, twist=1.6))
    # ------------------------------------------------ arms: heavy swollen arms, macerated grasping hands, black nails
    for side, sx in (("Left", -1), ("Right", 1)):
        P = sided(piv, sx)
        sh, el, wr = P("shL"), P("elL"), P("wrL")
        d1 = (el - sh).normalized(); d2 = (wr - el).normalized()
        m = K.Meta("uarm", res=0.022)
        m.ball(sh, 0.34)
        limb(m, sh, el, 0.3, 0.24, bulge=(0.45, (0.3, 0.5, 0.28), V((sx * 0.04, 0.02, 0))))
        m.ellip(sh.lerp(el, 0.62) + V((0, -0.07, -0.02)), (0.26, 0.42, 0.24), rot=K.look_quat(d1, V((0, -1, 0))))   # hanging flab
        R.add(side + "UpperArm", m.mesh(560, mat=M["skin"], seed=5 + sx, detail=((0.01, 16.0),)))
        R.add(side + "UpperArm", wrap_band("awrap", sh.lerp(el, 0.3), sh.lerp(el, 0.9), 0.33, 0.28, 1.8, 0.12, 60 + sx, M["wrap"],
                                           lift=0.02))
        m = K.Meta("farm", res=0.02)
        m.ball(el, 0.24)
        limb(m, el, wr, 0.23, 0.17, bulge=(0.3, (0.25, 0.42, 0.22), V((0, 0.03, 0))))
        R.add(side + "LowerArm", m.mesh(520, mat=M["skin"], seed=7 + sx, detail=((0.01, 16.0),)))
        R.add(side + "LowerArm", wrap_band("fwrap", el.lerp(wr, 0.45), el.lerp(wr, 0.95), 0.22, 0.18, 1.5, 0.11, 64 + sx, M["wrap"],
                                           lift=0.02))
        R.add(side + "LowerArm", barnacles("barnA", el.lerp(wr, 0.22) + V((sx * 0.2, -0.08, 0)), (sx, -0.4, 0.1), 7, 0.14,
                                           9 + sx, M["barn"], 0.08))
        R.add(side + "LowerArm", mussels("musA", el.lerp(wr, 0.18) + V((sx * 0.05, -0.22, 0)), (sx * 0.3, -1, 0), 4, 0.1,
                                         12 + sx, M["mussel"], 0.13))
        R.add(side + "LowerArm", strip("fstrip", el.lerp(wr, 0.6) + V((sx * 0.18, -0.1, 0)), (sx * 0.2, -0.3, -1), 0.9, 0.16,
                                       70 + sx, M["wrap"], curl=0.05))
        # hand: palm faces the body, long fingers curled to grab, black nails; pale, wrinkled, macerated
        curl = X * -sx
        fwd = V((0, 1, 0))
        m = K.Meta("hand", res=0.014)
        pc = wr + d2 * 0.3
        m.ellip(pc, (0.24, 0.32, 0.11), rot=K.look_quat(d2, X))
        m.capsule(wr, pc, 0.16)
        nails = []
        for f in range(4):
            off = (f - 1.5) * 0.12 + 0.03
            base = pc + d2 * 0.27 + fwd * off + curl * 0.01
            lens = [(0.26, 0.3, 0.28, 0.22)[f], (0.18, 0.2, 0.19, 0.15)[f], (0.12, 0.14, 0.13, 0.1)[f]]
            tip, td = finger(m, base, d2 + fwd * off * 0.6, curl, lens, [0.07, 0.065, 0.055, 0.045], bend=(14, 28, 30))
            nails.append(claw(tip - td * 0.03, td, curl, 0.08, 0.035))
        tb = pc + fwd * 0.2 + curl * 0.09 - d2 * 0.15
        tip, td = finger(m, tb, d2 * 0.5 + fwd * 0.7 + curl * 0.3, curl, [0.2, 0.15, 0.12], [0.08, 0.07, 0.06, 0.05], bend=(10, 18, 22))
        nails.append(claw(tip - td * 0.03, td, curl, 0.07, 0.035))
        R.add(side + "Hand", m.mesh(820, mat=M["mac"], seed=9 + sx, detail=((0.006, 22.0),)))
        o = K.join(nails, "nails"); K.assign(o, M["nail"]); R.add(side + "Hand", o)
        # legs: heavy, swollen thighs, thick calves, broad bare macerated feet, wraps
        hp, kn, an = P("hipL"), P("knL"), P("anL")
        m = K.Meta("thigh", res=0.024)
        m.ball(hp, 0.42)
        limb(m, hp, kn, 0.4, 0.27, bulge=(0.4, (0.38, 0.55, 0.36), V((0, 0.04, 0))))
        m.ball(kn + V((0, 0.12, 0)), 0.22)
        R.add(side + "UpperLeg", m.mesh(560, mat=M["skin"], seed=11 + sx, detail=((0.01, 16.0),)))
        R.add(side + "UpperLeg", wrap_band("twrap", hp.lerp(kn, 0.3), hp.lerp(kn, 0.9), 0.43, 0.31, 1.6, 0.13, 80 + sx, M["wrap"],
                                           lift=0.02))
        m = K.Meta("shin", res=0.02)
        m.ball(kn, 0.26)
        limb(m, kn, an, 0.25, 0.16)
        m.ellip(kn.lerp(an, 0.32) + V((0, -0.1, 0)), (0.25, 0.4, 0.25), rot=K.look_quat((an - kn).normalized(), V((0, -1, 0))))
        m.ball(an, 0.17)
        R.add(side + "LowerLeg", m.mesh(520, mat=M["skin"], seed=13 + sx, detail=((0.01, 16.0),)))
        R.add(side + "LowerLeg", wrap_band("swrap", kn.lerp(an, 0.2), kn.lerp(an, 0.9), 0.28, 0.19, 2.0, 0.12, 84 + sx, M["wrap"],
                                           lift=0.02))
        m = K.Meta("foot", res=0.016)
        heel = V((an.x, an.y - 0.12, 0.17))
        m.capsule(an, heel, 0.17); m.ball(heel, 0.18)
        toe = V((an.x + sx * 0.04, an.y + 0.62, 0.13))
        m.capsule(an + V((0, 0.05, -0.08)), toe, 0.16)
        m.ellip(an.lerp(toe, 0.55) + V((0, 0, -0.04)), (0.22, 0.35, 0.12))
        for t_ in range(4):
            ox = (t_ - 1.5) * 0.09 * -sx
            m.capsule(toe + V((ox, 0, -0.03)), toe + V((ox * 1.2, 0.15, -0.06)), 0.055)
        R.add(side + "Foot", m.mesh(440, mat=M["mac"], seed=15 + sx, detail=((0.006, 22.0),)))
    humanoid_rig(R, piv)


def thrall_anims(R):
    """slow, heavy.  windup 1.0 s (rears back, both arms spread high to seize), attack strikes at 0.18 s (it lurches
    forward and both hands clamp down), walk = a dragging lurch at WalkSpeed ~7 (1.1 s cycle).
    Signs (Blender XYZ Euler, degrees): torso/head +X leans BACK, an arm or leg +X swings FORWARD."""
    rest = dict(UpperTorso=(-6, 0, 0), Head=(-12, 0, -6), UpperArm=(4, 4, 0), LowerArm=(12, 0, 0), Hand=(6, 0, 0))
    def P(**kw):
        d = dict(rest); d.update(kw); return LR(**d)
    R.action("idle", [
        (0.0, P(), (0, 0, 0)),
        (1.5, P(UpperTorso=(-9, 0, 2), Head=(-16, 0, -10), UpperArm=(2, 6, 0), LowerArm=(16, 0, 0),
                UpperLeg=(5, 0, 0), LowerLeg=(-10, 0, 0), Foot=(5, 0, 0)), (0, 0, -0.06)),
        (3.0, P(), (0, 0, 0)),
    ], loop=True, priority="Idle")
    T = 1.1
    def step(ph):
        def leg(p, drag):
            th = 20 * math.cos(p * TAU)
            kn = -6 - (34 * math.sin((p - 0.5) * TAU) if 0.5 <= p < 1.0 else 4 * math.sin(p * TAU))
            ft = -10 * math.cos(p * TAU) + (10 if 0.4 < p < 0.6 else 0)
            if drag:                                  # the right leg drags: less lift, the foot turned in
                kn *= 0.6
                th *= 0.8
            return (th, 0, 0), (kn, 0, 0), (ft, 0, 4 if drag else 0)
        lu, ll, lf = leg(ph % 1, False); ru, rl, rf = leg((ph + 0.5) % 1, True)
        sw = 10 * math.cos(ph * TAU)
        bob = -0.1 * abs(math.cos(ph * TAU)) + 0.02
        return (dict(LeftUpperLeg=lu, LeftLowerLeg=ll, LeftFoot=lf, RightUpperLeg=ru, RightLowerLeg=rl, RightFoot=rf,
                     LeftUpperArm=(-sw + 10, 6, 0), RightUpperArm=(sw + 14, -6, 0), LeftLowerArm=(18, 0, 0), RightLowerArm=(24, 0, 0),
                     LeftHand=(6, 0, 0), RightHand=(6, 0, 0),
                     UpperTorso=(-9, 0, 8 * math.cos(ph * TAU)), LowerTorso=(0, 0, -6 * math.cos(ph * TAU)),
                     Head=(-12, 0, -10 * math.cos(ph * TAU))), (0, 0, bob))
    R.action("walk", [(T * k / 8, *step(k / 8)) for k in range(9)], loop=True, priority="Movement")
    wu_mid = P(UpperTorso=(8, 0, 0), Head=(2, 0, 0), UpperArm=(80, -25, 0), LowerArm=(30, 0, 0), Hand=(-10, 0, 0),
               UpperLeg=(8, 0, 0), LowerLeg=(-12, 0, 0), Foot=(4, 0, 0))
    wu_end = P(UpperTorso=(14, 0, 0), Head=(8, 0, 0), UpperArm=(120, -38, 0), LowerArm=(26, 0, 0), Hand=(-20, 0, 0),
               UpperLeg=(12, 0, 0), LowerLeg=(-18, 0, 0), Foot=(6, 0, 0))
    R.action("windup", [(0.0, P(), (0, 0, 0)), (0.45, wu_mid, (0, -0.15, -0.05)), (1.0, wu_end, (0, -0.25, -0.1))],
             priority="Action")
    grab = P(UpperTorso=(-26, 0, 0), Head=(-4, 0, 0), UpperArm=(70, 0, -10), LowerArm=(26, 0, 0), Hand=(20, 0, 0),
             L_UpperLeg=(34, 0, 0), L_LowerLeg=(-40, 0, 0), L_Foot=(6, 0, 0), R_UpperLeg=(-14, 0, 0), R_LowerLeg=(-8, 0, 0))
    groot = (0, 0.8, -0.18)
    plant_leg(R, grab, groot, "Left", (-0.62, 1.05, 0.4))
    plant_leg(R, grab, groot, "Right", (0.6, -0.04, 0.4))
    R.action("attack", [(0.0, wu_end, (0, -0.25, -0.1)), (0.18, grab, groot), (0.5, dict(grab), groot),
                        (1.0, P(), (0, 0, 0))], markers=[("strike", 0.18)], priority="Action")
    R.action("hit", [(0.0, P(), (0, 0, 0)),
                     (0.1, P(UpperTorso=(10, 0, -8), Head=(14, 0, 12), UpperArm=(-12, 16, 0), LowerArm=(26, 0, 0)), (0, -0.25, 0.02)),
                     (0.5, P(), (0, 0, 0))], priority="Action")
    # death: the knees buckle onto the floor, it sits back on its heels and slumps forward over its belly, hands
    # flat on the floor (contacts by IK; settle() only trims what is left)
    kq = kneel_feet(1, 0, 0)
    k1r = (0, -0.05, -0.9)
    k1 = P(UpperTorso=(4, 0, 6), Head=(-10, 0, 10), UpperArm=(10, 20, 0), LowerArm=(30, 0, 0))
    for sd, sx in (("Left", -1), ("Right", 1)):
        plant_leg(R, k1, k1r, sd, (sx * 0.6, -0.9, 0.85), pole=(sx * 0.6, 3.0, 1.0), foot_q=Euler((math.radians(120), 0, 0)).to_quaternion())
    k2r = (0, 0.05, -1.3)
    k2 = P(LowerTorso=(-16, 0, 4), UpperTorso=(-34, 0, 8), Head=(24, 0, 22))
    k3 = P(LowerTorso=(-20, 0, 6), UpperTorso=(-40, 0, 10), Head=(30, 0, 28))
    for pz, rt in ((k2, k2r), (k3, k2r)):
        for sd, sx in (("Left", -1), ("Right", 1)):
            plant_leg(R, pz, rt, sd, (sx * 0.62, -1.3, 0.3), pole=(sx * 0.6, 3.0, 0.5), foot_q=kq)
            plant_hand(R, pz, rt, sd, (sx * 1.25, 1.55, 0.42), (sx * 4.0, 0.5, 3.0))
    k0r = (0, -0.15, -0.3)
    k0 = P(UpperTorso=(8, 0, 6), Head=(14, 0, 8), UpperArm=(-10, 20, 0), LowerArm=(20, 0, 0))
    k05r = (0, -0.1, -0.6)
    k05 = P(UpperTorso=(6, 0, 6), Head=(0, 0, 10), UpperArm=(0, 20, 0), LowerArm=(26, 0, 0))
    for sd, sx in (("Left", -1), ("Right", 1)):
        plant_leg(R, k0, k0r, sd, (sx * 0.6, -0.04, 0.4))
        plant_leg(R, k05, k05r, sd, (sx * 0.6, -0.3, 0.5), foot_q=Euler((math.radians(40), 0, 0)).to_quaternion())
    R.action("death", [(0.0, P(), (0, 0, 0)), (0.3, k0, k0r), (0.5, k05, k05r),
                       (0.75, k1, k1r), (1.2, k2, k2r), (1.6, k3, k2r)],
             priority="Action")


# =====================================================================================================  OSSUARY CRAWLER
def crawler_mats():
    return dict(
        bone=pbr("c_bone", (0.2, 0.19, 0.16), (0.3, 0.28, 0.23), rough=(0.3, 0.6), scale=6, bump=0.4, bump_scale=55,
                 c3=(0.09, 0.1, 0.085), mottle=3.0),
        dark=pbr("c_dark", (0.11, 0.1, 0.085), (0.17, 0.155, 0.125), rough=(0.3, 0.55), scale=9, bump=0.35, bump_scale=60,
                 c3=(0.05, 0.06, 0.05), mottle=4),
        sinew=pbr("c_sinew", (0.09, 0.07, 0.065), (0.15, 0.11, 0.1), rough=(0.25, 0.4), scale=20, bump=0.2, bump_scale=80),
        weed=pbr("c_weed", (0.05, 0.075, 0.045), (0.1, 0.13, 0.07), rough=(0.25, 0.45), scale=14, bump=0.2, bump_scale=60),
        tooth=pbr("c_tooth", (0.33, 0.3, 0.24), (0.2, 0.18, 0.14), rough=(0.35, 0.5), scale=20, bump=0.1),
    )


def vert_chain(m, pts, r, spine_up=0.22, proc=True, ribs=None):
    """fused vertebrae along pts: bodies, spinous processes and transverse processes; ribs = (len, every)."""
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, len(pts) - 1)]
        d = (b - a).normalized()
        m.ellip(p, (r * 1.1, r * 0.9, r * 0.8), rot=K.look_quat(d, V((0, 0, 1))))
        if proc:
            up = (V((0, 0, 1)) - d * d.z).normalized()
            m.capsule(p, p + up * spine_up - d * spine_up * 0.4, r * 0.3)
            side = d.cross(up).normalized()
            for s in (-1, 1):
                m.capsule(p, p + side * s * r * 1.6 + up * r * 0.2, r * 0.25)


def crawler(R):
    """a low, many-jointed thing of fused bones that skitters on four splayed limbs: a spine of fused vertebrae with
    rib-spikes along the back, a body of two fused rib cages, a long skull welded from a horse-like muzzle and human
    crania with a hinged jaw of mismatched teeth, limbs of human long bones ending in splayed finger-claws, and a
    tail of vertebrae.  Wet, silt-stained, weed caught in the ribs.  ~3 studs tall, 7 long (snout to tail tip)."""
    M = crawler_mats()
    rr = random.Random(31)
    piv = dict(root=(0, -0.95, 1.55), waist=(0, -0.35, 1.65), neck=(0, 1.15, 1.85), jaw=(0, 1.55, 1.82),
               shL=(-0.62, 0.75, 1.55), elL=(-1.45, 1.25, 2.1), wrL=(-1.75, 1.75, 0.32),
               hipL=(-0.55, -1.25, 1.45), knL=(-1.35, -1.0, 2.05), anL=(-1.7, -1.55, 0.3),
               t1=(0, -1.65, 1.5), t2=(0, -2.25, 1.32), t3=(0, -2.8, 1.05), t4=(0, -3.2, 0.78))
    # ------------------------------------------------ UpperTorso: two fused rib cages, the front spine, rib spikes
    m = K.Meta("cage", res=0.016)
    spine = bez([(0, -0.4, 1.7), (0, 0.2, 1.95), (0, 0.8, 1.95), (0, 1.2, 1.85)], 10)
    vert_chain(m, spine, 0.11, spine_up=0.3)
    for c, (ln, w) in enumerate(((-0.15, 0.75), (0.55, 0.65))):        # two cages, the front one smaller
        for i in range(5):
            y = ln + (i - 2) * 0.13
            for sx in (-1, 1):
                pts = []
                for j in range(8):
                    a = math.pi * j / 7 * 0.95
                    pts.append(V((sx * math.sin(a) * w * (1 - 0.1 * abs(i - 2)) * 1.05, y + 0.05 * math.sin(a),
                                  1.9 - (1 - math.cos(a)) * 0.52 + 0.02 * rr.uniform(-1, 1))))
                m.chain(pts, [0.035] * 7 + [0.028])
        m.capsule((0, ln - 0.3, 0.92), (0, ln + 0.3, 0.92), 0.05)                     # sternum
    for k in range(7):                                                                # rib-spikes up the back
        y = -0.35 + k * 0.24
        h = 0.55 + 0.35 * math.sin(k / 6 * math.pi)
        for sx in (-1, 1):
            if (k + (sx > 0)) % 2:
                continue
            b = V((sx * 0.12, y, 1.95)); t = b + V((sx * 0.25, -0.18, h))
            m.chain([b, b.lerp(t, 0.5) + V((sx * 0.05, 0, 0)), t], [0.05, 0.035, 0.012])
    for sx in (-1, 1):                                                                # shoulder girdle: a scapula fused on
        m.ellip(V(piv["shL"]) * V((-sx, 1, 1)) + V((sx * 0.05, -0.05, 0.18)), (0.1, 0.3, 0.22), rot=(0.3, 0, sx * 0.4))
        m.ball(V(mx(piv["shL"]) if sx > 0 else piv["shL"]), 0.11)
    R.add("UpperTorso", m.mesh(3000, mat=M["bone"], seed=31, detail=((0.003, 30.0), (0.007, 9.0))))
    R.add("UpperTorso", strip("rweed", (0.55, 0.2, 1.6), (0.3, 0.1, -1), 0.8, 0.09, 33, M["weed"], twist=1.5))
    R.add("UpperTorso", strip("rweed2", (-0.6, -0.25, 1.55), (-0.3, -0.2, -1), 0.65, 0.08, 34, M["weed"], twist=-1.2))
    sin = []                                                                           # dried sinew binding the fused cages
    for k in range(4):
        y = -0.2 + k * 0.28
        sin.append(K.tube("sin", [V((math.sin(a) * 0.62, y + 0.03 * math.sin(a * 3), 1.4 + math.cos(a) * 0.5)) for a in
                                 [-2.2 + 4.4 * i / 12 for i in range(13)]], [0.022] * 13, segs=5))
    o = K.join(sin, "sinew"); K.assign(o, M["sinew"]); R.add("UpperTorso", o)
    # ------------------------------------------------ LowerTorso: two fused pelvises + the lumbar spine
    m = K.Meta("pelvis", res=0.016)
    vert_chain(m, bez([(0, -1.6, 1.52), (0, -1.15, 1.62), (0, -0.55, 1.7)], 6), 0.11, spine_up=0.24)
    for c, y0 in enumerate((-1.2, -0.85)):
        for sx in (-1, 1):
            m.ellip((sx * 0.3, y0, 1.6), (0.24, 0.08, 0.2), rot=(0.3, sx * 0.4, sx * -0.3))
            m.ball((sx * 0.45, y0 - 0.05, 1.42), 0.1)
    m.ellip((0, -1.4, 1.5), (0.15, 0.2, 0.1))
    R.add("LowerTorso", m.mesh(1700, mat=M["bone"], seed=32, detail=((0.003, 30.0), (0.007, 9.0))))
    # ------------------------------------------------ Head: a long fused skull: muzzle + crania, empty sockets
    hb = V(piv["neck"])
    m = K.Meta("skull", res=0.012)
    m.ellip(hb + V((0, 0.35, 0.18)), (0.3, 0.38, 0.28))                              # main cranium
    m.ellip(hb + V((0.2, 0.15, 0.32)), (0.2, 0.22, 0.2), rot=(0, 0.3, 0.4))          # a second cranium fused on, cocked
    m.ellip(hb + V((0, 1.1, 0.02)), (0.17, 0.68, 0.13), rot=(-0.12, 0, 0))            # long muzzle
    m.capsule(hb + V((-0.16, 0.55, 0.26)), hb + V((0.16, 0.55, 0.26)), 0.06)         # brow
    for sx in (-1, 1):
        m.ball(hb + V((sx * 0.17, 0.62, 0.14)), 0.1, neg=True)                       # sockets
        m.ball(hb + V((sx * 0.22, 0.48, 0.05)), 0.07)                                # cheekbones
        m.capsule(hb + V((sx * 0.22, 0.48, 0.05)), hb + V((sx * 0.15, 1.2, -0.02)), 0.045)   # maxilla ridges
    m.ball(hb + V((0.24, 0.12, 0.42)), 0.06, neg=True)                               # the second skull's socket
    m.ellip(hb + V((0, 1.35, 0.05)), (0.05, 0.1, 0.04), neg=True)                    # nasal
    for k in range(3):
        m.ellip(hb + V((0, 0.02 - k * 0.14, -0.02 - k * 0.03)), (0.09, 0.07, 0.08))  # neck vertebrae
    R.add("Head", m.mesh(1900, mat=M["bone"], seed=33, detail=((0.003, 30.0), (0.006, 9.0))))
    teeth = []
    for k in range(14):                                                               # upper teeth: mismatched, long at the front
        s = k / 13
        y = lerp(0.55, 1.62, s)
        for sx in (-1, 1):
            if rr.random() < 0.15:
                continue
            L = lerp(0.07, 0.16, s) * rr.uniform(0.6, 1.2)
            x = sx * lerp(0.15, 0.08, s)
            teeth.append(K.cone("tu", hb + V((x, y, -0.06)), hb + V((x * 1.05, y + 0.02, -0.06 - L)), 0.028, 0.004, segs=5, rings=2))
    o = K.join(teeth, "teeth"); K.assign(o, M["tooth"]); R.add("Head", o)
    # ------------------------------------------------ Jaw: a hinged mandible of teeth (its own part, for the bite)
    jb = V(piv["jaw"])
    m = K.Meta("mandible", res=0.012)
    for sx in (-1, 1):
        m.chain([hb + V((sx * 0.24, 0.35, -0.05)), hb + V((sx * 0.2, 0.6, -0.2)), hb + V((sx * 0.12, 1.1, -0.17)),
                 hb + V((sx * 0.05, 1.58, -0.13))], [0.06, 0.065, 0.05, 0.045])
    m.ball(hb + V((0, 1.6, -0.13)), 0.06)
    R.add("Jaw", m.mesh(650, mat=M["bone"], seed=34, detail=((0.003, 30.0),)))
    lt = []
    for k in range(11):
        s = k / 10
        y = lerp(0.65, 1.55, s)
        for sx in (-1, 1):
            if rr.random() < 0.2:
                continue
            L = lerp(0.06, 0.13, s) * rr.uniform(0.6, 1.2)
            x = sx * lerp(0.18, 0.07, s)
            z = lerp(-0.17, -0.1, s)
            lt.append(K.cone("tl", hb + V((x, y, z)), hb + V((x, y + 0.02, z + L)), 0.025, 0.004, segs=5, rings=2))
    o = K.join(lt, "lteeth"); K.assign(o, M["tooth"]); R.add("Jaw", o)
    # ------------------------------------------------ limbs: human long bones, splayed, finger-claw feet
    for side, sx in (("Left", -1), ("Right", 1)):
        P = sided(piv, sx)
        for up_, lo_, en_, U, L_, F, seed in (("shL", "elL", "wrL", "UpperArm", "LowerArm", "Hand", 40),
                                              ("hipL", "knL", "anL", "UpperLeg", "LowerLeg", "Foot", 50)):
            a, b, c = P(up_), P(lo_), P(en_)
            m = K.Meta("ub", res=0.012)
            m.ball(a, 0.1)
            long_bone(m, a, b, 0.08, 0.1, twin=(b - a).cross(V((0, 0, 1))))
            m.capsule(a.lerp(b, 0.15) + V((0, 0, 0.06)), a.lerp(b, 0.7) + V((0, 0, 0.05)), 0.035)   # a fused second bone
            R.add(side + U, m.mesh(600, mat=M["bone"], seed=seed + sx, detail=((0.003, 30.0),)))
            m = K.Meta("lb", res=0.012)
            m.ball(b, 0.09)
            m.capsule(b, c, 0.07)
            m.capsule(b + V((0.04 * sx, 0.05, -0.03)), c + V((0.03 * sx, 0.04, 0.05)), 0.035)          # paired bone
            m.ball(c, 0.07)
            for k in range(3):                                                         # knobbed growths along the shaft
                m.ball(b.lerp(c, 0.25 + 0.22 * k) + V((sx * 0.04, -0.03, 0)), 0.05)
            R.add(side + L_, m.mesh(600, mat=M["bone"], seed=seed + 2 + sx, detail=((0.003, 30.0),)))
            # foot: four splayed bone fingers on the ground with hooked claws
            m = K.Meta("ft", res=0.01)
            m.ellip(c + V((0, 0, -0.1)), (0.1, 0.12, 0.08))
            cl = []
            fwd = V((sx * 0.4, 1.0 if F == "Hand" else 0.7, 0)).normalized()
            for f in range(4):
                ang = (f - 1.5) * 0.45
                d = Matrix.Rotation(ang, 3, "Z") @ fwd
                base = c + V((0, 0, -0.14)) + d * 0.06
                tip, td = finger(m, base, d + V((0, 0, -0.35)), V((0, 0, -1)), [0.2, 0.16, 0.1], [0.04, 0.036, 0.03, 0.025],
                                 bend=(-14, 8, 22))
                cl.append(claw(tip, td, V((0, 0, -1)), 0.1, 0.026))
            R.add(side + F, m.mesh(560, mat=M["bone"], seed=seed + 4 + sx, detail=((0.002, 40.0),)))
            o = K.join(cl, "claws"); K.assign(o, M["dark"]); R.add(side + F, o)
    # ------------------------------------------------ tail: four segments of vertebrae, getting thinner, a barb at the tip
    tails = [piv["t1"], piv["t2"], piv["t3"], piv["t4"], (0, -3.55, 0.42)]
    for i in range(4):
        m = K.Meta(f"tail{i}", res=0.012)
        a, b = V(tails[i]), V(tails[i + 1])
        n = 4 if i < 3 else 5
        pts = [a.lerp(b, k / n) for k in range(n + 1)][:-1] if i < 3 else [a.lerp(b, k / n) for k in range(n + 1)]
        vert_chain(m, pts, 0.1 - i * 0.018, spine_up=0.18 - i * 0.03)
        if i == 3:
            m.chain([b, b + V((0, -0.2, -0.05)), b + V((0, -0.32, 0.08))], [0.05, 0.03, 0.01])
        R.add(f"Tail{i + 1}", m.mesh(560 if i < 3 else 520, mat=M["dark"] if i == 3 else M["bone"], seed=60 + i,
                                     detail=((0.003, 30.0),)))
    # ------------------------------------------------ rig
    R.define("LowerTorso", "HumanoidRootPart", "Root", piv["root"])
    R.define("UpperTorso", "LowerTorso", "Waist", piv["waist"])
    R.define("Head", "UpperTorso", "Neck", piv["neck"])
    R.define("Jaw", "Head", "JawHinge", (0, piv["neck"][1] + 0.35, piv["neck"][2] - 0.05))
    for side, sx in (("Left", -1), ("Right", 1)):
        P = (lambda k: piv[k]) if sx < 0 else (lambda k: mx(piv[k]))
        R.define(side + "UpperArm", "UpperTorso", side + "Shoulder", P("shL"))
        R.define(side + "LowerArm", side + "UpperArm", side + "Elbow", P("elL"))
        R.define(side + "Hand", side + "LowerArm", side + "Wrist", P("wrL"))
        R.define(side + "UpperLeg", "LowerTorso", side + "Hip", P("hipL"))
        R.define(side + "LowerLeg", side + "UpperLeg", side + "Knee", P("knL"))
        R.define(side + "Foot", side + "LowerLeg", side + "Ankle", P("anL"))
    R.define("Tail1", "LowerTorso", "Tail1", piv["t1"])
    R.define("Tail2", "Tail1", "Tail2", piv["t2"])
    R.define("Tail3", "Tail2", "Tail3", piv["t3"])
    R.define("Tail4", "Tail3", "Tail4", piv["t4"])


def crawler_anims(R):
    """fast and twitchy.  windup 0.5 s (it rocks back on its hind legs, head up, jaw gaping), attack strikes at
    0.12 s (a lunge of ~2.4 studs, the jaw snapping shut), walk = a skitter at WalkSpeed ~18 (0.42 s cycle).
    Signs: Head +X lifts the snout, Jaw -X opens it; a leg's +Z swings its foot forward (left side)."""
    def tail(t, amp=8, base=0.0):
        return {f"Tail{i + 1}": (base * (1 if i == 0 else 0.5), 0, amp * math.sin(t * TAU / 2.0 + i * 0.8)) for i in range(4)}
    def P(t=0.0, amp=8, tb=0.0, **kw):
        d = tail(t, amp, tb); d.update(LR(**kw)); return d
    REST_FEET = {"LeftHand": (-1.75, 1.75, 0.32), "RightHand": (1.75, 1.75, 0.32),
                 "LeftFoot": (-1.7, -1.55, 0.3), "RightFoot": (1.7, -1.55, 0.3)}
    def plant4(pz, root, dy_front=0.0, dy_hind=0.0, spread=0.0, lift=0.0):
        _noanim(R)
        for sd, sx in (("Left", -1), ("Right", 1)):
            for up_, lo_, en_, dy in (("UpperArm", "LowerArm", "Hand", dy_front), ("UpperLeg", "LowerLeg", "Foot", dy_hind)):
                t = V(REST_FEET[sd + en_]) + V((sx * spread, dy, lift))
                R.ik2(pz, sd + up_, sd + lo_, sd + en_, t, t + V((sx * 1.2, 0, 2.5)), root)
                pz[sd + en_] = R.world_rot_eul(sd + en_, pz, Quaternion())
        return pz
    R.action("idle", [(t, plant4(P(t, Head=(2 + 3 * math.sin(t * math.pi), 0, 6 * math.sin(t * math.pi * 0.5)),
                           Jaw=(-4 - 6 * max(0, math.sin(t * math.pi * 1.5)), 0, 0),
                           UpperTorso=(1.5 * math.sin(t * math.pi), 0, 0)), (0, 0, 0.03 * math.sin(t * math.pi))),
                       (0, 0, 0.03 * math.sin(t * math.pi))) for t in (0.0, 0.5, 1.0, 1.5, 2.0)],
             loop=True, priority="Idle")
    T = 0.42
    def step(ph):
        """diagonal pairs: left front + right hind together."""
        def lim(p):
            sw = 22 * math.cos(p * TAU)                  # swing about Z (forward / back)
            lift = max(0.0, math.sin(p * TAU)) * 26     # raise the elbow / knee on the swing
            return (lift * 0.6, 0, sw), (-lift * 0.7, 0, 0)
        a = lim(ph % 1); b = lim((ph + 0.5) % 1)
        def mir(t2):
            return tuple((r[0], -r[1], -r[2]) for r in t2)
        bm, am = mir(b), mir(a)
        pose = dict(LeftUpperArm=a[0], LeftLowerArm=a[1], RightUpperArm=bm[0], RightLowerArm=bm[1],
                    LeftUpperLeg=b[0], LeftLowerLeg=b[1], RightUpperLeg=am[0], RightLowerLeg=am[1],
                    UpperTorso=(0, 0, 6 * math.cos(ph * TAU)), LowerTorso=(0, 0, -5 * math.cos(ph * TAU)),
                    Head=(4, 0, -5 * math.cos(ph * TAU)), Jaw=(-8, 0, 0))
        pose.update(tail(ph * 4.0, amp=14))
        return pose, (0, 0, 0.06 * abs(math.sin(ph * TAU * 2)))
    R.action("walk", [(T * k / 8, *step(k / 8)) for k in range(9)], loop=True, priority="Movement")
    wu = P(0.5, amp=20, tb=-14, UpperTorso=(12, 0, 0), Head=(26, 0, 0), Jaw=(-40, 0, 0), UpperArm=(26, 0, -12), LowerArm=(-26, 0, 0),
           UpperLeg=(-12, 0, 12), LowerLeg=(22, 0, 0))
    R.action("windup", [(0.0, P(0), (0, 0, 0)),
                        (0.3, P(0.3, amp=14, tb=-8, UpperTorso=(8, 0, 0), Head=(16, 0, 0), Jaw=(-26, 0, 0), UpperArm=(16, 0, -8),
                                LowerArm=(-16, 0, 0), UpperLeg=(-8, 0, 8), LowerLeg=(14, 0, 0)), (0, -0.25, 0.1)),
                        (0.5, wu, (0, -0.45, 0.18))], priority="Action")
    bite = plant4(P(0.0, amp=4, tb=-12, UpperTorso=(-8, 0, 0), Head=(-6, 0, 0), Jaw=(-2, 0, 0)), (0, 2.4, 0.05), dy_front=3.0, dy_hind=1.9)
    R.action("attack", [(0.0, wu, (0, -0.45, 0.18)), (0.06, plant4(P(0, amp=8, tb=-6, UpperTorso=(0, 0, 0), Head=(6, 0, 0), Jaw=(-44, 0, 0)),
                                                                  (0, 1.2, 0.3), dy_front=1.8, dy_hind=0.5, lift=0.25), (0, 1.2, 0.3)),
                        (0.12, bite, (0, 2.4, 0.05)), (0.3, bite, (0, 2.3, 0.02)), (0.6, P(0.6), (0, 0, 0))],
             markers=[("strike", 0.12)], priority="Action")
    R.action("hit", [(0.0, P(0), (0, 0, 0)),
                     (0.07, P(0.07, amp=18, UpperTorso=(10, 0, 12), Head=(20, 0, 18), Jaw=(-24, 0, 0), UpperArm=(20, 0, 10)), (0, -0.4, 0.12)),
                     (0.35, P(0.35), (0, 0, 0))], priority="Action")
    # death: a spasm, then the legs splay out flat and it drops onto its ribs; head and tail sag (settled: > y 0)
    def splay(t, amp, tb, root, **kw):
        pz = P(t, amp=amp, tb=tb, **kw)
        return plant4(pz, root, dy_front=0.25, dy_hind=-0.2, spread=0.45)
    r2 = (0, 0.0, -0.5); r3 = (0, 0.0, -0.75)
    R.action("death", [(0.0, P(0), (0, 0, 0)),
                       (0.2, P(0.2, amp=20, UpperTorso=(8, 0, 10), Head=(30, 0, 14), Jaw=(-40, 0, 0), UpperArm=(20, 0, 10)), (0, -0.2, 0.15)),
                       (0.6, splay(0.6, 6, -10, r2, UpperTorso=(-4, 0, -6), Head=(-6, 0, -18), Jaw=(-20, 0, 0)), r2),
                       (1.0, splay(0.0, 0, -14, r3, UpperTorso=(-4, 0, -8), Head=(-10, 0, -24), Jaw=(-26, 0, 0)), r3),
                       (1.4, splay(0.0, 0, -14, r3, UpperTorso=(-4, 0, -8), Head=(-10, 0, -24), Jaw=(-22, 0, 0)), r3)],
             priority="Action")


# =====================================================================================================  BELLWARDEN
BELL_EYE = (0.36, 0.26, 0.8)
BELL_METAL = {"b_iron": 0.75, "b_bronze": 0.8, "b_chain": 0.8, "b_clapper": 0.3}


def bell_mats():
    return dict(
        iron=pbr("b_iron", (0.1, 0.1, 0.1), (0.17, 0.165, 0.16), rough=(0.4, 0.65), scale=7, bump=0.35, bump_scale=40,
                 c3=(0.14, 0.07, 0.035), mottle=4),
        clapper=pbr("b_clapper", (0.04, 0.038, 0.037), (0.075, 0.068, 0.062), rough=(0.6, 0.9), scale=9, bump=0.6,
                    bump_scale=45, c3=(0.1, 0.05, 0.028), mottle=5),          # the clapper: dark forged iron, rust bloom
        bronze=pbr("b_bronze", (0.12, 0.16, 0.13), (0.2, 0.15, 0.08), rough=(0.35, 0.6), scale=6, bump=0.3, bump_scale=35,
                   c3=(0.08, 0.17, 0.15), mottle=3),                     # the clapper: old bell bronze, verdigris
        chain=pbr("b_chain", (0.09, 0.085, 0.08), (0.15, 0.12, 0.1), rough=(0.45, 0.7), scale=20, bump=0.3, bump_scale=60,
                  c3=(0.15, 0.07, 0.03), mottle=6),
        cloth=pbr("b_cloth", (0.04, 0.042, 0.05), (0.075, 0.075, 0.085), rough=(0.6, 0.85), scale=7, bump=0.45, bump_scale=90,
                  c3=(0.02, 0.03, 0.025), mottle=4),
        leather=pbr("b_leather", (0.05, 0.035, 0.027), (0.085, 0.062, 0.045), rough=(0.45, 0.7), scale=12, bump=0.25,
                    bump_scale=70, c3=(0.03, 0.025, 0.02), mottle=6),
        flesh=pbr("b_flesh", (0.16, 0.16, 0.16), (0.23, 0.22, 0.21), rough=(0.3, 0.5), scale=5, bump=0.3, bump_scale=55,
                  c3=(0.08, 0.075, 0.09), mottle=3),
        wood=pbr("b_wood", (0.06, 0.04, 0.025), (0.1, 0.07, 0.04), rough=(0.45, 0.65), scale=40, bump=0.15),
        weed=pbr("b_weed", (0.05, 0.075, 0.045), (0.1, 0.13, 0.07), rough=(0.25, 0.45), scale=14, bump=0.2, bump_scale=60),
    )


def plate(name, fn, nu, nv, th, mat, seed=0, amp=0.012, closed=False):
    o = K.grid_surface(name, fn, nu, nv, thick=th, closed_u=closed)
    if amp:
        K.displace_noise(o, amp, 3.0, seed)
    K.assign(o, mat)
    return o


def ring_link(c, axis, r, t, mat=None, segs=10):
    """one chain link: an elongated torus at c, its long axis along `axis`."""
    axis = V(axis).normalized()
    side = axis.cross(V((0, 0, 1)) if abs(axis.z) < 0.9 else V((1, 0, 0))).normalized()
    pts = []
    for i in range(segs + 1):
        a = i / segs * TAU
        pts.append(V(c) + axis * math.cos(a) * r * 1.5 + side * math.sin(a) * r)
    return K.tube("link", pts, [t] * (segs + 1), segs=5, cap_start=False, cap_end=False)


def bellwarden(R):
    """The Bellwarden: a huge armoured revenant, the dead keeper of the ossuary's bell.  A great helm cast like a
    small bell (flared skirt, a cross-shaped slit with a faint cold light deep inside), massive layered pauldrons,
    a dented barrel breastplate streaked with rust, faulds over a long hauberk of mail, a drowned tabard and a heavy
    torn mantle hanging to the heels, gauntlets and sabatons.  It swings the bell's broken clapper (old bronze, a
    shard of the crown still on it) on a chain from an iron-bound haft.  ~10 studs."""
    M = bell_mats()
    R.mats = M
    rr = random.Random(77)
    piv = dict(root=(0, 0, 4.7), waist=(0, 0.0, 5.3), neck=(0, 0.12, 8.45),
               shL=(-1.55, 0.0, 8.0), elL=(-1.85, 0.12, 6.3), wrL=(-1.9, 0.42, 4.75),
               hipL=(-0.72, 0.0, 4.55), knL=(-0.8, 0.22, 2.45), anL=(-0.8, -0.04, 0.6))
    R.piv = piv
    # ------------------------------------------------ UpperTorso: the body under it (rarely seen), breastplate, backplate
    m = K.Meta("torso", res=0.04)
    m.ellip((0, 0.05, 7.1), (1.25, 0.85, 1.3))
    m.ellip((0, 0.0, 5.75), (0.95, 0.7, 0.7))
    for sx in (-1, 1):
        m.ball((sx * 1.35, 0, 7.95), 0.5)
    R.add("UpperTorso", m.mesh(1000, mat=M["cloth"], seed=70, detail=((0.01, 10.0),)))
    def breast(u, v):                                  # barrel breastplate, front half, with a keel ridge
        a = lerp(-1.75, 1.75, u)
        z = lerp(5.45, 8.25, v)
        bul = math.sin(v * math.pi) ** 0.6
        r = (0.92 + 0.3 * bul) * lerp(0.86, 1.12, v)
        keel = 0.12 * max(0, math.cos(a * 2.2)) * bul
        return V((math.sin(a) * r * 1.02, 0.08 + math.cos(a) * (r * 0.82 + keel), z))
    o = plate("breast", breast, 16, 10, 0.06, M["iron"], 71, 0.016)
    for (dc, rad, dep) in (((0.5, 1.0, 7.3), 0.22, 0.07), ((-0.3, 1.05, 6.3), 0.16, 0.05), ((0.1, 1.15, 6.9), 0.1, 0.03)):
        K.deform(o, lambda co, n, dc=V(dc), rad=rad, dep=dep: co + n * (-dep * max(0.0, 1 - (co - dc).length / rad) ** 1.5))
    R.add("UpperTorso", o)
    def back(u, v):
        a = lerp(1.6, TAU - 1.6, u)
        z = lerp(5.5, 8.3, v)
        r = (1.0 + 0.2 * math.sin(v * math.pi) ** 0.6) * lerp(0.88, 1.12, v)
        return V((math.sin(a) * r, math.cos(a) * r * 0.82, z))
    R.add("UpperTorso", plate("back", back, 12, 8, 0.05, M["iron"], 72, 0.014))
    gor = []                                            # gorget: three stacked rings round the neck
    for k in range(3):
        z = 8.25 + k * 0.17
        r = 0.72 - k * 0.1
        gor.append(K.tube("gor", [V((math.sin(a) * r, 0.1 + math.cos(a) * r * 0.9, z + 0.04 * math.cos(a))) for a in
                                  [i / 24 * TAU for i in range(25)]], [(0.1, 0.035)] * 25, segs=4, cap_start=False, cap_end=False))
    o = K.join(gor, "gorget"); K.assign(o, M["iron"]); R.add("UpperTorso", o)
    rv = []                                             # rivets along the breastplate edge
    for k in range(13):
        a = lerp(-1.6, 1.6, k / 12)
        rv.append(K.ellipsoid("rv", (math.sin(a) * 1.04, 0.08 + math.cos(a) * 0.86, 8.12), 0.04, segs=6, rings=4))
    o = K.join(rv, "rivets"); K.assign(o, M["iron"]); R.add("UpperTorso", o)
    # the heavy mantle from the shoulders down to the heels, torn, drenched
    hem = [rr.uniform(0.8, 1.0) for _ in range(19)]
    for j in range(2, 18, 4):
        hem[j] *= 0.72
    def mantle(u, v):
        a = lerp(math.pi * 0.42, math.pi * 1.58, u)
        L = lerp(hem[min(int(u * 18), 18)], hem[min(int(u * 18) + 1, 18)], (u * 18) % 1) * 5.7
        z = 8.35 - v * L
        r = 1.22 + 0.55 * v ** 0.8 + 0.06 * noise.noise(V((u * 6, v * 4, 3)))
        fold = 0.07 * math.sin(u * 30) * (0.3 + v)
        return V((math.sin(a) * (r + fold) * 1.08, -0.08 + math.cos(a) * (r + fold) * 0.78, max(z, 2.3)))
    o = K.grid_surface("mantle", mantle, 26, 14, thick=0.04); K.displace_noise(o, 0.03, 3, 73); K.assign(o, M["cloth"])
    R.add("UpperTorso", o)
    for k in range(4):
        a = math.pi + (k - 1.5) * 0.5
        R.add("UpperTorso", strip("mweed", (math.sin(a) * 1.5, -0.1 + math.cos(a) * 1.05, 6.6 - k * 0.5), (0, -0.2, -1), 1.0 + 0.25 * k,
                                  0.12, 74 + k, M["weed"], twist=1.3))
    # ------------------------------------------------ LowerTorso: faulds, hauberk skirt, tabard, belt
    def faulds(u, v, k=0):
        a = lerp(-2.0, 2.0, u)
        z = 5.45 - k * 0.33 - v * 0.42
        r = 1.08 + k * 0.08 + v * 0.1
        return V((math.sin(a) * r * 1.02, 0.05 + math.cos(a) * r * 0.85, z))
    for k in range(3):
        R.add("LowerTorso", plate("fauld", lambda u, v, k=k: faulds(u, v, k), 14, 2, 0.04, M["iron"], 80 + k, 0.01))
    mail_hem = [rr.uniform(0.85, 1.0) for _ in range(25)]
    def hauberk(u, v):
        a = u * TAU
        L = lerp(mail_hem[min(int(u * 24), 24)], mail_hem[min(int(u * 24) + 1, 24)], (u * 24) % 1) * 2.0
        z = 4.9 - v * L
        r = 1.05 + 0.3 * v
        return V((math.sin(a) * r * 1.02, 0.02 + math.cos(a) * r * 0.85, z))
    o = K.grid_surface("hauberk", hauberk, 32, 6, closed_u=True, thick=0.035)
    K.displace_noise(o, 0.02, 4, 85); K.assign(o, M["chain"]); R.add("LowerTorso", o)
    def tabard(u, v, front=1):
        w = lerp(-0.55, 0.55, u)
        L = 2.8 - 0.5 * abs(math.sin(u * 7 + front)) - (0.4 if 0.55 < u < 0.7 else 0)
        z = 5.1 - v * L
        y = front * (0.98 + 0.4 * v)
        return V((w * (1 + 0.15 * v), y + 0.06 * math.sin(u * 11) * v, z))
    for front in (1, -1):
        o = K.grid_surface("tabard", lambda u, v, f=front: tabard(u, v, f), 6, 10, thick=0.03)
        K.displace_noise(o, 0.035, 3, 86 + front); K.assign(o, M["cloth"]); R.add("LowerTorso", o)
    belt = [V((math.sin(a) * 1.12, 0.03 + math.cos(a) * 0.93, 5.25)) for a in [i / 28 * TAU for i in range(29)]]
    o = K.tube("belt", belt, [(0.13, 0.04)] * 29, segs=4, cap_start=False, cap_end=False); K.assign(o, M["leather"]); R.add("LowerTorso", o)
    o = K.ellipsoid("buckle", (0, 1.0, 5.25), (0.2, 0.06, 0.16), segs=8, rings=5); K.assign(o, M["iron"]); R.add("LowerTorso", o)
    m = K.Meta("hips", res=0.04)
    m.ellip((0, 0, 4.8), (0.95, 0.7, 0.6))
    R.add("LowerTorso", m.mesh(500, mat=M["cloth"], seed=87, detail=((0.01, 10.0),)))
    # ------------------------------------------------ Head: the bell helm, cross slit, the dead face deep inside
    hc = V((0, 0.18, 9.2))
    zt = hc.z + 0.9
    def helm(u, v):
        """a bell cast as a helm: rounded crown, a waist, a flaring mouth with a thick lip."""
        a = u * TAU
        if v < 0.18:
            ph = v / 0.18
            r = 0.46 * math.sin(ph * math.pi / 2)
            z = zt - 0.16 * (1 - math.cos(ph * math.pi / 2))
        else:
            w = (v - 0.18) / 0.82
            r = 0.46 + 0.04 * math.sin(w * math.pi * 0.8) + 0.42 * w ** 3 + (0.07 * (w - 0.9) / 0.1 if w > 0.9 else 0)
            z = zt - 0.16 - w * 1.36
        return V((math.sin(a) * r, hc.y + math.cos(a) * r * 1.02, z))
    o = K.grid_surface("helm", helm, 32, 16, closed_u=True, thick=0.05)
    # the cross slit: push the face in along the slit so it reads as a dark recess (the eyes sit behind it)
    def slit(co, n):
        if co.y > hc.y + 0.2:
            ax = abs(co.x); dz = co.z - (hc.z + 0.18)
            if (ax < 0.36 and abs(dz) < 0.055) or (ax < 0.05 and -0.55 < dz < 0.22):
                return co - V((0, 0.12, 0))
        return co
    K.deform(o, slit)
    K.displace_noise(o, 0.01, 6, 90); K.assign(o, M["iron"]); R.add("Head", o)
    bands = []
    for z, r in ((zt - 0.17, 0.475), (zt - 1.5, 0.99), (zt - 1.1, 0.67)):
        bands.append(K.tube("hb", [V((math.sin(a) * r, hc.y + math.cos(a) * r * 1.02, z)) for a in [i / 32 * TAU for i in range(33)]],
                            [(0.04, 0.05)] * 33, segs=4, cap_start=False, cap_end=False))
    ring = K.tube("crownring", [hc + V((0, math.cos(a) * 0.12, 0.98 + math.sin(a) * 0.12)) for a in [i / 16 * TAU for i in range(17)]],
                  [0.04] * 17, segs=6, cap_start=False, cap_end=False)               # the hanging loop on the crown
    o = K.join(bands + [ring], "helmbands"); K.assign(o, M["iron"]); R.add("Head", o)
    m = K.Meta("face", res=0.02)                       # the dead face inside, mostly shadowed
    m.ellip(hc + V((0, 0.05, 0.1)), (0.4, 0.42, 0.5))
    R.add("Head", m.mesh(400, mat=M["flesh"], seed=91, detail=((0.006, 20.0),)))
    eo = K.join([K.ellipsoid("eyeL", hc + V((-0.17, 0.42, 0.18)), (0.06, 0.025, 0.035), segs=8, rings=5),
                 K.ellipsoid("eyeR", hc + V((0.17, 0.42, 0.18)), (0.06, 0.025, 0.035), segs=8, rings=5)], "Eyes")
    glow = glow_material("Bellwarden_Glow", BELL_EYE, 1.2)
    K.assign(eo, glow)
    R.eye_obj = eo
    # ------------------------------------------------ arms: pauldrons, rerebrace, couter, vambrace, gauntlets
    for side, sx in (("Left", -1), ("Right", 1)):
        P = sided(piv, sx)
        sh, el, wr = P("shL"), P("elL"), P("wrL")
        d1 = (el - sh).normalized(); d2 = (wr - el).normalized()
        m = K.Meta("uarm", res=0.035)
        limb(m, sh, el, 0.42, 0.36)
        R.add(side + "UpperArm", m.mesh(500, mat=M["cloth"], seed=100 + sx, detail=((0.01, 10.0),)))
        pc = sh + V((sx * 0.05, 0.0, 0.1))
        for k in range(4):                              # great pauldron: four overlapping spherical lames
            def paul(u, v, k=k):
                a = lerp(-0.25 + 0.38 * k, 0.33 + 0.38 * k, v)
                b = lerp(-1.0, 1.0, u)
                r = 0.8 + 0.045 * k
                return pc + V((sx * math.sin(a) * math.cos(b) * r, math.sin(b) * r * 0.95, math.cos(a) * math.cos(b) * r))
            R.add(side + "UpperArm", plate("paul", paul, 12, 4, 0.05, M["iron"], 101 + k + sx, 0.01))
        hp_ = K.tube("haute", [pc + V((sx * (-0.25 + 0.3 * i / 6), -0.55 + 1.1 * i / 6, 0.82 + 0.16 * math.sin(i / 6 * math.pi)))
                                for i in range(7)], [(0.14, 0.03)] * 7, segs=4)
        K.assign(hp_, M["iron"])
        R.add(side + "UpperArm", hp_)
        def rere(u, v):
            a = u * TAU
            c = sh.lerp(el, lerp(0.35, 0.9, v))
            return c + K.look_quat(d1, V((0, 1, 0))) @ V((math.cos(a) * 0.42, 0, math.sin(a) * 0.42))
        R.add(side + "UpperArm", plate("rere", rere, 14, 3, 0.04, M["iron"], 105 + sx, 0.008, closed=True))
        m = K.Meta("farm", res=0.03)
        limb(m, el, wr, 0.34, 0.3)
        R.add(side + "LowerArm", m.mesh(400, mat=M["cloth"], seed=110 + sx, detail=((0.01, 10.0),)))
        o = K.ellipsoid("couter", el + V((sx * 0.05, -0.18, 0)), (0.42, 0.34, 0.42), segs=12, rings=8); K.assign(o, M["iron"])
        R.add(side + "LowerArm", o)
        def vamb(u, v):
            a = u * TAU
            c = el.lerp(wr, lerp(0.2, 0.92, v))
            r = lerp(0.4, 0.37, v)
            return c + K.look_quat(d2, V((0, 1, 0))) @ V((math.cos(a) * r, 0, math.sin(a) * r))
        R.add(side + "LowerArm", plate("vamb", vamb, 14, 4, 0.04, M["iron"], 111 + sx, 0.008, closed=True))
        # gauntlet: a cuffed iron hand.  The right one closes round the haft (vertical grip ahead of the wrist)
        m = K.Meta("gaunt", res=0.022)
        pcn = wr + d2 * 0.32
        m.ellip(pcn, (0.3, 0.36, 0.2), rot=K.look_quat(d2, X))
        m.capsule(wr, pcn, 0.28)
        if sx > 0:
            gc = wr + d2 * 0.58 + V((0, 0.12, 0))
            R.grip = gc
            for f in range(4):
                z = gc.z + 0.16 - f * 0.12
                pts = [V((gc.x + sx * 0.05, gc.y - 0.2, z))]
                for kk in range(4):
                    ang = -1.6 + kk * 0.95
                    pts.append(V((gc.x - math.cos(ang) * 0.2 * sx, gc.y + math.sin(ang) * 0.2, z)))
                m.chain(pts, [0.085, 0.08, 0.075, 0.07, 0.065])
            m.chain([pcn + V((-0.18, 0.18, 0.12)), gc + V((-0.24, 0.2, 0.25)), gc + V((-0.08, 0.24, 0.25))], [0.09, 0.08, 0.07])
        else:
            curl = X * -sx
            for f in range(4):
                off = (f - 1.5) * 0.13
                base = pcn + d2 * 0.3 + V((0, 1, 0)) * off
                tip, td = finger(m, base, d2 + V((0, 1, 0)) * off * 0.5, curl, [0.24, 0.2, 0.16], [0.085, 0.08, 0.07, 0.06],
                                 bend=(18, 30, 30))
            finger(m, pcn + V((0, 0.26, 0)) + curl * 0.12, d2 * 0.5 + V((0, 0.7, 0)) + curl * 0.3, curl, [0.2, 0.16], [0.09, 0.08, 0.07],
                   bend=(10, 20))
        R.add(side + "Hand", m.mesh(1400, mat=M["iron"], seed=115 + sx, detail=((0.004, 18.0),)))
        cuff = plate("cuff", lambda u, v, wr=wr, d2=d2: wr + d2 * lerp(-0.05, 0.22, v) +
                     K.look_quat(d2, V((0, 1, 0))) @ V((math.cos(u * TAU) * lerp(0.4, 0.46, v), 0, math.sin(u * TAU) * lerp(0.4, 0.46, v))),
                     14, 2, 0.04, M["iron"], 118 + sx, 0.006, closed=True)
        R.add(side + "Hand", cuff)
        # legs: cuisse, poleyn, greave, sabaton
        hp, kn, an = P("hipL"), P("knL"), P("anL")
        d3 = (kn - hp).normalized(); d4 = (an - kn).normalized()
        m = K.Meta("thigh", res=0.035)
        limb(m, hp, kn, 0.5, 0.4)
        R.add(side + "UpperLeg", m.mesh(450, mat=M["cloth"], seed=120 + sx, detail=((0.01, 10.0),)))
        def cuisse(u, v):
            a = lerp(-1.9, 1.9, u)
            c = hp.lerp(kn, lerp(0.15, 0.92, v))
            r = lerp(0.56, 0.46, v)
            return c + V((math.sin(a) * r, 0.02 + math.cos(a) * r, 0))
        R.add(side + "UpperLeg", plate("cuisse", cuisse, 10, 4, 0.045, M["iron"], 121 + sx, 0.01))
        o = K.ellipsoid("poleyn", kn + V((0, 0.32, 0.02)), (0.42, 0.28, 0.4), segs=12, rings=8); K.assign(o, M["iron"])
        R.add(side + "LowerLeg", o)
        m = K.Meta("shin", res=0.03)
        limb(m, kn, an, 0.4, 0.3)
        R.add(side + "LowerLeg", m.mesh(400, mat=M["cloth"], seed=125 + sx, detail=((0.01, 10.0),)))
        def greave(u, v):
            a = u * TAU
            c = kn.lerp(an, lerp(0.1, 0.95, v))
            r = lerp(0.47, 0.37, v) + 0.06 * math.sin(v * math.pi) * max(0, math.cos(a - math.pi / 2))
            return c + V((math.sin(a) * r, math.cos(a) * r, 0))
        R.add(side + "LowerLeg", plate("greave", greave, 14, 5, 0.04, M["iron"], 126 + sx, 0.008, closed=True))
        m = K.Meta("foot", res=0.025)                      # sabaton: lames over a broad foot
        toe = V((an.x + sx * 0.03, an.y + 0.95, 0.2))
        m.capsule(an + V((0, -0.15, -0.3)), toe, 0.28)
        m.ellip(an.lerp(toe, 0.45) + V((0, 0, -0.18)), (0.36, 0.6, 0.22))
        m.ball(an + V((0, -0.2, -0.28)), 0.3)
        R.add(side + "Foot", m.mesh(700, mat=M["iron"], seed=130 + sx, detail=((0.004, 18.0),)))
        for k in range(4):
            yk = an.y + 0.05 + k * 0.2
            o = plate("lame", lambda u, v, yk=yk, k=k: V((an.x + (u - 0.5) * 0.74, yk + v * 0.22,
                                                          0.48 - 0.07 * k + 0.12 * math.cos((u - 0.5) * math.pi) - v * 0.06)),
                      5, 1, 0.035, M["iron"], 131 + k, 0.004)
            R.add(side + "Foot", o)
    humanoid_rig(R, piv)
    # ------------------------------------------------ the flail: haft (RightHand), two chain sections, the clapper
    g = R.grip
    R.flail = {}
    hd = V((0, 0.9, -0.42)).normalized()                        # rest: the haft points forward, 25 deg below level
    haft_top = g - hd * 0.4; haft_bot = g + hd * 1.1
    hw = K.tube("haft", [haft_top.lerp(haft_bot, i / 8) for i in range(9)], [0.11] * 9, segs=10); K.assign(hw, M["wood"])
    bands = [K.tube("hband", [haft_top.lerp(haft_bot, t - 0.035), haft_top.lerp(haft_bot, t + 0.035)], [0.14, 0.14], segs=10)
             for t in (0.02, 0.4, 0.75, 0.96)]
    cap = K.ellipsoid("pommel", haft_top - hd * 0.05, 0.17, segs=10, rings=6)
    eye = ring_link(haft_bot + hd * 0.12, hd, 0.09, 0.05)
    o = K.join(bands + [cap, eye], "haftiron"); K.assign(o, M["iron"])
    R.add("Haft", K.join([hw, o], "haft"))
    R.define("Haft", "RightHand", "HaftGrip", g)
    # two chain sections of heavy forged links hang straight down at rest from the haft eye
    c0 = haft_bot + hd * 0.24
    links_per = 2; lk = 0.26
    for sec in range(2):
        top = c0 + V((0, 0, -sec * links_per * lk))
        ls = []
        for i in range(links_per):
            c = top + V((0, 0, -(i + 0.5) * lk))
            l = ring_link(c, V((0, 0, 1)), 0.11, 0.072, segs=12)
            if (sec * links_per + i) % 2:
                l.data.transform(Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Translation(-c))
            ls.append(l)
        o = K.join(ls, f"Chain{sec + 1}"); K.assign(o, M["chain"])
        R.add(f"Chain{sec + 1}", o)
        R.define(f"Chain{sec + 1}", "Haft" if sec == 0 else "Chain1", f"Chain{sec + 1}", top)
    ctop = c0 + V((0, 0, -2 * links_per * lk))
    # the clapper: the bell's broken iron clapper, ~2.6 studs with its crown.  A forged eye, a thick square-ish
    # shank swelling into a big pear-shaped ball, rusted and pitted; torn bell-bronze shards still riveted to a
    # crown plate at the top
    m = K.Meta("clapper", res=0.024)
    m.capsule(ctop + V((0, 0, -0.1)), ctop + V((0, 0, -0.34)), 0.21)          # the forged boss under the eye
    shank = [ctop + V((0, 0, -0.34 - i * 0.21)) for i in range(5)]           # a long thick shank ...
    m.chain(shank, [0.2, 0.18, 0.18, 0.2, 0.25])
    bc = ctop + V((0, 0, -1.7))
    m.ellip(bc + V((0, 0, 0.28)), (0.34, 0.34, 0.36))                           # ... swelling through the pear's neck
    m.ellip(bc + V((0, 0, -0.06)), (0.66, 0.66, 0.48))                          # into the heavy ball
    m.capsule(bc + V((0, 0, -0.3)), bc + V((0, 0, -0.56)), 0.16)              # the flight (tail) below the ball
    rr2 = random.Random(142)
    for k in range(34):                                                        # pitting: many small shallow pits
        a = rr2.uniform(0, TAU); zz = rr2.uniform(-0.3, 0.3)
        rad = 0.68 * math.sqrt(max(0.1, 1 - (zz / 0.49) ** 2))
        m.ball(bc + V((math.cos(a) * rad, math.sin(a) * rad, zz - 0.06)), rr2.uniform(0.025, 0.045), neg=True)
    R.add("Clapper", m.mesh(1700, mat=M["clapper"], seed=140, detail=((0.01, 14.0), (0.02, 4.5))))
    o = ring_link(ctop + V((0, 0, -0.04)), (0, 0, 1), 0.1, 0.06, segs=12); K.assign(o, M["clapper"]); R.add("Clapper", o)
    # the crown: an iron plate with torn shards of the bell's bronze shoulder still riveted on, flaring out and down
    cp = ctop + V((0, 0, -0.3))
    o = K.tube("crownplate", [cp + V((0, 0, 0.06)), cp + V((0, 0, -0.08))], [0.3, 0.3], segs=12); K.assign(o, M["iron"])
    R.add("Clapper", o)
    shards, rivets = [], []
    # one big torn fragment of the bell's wall still riveted to the crown on one side, hanging down along the shank,
    # with the thick sound-bow lip at its torn bottom edge; a small shard on the other side
    for k, (a0, a1, top, depth, rr_) in enumerate(((-1.3, 0.35, 0.12, 1.15, 0.42), (2.2, 2.95, 0.08, 0.5, 0.36))):
        def shard(u, v, a0=a0, a1=a1, top=top, depth=depth, rr_=rr_, k=k):
            a = lerp(a0, a1, u)
            jag = 0.18 * abs(math.sin(u * 9.3 + k)) + 0.1 * abs(math.sin(u * 23 + 2 * k))
            d = max(0.15, depth - jag * (1 if v > 0.5 else 0))
            r = rr_ + 0.1 * v + 0.04 * math.sin(v * math.pi)            # the wall bellies out a little
            return cp + V((math.cos(a) * r, math.sin(a) * r, top - v * d))
        shards.append(plate("shard", shard, 10, 5, 0.075, M["bronze"], 141 + k, 0.016))
        for a in [lerp(a0, a1, t) for t in ((0.2, 0.5, 0.8) if k == 0 else (0.5,))]:
            rv = cp + V((math.cos(a) * (rr_ + 0.05), math.sin(a) * (rr_ + 0.05), top - 0.08))
            rivets.append(K.ellipsoid("rivet", rv, (0.055, 0.055, 0.055), segs=6, rings=3))
    o = K.join(shards, "shards"); R.add("Clapper", o)
    o = K.join(rivets, "rivets"); K.assign(o, M["iron"]); R.add("Clapper", o)
    R.define("Clapper", "Chain2", "ClapperRing", ctop)
    R.clapper_tip = bc + V((0, 0, -0.72))


def bell_post(R):
    eo = R.eye_obj
    c = sum((v.co for v in eo.data.vertices), V()) / len(eo.data.vertices)
    R.attach("Eyes", "Head", "EyesJoint", c, eo, K.copy_obj(eo))
    R.glow_parts = ["Eyes"]


def flail_set(R, pose, ang, swing=0.0, lag=0.0, lag2=0.0):
    """point the chain so its first section hangs along world Rx(ang) @ Rz(swing) (ang 0 = straight down, 90 = forward,
    -90 = behind), the second section and the clapper trailing by lag / lag2 degrees about local X."""
    _noanim(R)
    q = Euler((math.radians(ang), 0, math.radians(swing)), "XYZ").to_quaternion()
    pose["Chain1"] = R.world_rot_eul("Chain1", pose, q)
    pose["Chain2"] = (lag, 0, 0)
    pose["Clapper"] = (lag2, 0, 0)
    return pose


def clapper_low(R, pose, root):
    R.apply_pose(pose, root)
    o = R.objs["Clapper"]
    piv = R.parts["Clapper"]["pivot"]
    return min((o.matrix_world @ (v.co)).z for v in o.data.vertices)


def flail_to_floor(R, pose, root, clear=0.06, lo=0.0, hi=120.0):
    """bisect the chain angle (forward of straight down) so the clapper's lowest point rests `clear` above the floor."""
    for _ in range(30):
        mid = (lo + hi) / 2
        flail_set(R, pose, mid)
        if clapper_low(R, pose, root) < clear:
            lo = mid
        else:
            hi = mid
    flail_set(R, pose, hi)
    return hi


def bell_anims(R):
    """heavy and deliberate.  windup 1.2 s (the flail hauled back and up over the right shoulder, the chain trailing
    behind), attack strikes at 0.15 s (an overhead slam: the clapper comes down onto the floor in front of it), walk =
    a slow armoured stride at WalkSpeed ~9 (1.2 s cycle) with the clapper dragging and swinging from the fist.
    Signs: torso/head +X leans BACK, an arm or leg +X swings FORWARD.  The chain is solved in world space each key."""
    rest = dict(UpperTorso=(-4, 0, 0), Head=(-4, 0, 0), UpperArm=(4, 4, 0), LowerArm=(10, 0, 0), R_UpperArm=(8, -6, 0),
                R_LowerArm=(30, 0, 0), R_Hand=(0, 0, 0))
    def P(fl=(0, 0, 0), **kw):
        d = dict(rest); d.update(kw)
        pose = LR(**d)
        pose["Haft"] = fl
        return pose
    def hanging(pose, root=(0, 0, 0), swing=0.0, lag=0.0, ang=None):
        """chain hanging (ang ~0) but never through the floor: drags on it instead."""
        flail_set(R, pose, ang if ang is not None else 0.0, swing, lag)
        if clapper_low(R, pose, root) < 0.06:
            flail_to_floor(R, pose, root)
            pose["Chain2"] = (lag, 0, 0)
        return pose
    keys = []
    for t in (0.0, 1.0, 2.0, 3.0, 4.0):
        rt = (0, 0, -0.05 * (1 - math.cos(t * math.pi)) / 2)
        p = P(UpperTorso=(-4 - 1.5 * math.sin(t * math.pi), 0, 0), Head=(-4 + 2 * math.sin(t * math.pi), 0, 4 * math.sin(t * math.pi * 0.5)),
              UpperLeg=(3 * (1 - math.cos(t * math.pi)) / 2, 0, 0), LowerLeg=(-6 * (1 - math.cos(t * math.pi)) / 2, 0, 0),
              Foot=(3 * (1 - math.cos(t * math.pi)) / 2, 0, 0))
        keys.append((t, hanging(p, rt, swing=3 * math.sin(t * math.pi * 0.5), lag=2 * math.sin(t * math.pi)), rt))
    R.action("idle", keys, loop=True, priority="Idle")
    T = 1.2
    def step(ph):
        def leg(p):
            th = 20 * math.cos(p * TAU)
            kn = -6 - (38 * math.sin((p - 0.5) * TAU) if 0.5 <= p < 1.0 else 4 * math.sin(p * TAU))
            ft = -10 * math.cos(p * TAU) + (10 if 0.4 < p < 0.6 else 0)
            return (th, 0, 0), (kn, 0, 0), (ft, 0, 0)
        lu, ll, lf = leg(ph % 1); ru, rl, rf = leg((ph + 0.5) % 1)
        sw = 14 * math.cos(ph * TAU)
        bob = -0.05 * abs(math.cos(ph * TAU)) + 0.02
        pose = P(UpperTorso=(-6, 0, 5 * math.cos(ph * TAU)), Head=(-2, 0, -4 * math.cos(ph * TAU)), LowerTorso=(0, 0, -4 * math.cos(ph * TAU)),
                 L_UpperArm=(-sw, 4, 0), R_UpperArm=(8 + sw * 0.5, -6, 0))
        pose.update(LeftUpperLeg=lu, LeftLowerLeg=ll, LeftFoot=lf, RightUpperLeg=ru, RightLowerLeg=rl, RightFoot=rf)
        root = (0, 0, bob)
        return hanging(pose, root, swing=6 * math.cos(ph * TAU), lag=-10 * math.sin(ph * TAU - 0.6), ang=-12 * math.sin(ph * TAU)), root
    R.action("walk", [(T * k / 8, *step(k / 8)) for k in range(9)], loop=True, priority="Movement")
    # windup: hauls the flail up and back over the right shoulder; the chain trails behind and down
    r0 = (0, 0, 0)
    start = keys[0][1]
    wu_mid = P(fl=(-20, 0, 0), UpperTorso=(6, 0, -16), Head=(-2, 0, 10),
               R_UpperArm=(100, -30, 0), R_LowerArm=(50, 0, 0), R_Hand=(-20, 0, 0), L_UpperArm=(30, 20, 0), L_LowerArm=(30, 0, 0),
               L_UpperLeg=(14, 0, 0), L_LowerLeg=(-18, 0, 0), R_UpperLeg=(-10, 0, 0), R_LowerLeg=(-8, 0, 0))
    plant_leg(R, wu_mid, (0, -0.15, -0.06), "Left", (-0.8, 0.12, 0.62))
    plant_leg(R, wu_mid, (0, -0.15, -0.06), "Right", (0.8, -0.4, 0.62))
    flail_set(R, wu_mid, -60, 0, -20, -10)
    wu_end = P(fl=(-30, 0, 0), UpperTorso=(12, 0, -22), Head=(4, 0, 14),
               R_UpperArm=(165, -20, 0), R_LowerArm=(55, 0, 0), R_Hand=(-30, 0, 0), L_UpperArm=(45, 30, 0), L_LowerArm=(35, 0, 0),
               L_UpperLeg=(20, 0, 0), L_LowerLeg=(-24, 0, 0), L_Foot=(6, 0, 0), R_UpperLeg=(-14, 0, 0), R_LowerLeg=(-12, 0, 0))
    flail_set(R, wu_end, -25, -8, -15, -10)
    wroot = (0, -0.3, -0.12)
    plant_leg(R, wu_end, wroot, "Left", (-0.8, 0.25, 0.62))
    plant_leg(R, wu_end, wroot, "Right", (0.8, -0.7, 0.62))
    flail_set(R, wu_end, -25, -8, -15, -10)
    R.action("windup", [(0.0, start, r0), (0.6, wu_mid, (0, -0.15, -0.06)), (1.2, wu_end, wroot)], priority="Action")
    mid = P(fl=(-10, 0, 0), UpperTorso=(-4, 0, -6), R_UpperArm=(140, -14, 0), R_LowerArm=(25, 0, 0),
            L_UpperLeg=(26, 0, 0), L_LowerLeg=(-30, 0, 0))
    plant_leg(R, mid, (0, 0.4, -0.2), "Left", (-0.85, 1.4, 0.62))
    plant_leg(R, mid, (0, 0.4, -0.2), "Right", (0.8, -0.6, 0.62))
    flail_set(R, mid, -150, 0, -20, -10)                   # the chain whips over the top, still behind the haft
    slam = P(fl=(20, 0, 0), LowerTorso=(-8, 0, 0), UpperTorso=(-26, 0, 6), Head=(-4, 0, -4),
             R_UpperArm=(78, -10, 0), R_LowerArm=(10, 0, 0), R_Hand=(10, 0, 0), L_UpperArm=(10, 20, 0), L_LowerArm=(40, 0, 0),
             L_UpperLeg=(36, 0, 0), L_LowerLeg=(-40, 0, 0), L_Foot=(6, 0, 0), R_UpperLeg=(-12, 0, 0), R_LowerLeg=(-14, 0, 0))
    sroot = (0, 1.1, -0.8)
    plant_leg(R, slam, sroot, "Left", (-0.85, 2.6, 0.62))
    plant_leg(R, slam, sroot, "Right", (0.8, -0.5, 0.62), pole=(0.8, 3.0, 2.5))
    best = None
    for arm in range(90, 20, -4):
        slam["RightUpperArm"] = (arm, 10, 0)
        flail_set(R, slam, 0.0)
        if clapper_low(R, slam, sroot) > 0.05:
            continue                                      # cannot reach the floor from this high
        a_ = flail_to_floor(R, slam, sroot, clear=0.05, lo=0.0, hi=170.0)
        if best is None or abs(a_ - 45) < abs(best[1] - 45):
            best = (arm, a_)
    slam["RightUpperArm"] = (best[0], 10, 0)
    ang = flail_to_floor(R, slam, sroot, clear=0.05, lo=0.0, hi=170.0)
    print(f"BELL slam: arm {best[0]} deg, chain at {ang:.1f} deg, clapper low {clapper_low(R, slam, sroot):.3f}")
    rec = P(UpperTorso=(-12, 0, 2), R_UpperArm=(40, -8, 0), R_LowerArm=(30, 0, 0))
    recr = (0, 0.5, -0.4)
    plant_leg(R, rec, recr, "Left", (-0.85, 2.6, 0.62))
    plant_leg(R, rec, recr, "Right", (0.8, -0.5, 0.62), pole=(0.8, 3.0, 2.5))
    hanging(rec, recr, ang=30)
    R.action("attack", [(0.0, wu_end, wroot), (0.08, mid, (0, 0.4, -0.2)), (0.15, slam, sroot), (0.55, dict(slam), sroot),
                        (0.85, rec, recr), (1.2, start, r0)], markers=[("strike", 0.15)], priority="Action")
    hp = P(UpperTorso=(8, 0, 6), Head=(12, 0, -8), L_UpperArm=(-10, 12, 0))
    R.action("hit", [(0.0, start, r0), (0.1, hanging(hp, (0, -0.3, 0), lag=10, ang=-14), (0, -0.3, 0)), (0.6, start, r0)],
             priority="Action")
    # death: drops to its knees, the flail slips from its fist to the floor, then it topples forward onto its hands
    # (settled: nothing below y 0 at any frame)
    kq = kneel_feet(1, 0, 0)
    d1 = P(UpperTorso=(10, 0, 8), Head=(20, 0, 10), L_UpperArm=(-10, 20, 0))
    d1r = (0, -0.1, -0.15)
    for sd, sx in (("Left", -1), ("Right", 1)):
        plant_leg(R, d1, d1r, sd, (sx * 0.8, -0.04, 0.62))
    d15r = (0, -0.1, -0.9)
    d15 = P(UpperTorso=(4, 0, 8), Head=(6, 0, 10), L_UpperArm=(0, 20, 0), R_UpperArm=(14, -14, 0))
    for sd, sx in (("Left", -1), ("Right", 1)):
        plant_leg(R, d15, d15r, sd, (sx * 0.8, -0.5, 0.75), foot_q=Euler((math.radians(45), 0, 0)).to_quaternion())
    d2r = (0, 0.0, -2.0)                                   # down on both knees, upright
    d2 = P(fl=(40, 0, 0), UpperTorso=(-4, 0, 8), Head=(-10, 0, 8), UpperArm=(10, 20, 0), LowerArm=(20, 0, 0), R_UpperArm=(20, -20, 0),
           R_LowerArm=(30, 0, 0))
    d3r = (0, 0.1, -1.85)                                  # sits back on its heels and slumps forward, hands on the floor
    d3 = P(fl=(60, 0, 0), LowerTorso=(-14, 0, 4), UpperTorso=(-34, 0, 8), Head=(26, 0, 16))
    d4 = P(fl=(70, 0, 0), LowerTorso=(-18, 0, 6), UpperTorso=(-40, 0, 10), Head=(34, 0, 26))
    for sd, sx in (("Left", -1), ("Right", 1)):
        plant_leg(R, d2, d2r, sd, (sx * 0.8, -1.9, 0.62), pole=(sx * 0.8, 3.0, 1.0), foot_q=Euler((math.radians(150), 0, 0)).to_quaternion())
        for pz in (d3, d4):
            plant_leg(R, pz, d3r, sd, (sx * 0.82, -2.0, 0.42), pole=(sx * 0.8, 3.0, 0.8), foot_q=kq)
            plant_hand(R, pz, d3r, sd, (sx * 1.9, 2.35, 0.62), (sx * 5.0, 0.5, 4.0))
    R.action("death", [(0.0, start, r0), (0.35, hanging(d1, d1r, lag=8), d1r), (0.6, hanging(d15, d15r, ang=20), d15r),
                       (0.9, hanging(d2, d2r, ang=40), d2r),
                       (1.4, hanging(d3, d3r, ang=60), d3r),
                       (1.8, hanging(d4, d3r, ang=70), d3r)],
             priority="Action")


# =====================================================================================================  specs, main
SPECS = {
    "DrownedThrall": dict(build=thrall, hip=2.3, root=(2.8, 2.0, 1.8), anims=thrall_anims, weights={"Head": 1.5},
                          metal={}, metal_regex=None),
    "OssuaryCrawler": dict(build=crawler, hip=0.55, root=(2.6, 2.0, 4.0), anims=crawler_anims, weights={"Head": 1.4, "Jaw": 1.3},
                           metal={}, metal_regex=None),
    "Bellwarden": dict(build=bellwarden, post=bell_post, hip=3.7, root=(3.6, 2.0, 2.4), anims=bell_anims,
                       weights={"Head": 1.3, "Clapper": 1.2}, metal=BELL_METAL, metal_regex="Metal"),
}
BE.SPECS.update(SPECS)



def frame_lows(R, rig, A, fps=30):
    """per-frame lowest vertex y (Roblox model frame, ground = 0) replaying one anim's JSON the way Roblox plays it
    (BE.floor_check's maths): list of (t, y, k, k2, a)."""
    def cf(pos, quat=None):
        m = (Quaternion((quat[3], quat[0], quat[1], quat[2])).to_matrix().to_4x4() if quat else Matrix.Identity(4))
        m.translation = V(pos)
        return m
    def ease(a):
        return 4 * a ** 3 if a < 0.5 else 1 - (-2 * a + 2) ** 3 / 2
    if not hasattr(R, "_local"):
        R.rest()
        R._local = {}
        for p in R.order:
            o = R.objs[p]; c = V(rig["parts"][p]["centre"])
            R._local[p] = [V(K.rb(o.matrix_world @ v.co)) - c for v in o.data.vertices]
    kfs = A["keyframes"]
    out = []
    n = int(round(A["length"] * fps))
    for i in range(n + 1):
        t = min(i / fps, A["length"])
        k = max(j for j in range(len(kfs)) if kfs[j]["t"] <= t + 1e-9)
        k2 = min(k + 1, len(kfs) - 1)
        span = kfs[k2]["t"] - kfs[k]["t"]
        a = ease((t - kfs[k]["t"]) / span) if span > 1e-9 else 0.0
        world = {"HumanoidRootPart": cf(rig["root"]["centre"])}
        low = 1e9; lowp = None
        for p in R.order:
            P_ = rig["parts"][p]
            p0 = kfs[k]["poses"].get(p); p1 = kfs[k2]["poses"].get(p)
            q0 = Quaternion((p0["quat"][3], *p0["quat"][:3])) if p0 else Quaternion()
            q1 = Quaternion((p1["quat"][3], *p1["quat"][:3])) if p1 else Quaternion()
            x0 = V(p0["pos"]) if p0 else V((0, 0, 0)); x1 = V(p1["pos"]) if p1 else V((0, 0, 0))
            q = q0.slerp(q1, a); Tm = q.to_matrix().to_4x4(); Tm.translation = x0.lerp(x1, a)
            world[p] = world[P_["parent"]] @ cf(P_["C0"]) @ Tm @ cf(P_["C1"]).inverted()
            y_ = min((world[p] @ v).y for v in R._local[p])
            if y_ < low:
                low, lowp = y_, p
        out.append((t, low, k, k2, a))
        R._lowp = getattr(R, "_lowp", {}); R._lowp[round(t, 3)] = lowp
    return out


def settle(R, clear=0.005):
    """lift root keys so no part goes below the floor in any frame of any animation.
    Loops (idle, walk) are lifted uniformly (keeps the cycle seamless).  One-shots keep their first key (it must
    match the pose they start from) and lift the later keys; attack's first key follows windup's last.  The floor for
    the standing anims is the flattened soles (y 0), so this only moves keys where a pose really dips."""
    rig = BE.rig_data(R)
    order = ["idle", "walk", "windup", "attack", "hit", "death"]
    for name in order:
        A0 = R.anims[name]
        keys = [list(k) for k in A0["keys"]]
        if name == "attack":
            keys[0][2] = R.anims["windup"]["keys"][-1][2]
        moved = 0.0
        for it in range(40):
            R.action(name, [tuple(k) for k in keys], loop=A0["loop"], markers=A0["markers"], priority=A0["priority"])
            A = BE.anim_data(R)[name]
            lows = frame_lows(R, rig, A)
            bad = [(t, y, k, k2, a) for (t, y, k, k2, a) in lows if y < -clear * 0 - 1e-4 and y < 0.0 - 1e-4]
            if not bad:
                break
            if A0["loop"]:
                d = -min(y for (_, y, *_r) in bad) + clear
                for kk in keys:
                    kk[2] = (kk[2][0], kk[2][1], kk[2][2] + d)
                moved += d
                continue
            t, y, k, k2, a = min(bad, key=lambda b: b[1])
            print(f"   settle {name}: t={t:.2f} {R._lowp.get(round(t, 3))} y={y:.3f}")
            d = -y + clear
            if k == 0:
                w = max(a, 0.25)
                keys[k2][2] = (keys[k2][2][0], keys[k2][2][1], keys[k2][2][2] + d / w)
            else:
                for j in (k, k2):
                    keys[j][2] = (keys[j][2][0], keys[j][2][1], keys[j][2][2] + d)
            moved += d
        lowest = min(y for (_, y, *_r) in frame_lows(R, rig, BE.anim_data(R)[name]))
        print(f"SETTLE {name}: lifted {moved:.3f} over {it} passes, lowest now {lowest:.4f}")


def flatten_soles(R, eps=0.002):
    """at rest, push every vertex below the floor up onto it (flat soles): the standing pose then sits exactly on y 0."""
    R.rest()
    n = 0; per = {}
    for o in R.mesh_parts():
        Mw = o.matrix_world
        for v in o.data.vertices:
            w = Mw @ v.co
            if w.z < eps:
                per[o.name] = min(per.get(o.name, 9), w.z)
                v.co.z += eps - w.z
                n += 1
        o.data.update()
    print("SOLES lowest per part before flattening:", {k: round(v, 3) for k, v in per.items()})
    for p, h in R.hi.items():
        Mw = h.matrix_world
        for v in h.data.vertices:
            w = Mw @ v.co
            if w.z < eps:
                v.co.z += eps - w.z
        h.data.update()
    print(f"SOLES flattened {n} verts")


def pose_shots(R, S):
    """flat-shaded side + 3/4 renders of the key poses (windup end, strike, death end) for shape checks."""
    S["anims"](R)
    if not os.environ.get("NOSETTLE"):
        settle(R)
    sc = bpy.context.scene
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.07, 1)
    for (loc, e) in (((4, 5, 7), 900), ((-5, 2, 4), 250), ((0, -6, 6), 500)):
        L = bpy.data.lights.new("l", "AREA"); L.energy = e * 2; L.size = 4
        lo = bpy.data.objects.new("l", L); sc.collection.objects.link(lo); lo.location = V(loc) * 1.6
        lo.rotation_euler = (V((0, 0, 3)) - V(loc) * 1.6).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=40); fl = bpy.context.object
    sc.render.resolution_x, sc.render.resolution_y = 1200, 800
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 40
    H = max((o.matrix_world @ v.co).z for o in R.mesh_parts() for v in o.data.vertices)
    tgt = V((0, 0.5, H * 0.45))
    A = json.load(open(os.path.join(OUT, NAME + "_anims.json"))) if False else None
    shots = [("rest", None, 0)]
    if os.environ.get("DEATHKEYS"):
        shots = [(f"death{k}", "death", kk[0]) for k, kk in enumerate(R.anims["death"]["keys"])] + \
                [(f"attack{k}", "attack", kk[0]) for k, kk in enumerate(R.anims["attack"]["keys"])]
    for an in (() if os.environ.get("DEATHKEYS") else ("windup", "attack", "hit", "death", "walk")):
        if an in R.anims:
            a = R.anims[an]
            t = a["markers"][0][1] if (an == "attack" and a["markers"]) else (a["length"] if an != "walk" else a["length"] * 0.25)
            shots.append((an, an, t))
    if os.environ.get("NORENDER"):
        shots = []
    for tag, an, t in shots:
        if an:
            R.use_action(an)
        else:
            R.rest()
        sc.frame_set(round(t * 30))
        for vn, d in (("side", (1, 0.15, 0.12)), ("q34", (0.7, 0.8, 0.25))):
            dist = max(H, 4.5) * 2.4
            cam.location = tgt + V(d).normalized() * dist
            cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(OUT, f"pose_{tag}_{vn}.png")
            bpy.ops.render.render(write_still=True)


def drop_orphan_meshes():
    """the bake's high meshes (and metaball conversions) outlive their objects; save_clean_blend writes every mesh."""
    used = {o.data for o in bpy.data.objects if o.type == "MESH"}
    for m in [m for m in bpy.data.meshes if m not in used]:
        bpy.data.meshes.remove(m)
    # the float normal bake is a GENERATED image that keeps its absolute path in a fixed DNA buffer
    for im in [im for im in bpy.data.images if im.source == "GENERATED" and im.filepath_raw]:
        bpy.data.images.remove(im)


def main():
    BE.reset()
    S = SPECS[NAME]
    R = K.Rig(NAME, S["hip"], S["root"])
    S["build"](R)
    R.build()
    if S.get("post"):
        S["post"](R)
        R.rest()
    flatten_soles(R)
    tot = sum(K.tris(o) for o in R.mesh_parts())
    zmin = min((o.matrix_world @ v.co).z for o in R.mesh_parts() for v in o.data.vertices)
    hmax = max((o.matrix_world @ v.co).z for o in R.mesh_parts() for v in o.data.vertices)
    ys = [(o.matrix_world @ v.co).y for o in R.mesh_parts() for v in o.data.vertices]
    print(f"GROUND {NAME}: lowest z = {zmin:.3f}, top z = {hmax:.3f}, length (y) {min(ys):.2f}..{max(ys):.2f}")
    print(f"ENEMY {NAME}: {tot} tris, {len(R.order)} parts: " + ", ".join(f"{p}={K.tris(R.objs[p])}" for p in R.order))
    if MODE == "preview":
        BE.preview(R)
        return
    if MODE == "debug":
        exec(open(os.environ["DEBUGPY"]).read(), dict(globals(), R=R, S=S))
        return
    if MODE == "poses":
        pose_shots(R, S)
        rig = BE.rig_data(R); anims = BE.anim_data(R)
        fl = BE.floor_check(R, rig, anims)
        print("FLOOR lowest y per anim (y, part, t):", {n: (round(v[0], 3), v[1], v[2]) for n, v in fl.items()})
        return
    if MODE == "anims":
        S["anims"](R)
        settle(R)
        rig = BE.rig_data(R); anims = BE.anim_data(R)
        old = json.load(open(os.path.join(OUT, f"{NAME}_rig.json")))
        drift = max(abs(a - b) for p in rig["parts"] for k in ("centre", "C0", "C1")
                    for a, b in zip(rig["parts"][p][k], old["parts"][p][k]))
        print(f"RIG vs committed: max drift {drift:.6f}")
        assert drift < 1e-3 and rig["order"] == old["order"], "rig changed: a full rebuild is needed"
        errs = {n: BE.check_motor_math(R, rig, anims, n) for n in anims}
        print("MOTOR MATH max error per anim:", {n: round(e, 5) for n, e in errs.items()})
        assert max(errs.values()) < 1e-3, errs
        fl = BE.floor_check(R, rig, anims)
        print("FLOOR lowest y per anim (y, part, t):", {n: (round(v[0], 3), v[1], v[2]) for n, v in fl.items()})
        if "--write" in ARGS:
            rig = old
            json.dump(anims, open(os.path.join(OUT, f"{NAME}_anims.json"), "w"), indent=1)
            open(os.path.join(OUT, f"{NAME}Data.luau"), "w").write(
                "-- generated by art/enemies/build_ossuary.py: rig + animations for " + R.name + " (Roblox frame)\n"
                "return " + BE.to_luau(dict(rig=rig, anims=anims)) + "\n")
            print(f"WROTE {NAME}_anims.json + {NAME}Data.luau")
        return
    glow = {p: list(R.objs[p].data.materials) for p in R.order}
    BE.uv_atlas(R, S.get("weights"))
    imgs, paths = BE.bake_maps(R, S.get("metal"))
    BE.final_material(R, imgs, metal=bool(S.get("metal_regex")))
    for p in getattr(R, "glow_parts", []):
        R.objs[p].data.materials.clear()
        for m in glow[p]:
            R.objs[p].data.materials.append(m)
    S["anims"](R)
    settle(R)
    rig = BE.rig_data(R); anims = BE.anim_data(R)
    errs = {n: BE.check_motor_math(R, rig, anims, n) for n in anims}
    print("MOTOR MATH max error per anim:", {n: round(e, 5) for n, e in errs.items()})
    assert max(errs.values()) < 1e-3, errs
    fl = BE.floor_check(R, rig, anims)
    print("FLOOR lowest y per anim (y, part, t):", {n: (round(v[0], 3), v[1], v[2]) for n, v in fl.items()})
    json.dump(dict(motor_max_err={n: round(e, 6) for n, e in errs.items()},
                   floor={n: dict(y=round(v[0], 4), part=v[1], t=v[2]) for n, v in fl.items()},
                   tris=tot, parts={p: K.tris(R.objs[p]) for p in R.order}, rest_lowest=round(zmin, 4), top=round(hmax, 4)),
              open(os.path.join(OUT, f"{NAME}_checks.json"), "w"), indent=1)
    R.rest()
    BE.export(R, imgs, rig, anims, S.get("metal_regex"))
    src = open(os.path.join(OUT, f"{NAME}Data.luau")).read().replace("build_enemies.py", "build_ossuary.py")
    open(os.path.join(OUT, f"{NAME}Data.luau"), "w").write(src)
    for h in R.hi.values():
        bpy.data.objects.remove(h)
    drop_orphan_meshes()
    BE.save_clean_blend(os.path.join(OUT, f"{NAME}.blend"))
    print(f"DONE {NAME}: {tot} tris")


main()
