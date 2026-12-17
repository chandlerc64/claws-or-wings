"""
Pteranodon for "fly or die": mesh + materials + rig + 8 actions + studio + renders, reproducible from scratch.

  blender -b --factory-startup --python-exit-code 1 -P build_pteranodon.py -- build
  blender -b Pteranodon.blend --python-exit-code 1 -P build_pteranodon.py -- render Idle Walk ...   (PNG frames)
  blender -b Pteranodon.blend --python-exit-code 1 -P build_pteranodon.py -- sheet          (stills + Pteranodon_sheet.png)
  blender -b Pteranodon.blend --python-exit-code 1 -P build_pteranodon.py -- check          (loop pops, planted slide)
  blender -b Pteranodon.blend --python-exit-code 1 -P build_pteranodon.py -- encode Idle .. (video/<Clip>.mp4, needs ffmpeg)

Axes: front +Y, up +Z, 1 unit = 1 m, wingspan ~6.9 m. The rest pose is the spread-wing flight pose (clean membrane
weights); the quadrupedal stance (wing-knuckle walk, the long 4th finger folded back) comes from the actions.
Body: a Skin-modifier limb/spine skeleton + metaball muscle masses (MASSES) + lofted beak and crest + hand digits,
fused by one voxel remesh, softened and decimated: one watertight skin. Colour is painted per vertex from the rest
pose (`paint`), procedural detail reads the stored `rest` position so it never swims. Jaw is a separate loft (it
opens), eyes and claws separate pieces. Membranes: a
solidified sheet weighted along the arm/finger bones and back to the leg, plus four chord bones per wing (MemL/R1-4,
children of the 4th finger) that swing in line with the finger when it folds so the membrane gathers along it.
Body weights are nearest-bone-segment distance weights (side-aware, smoothed), computed here rather than with
Blender's automatic (heat) weights so the build is deterministic headless. One joined, skinned mesh "Pteranodon".
Rig "Rig": Root (ground, under the hips) > Hips > Spine1-2 > Neck1-3 > Head > Jaw, Tail1-2, WingL/R1-4 + HandL/R,
LegL/R1-2 + FootL/R; IK controls (IK_Hand*, IK_Foot*, Pole_*) do the ground contacts and are faded out in flight.
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Quaternion, Matrix
from bpy_extras import anim_utils

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, "Pteranodon.blend")
FPS = 30
V = Vector

# ---------------------------------------------------------------------------------------------------------------
# anatomy (LEFT side; the right side mirrors x)
# ---------------------------------------------------------------------------------------------------------------
SPINE = [  # tail tip -> snout base: (pos, radius)
    ((0, -0.58, 0.620), 0.010), ((0, -0.42, 0.624), 0.020), ((0, -0.22, 0.630), 0.045),
    ((0, -0.03, 0.636), 0.098), ((0, 0.18, 0.660), 0.138), ((0, 0.38, 0.698), 0.128),
    ((0, 0.52, 0.752), 0.098), ((0, 0.70, 0.840), 0.076), ((0, 0.88, 0.920), 0.064),
    ((0, 1.00, 0.962), 0.064), ((0, 1.08, 0.975), 0.074), ((0, 1.17, 0.965), 0.054),
]
CHEST = 5
HIPS = 3
SHOULDER, ELBOW, WRIST, KNUCKLE = V((0.12, 0.44, 0.72)), V((0.38, 0.48, 0.74)), V((0.82, 0.42, 0.74)), V((1.30, 0.45, 0.74))
FINGER_MID, TIP = V((2.35, 0.28, 0.74)), V((3.45, 0.10, 0.74))
ARM = [(SHOULDER, 0.068), (ELBOW, 0.052), ((0.60, 0.45, 0.74), 0.042), (WRIST, 0.034), (KNUCKLE, 0.030),
       (FINGER_MID, 0.016), (TIP, 0.005)]
HIPJ, KNEE, ANKLE, TOE = V((0.085, -0.03, 0.60)), V((0.12, -0.30, 0.58)), V((0.12, -0.56, 0.58)), V((0.12, -0.70, 0.566))
LEG = [(HIPJ, 0.060), (KNEE, 0.040), (ANKLE, 0.022), (TOE, 0.012)]
HAND_TIP = KNUCKLE + V((0, 0.11, -0.04))

BEAK = [((0, 1.10, 0.975), 0.040, 0.047), ((0, 1.35, 0.965), 0.026, 0.035), ((0, 1.60, 0.950), 0.016, 0.025),
        ((0, 1.85, 0.930), 0.008, 0.012), ((0, 1.995, 0.915), 0.0015, 0.002)]  # laterally compressed
JAW = [((0, 1.07, 0.930), 0.036, 0.032), ((0, 1.35, 0.924), 0.024, 0.022), ((0, 1.60, 0.915), 0.015, 0.015),
       ((0, 1.85, 0.905), 0.009, 0.007), ((0, 1.97, 0.900), 0.0015, 0.0015)]
CREST = [((0, 1.03, 1.000), 0.020, 0.058), ((0, 0.86, 1.070), 0.012, 0.068), ((0, 0.69, 1.128), 0.009, 0.052),
         ((0, 0.53, 1.175), 0.006, 0.030), ((0, 0.43, 1.196), 0.0015, 0.005)]
EYE = (V((0.056, 1.112, 0.998)), 0.019)

BONES = [  # name, head, tail, parent, deform
    ("Root", V((0, 0, 0)), V((0, 0.25, 0)), None, False),
    ("Hips", V((0, -0.08, 0.632)), V((0, 0.06, 0.640)), "Root", True),
    ("Spine1", V((0, 0.06, 0.640)), V((0, 0.26, 0.670)), "Hips", True),
    ("Spine2", V((0, 0.26, 0.670)), V((0, 0.47, 0.718)), "Spine1", True),
    ("Neck1", V((0, 0.47, 0.718)), V((0, 0.66, 0.818)), "Spine2", True),
    ("Neck2", V((0, 0.66, 0.818)), V((0, 0.84, 0.905)), "Neck1", True),
    ("Neck3", V((0, 0.84, 0.905)), V((0, 1.00, 0.962)), "Neck2", True),
    ("Head", V((0, 1.00, 0.962)), V((0, 1.40, 0.962)), "Neck3", True),
    ("Jaw", V((0, 1.06, 0.935)), V((0, 1.60, 0.915)), "Head", True),
    ("Tail1", V((0, -0.08, 0.632)), V((0, -0.32, 0.626)), "Hips", True),
    ("Tail2", V((0, -0.32, 0.626)), V((0, -0.58, 0.620)), "Tail1", True),
    ("WingL1", SHOULDER, ELBOW, "Spine2", True),
    ("WingL2", ELBOW, WRIST, "WingL1", True),
    ("WingL3", WRIST, KNUCKLE, "WingL2", True),
    ("WingL4", KNUCKLE, TIP, "WingL3", True),
    ("HandL", KNUCKLE, HAND_TIP, "WingL3", True),
    ("LegL1", HIPJ, KNEE, "Hips", True),
    ("LegL2", KNEE, ANKLE, "LegL1", True),
    ("FootL", ANKLE, TOE, "LegL2", True),
    ("IK_HandL", KNUCKLE, HAND_TIP, "Root", False),
    ("IK_FootL", ANKLE, TOE, "Root", False),
    ("Pole_ElbowL", V((0.45, -0.30, 1.05)), V((0.45, -0.20, 1.05)), "Spine2", False),
    ("Aim_FingerL", V((0.62, -0.23, 1.90)), V((0.62, -0.13, 1.90)), "Spine2", False),  # stance: up and back along the forearm (tip ~1.5 m up)
    ("Pole_KneeL", V((0.14, 0.60, 0.40)), V((0.14, 0.70, 0.40)), "Hips", False),
]
CONNECTED = {"Spine1", "Spine2", "Neck1", "Neck2", "Neck3", "Head", "Tail2", "WingL2", "WingL3", "WingL4", "LegL2", "FootL"}


def mirror_name(n):
    """the side letter is the last character, or the one before a trailing digit (WingL3, MemL1, Aim_FingerL)"""
    if n.endswith("L"):
        return n[:-1] + "R"
    if len(n) > 2 and n[-2] == "L" and n[-1].isdigit():
        return n[:-2] + "R" + n[-1]
    return n


def mx(v):
    return V((-v[0], v[1], v[2]))


def all_bones():
    out = []
    for n, h, t, p, d in BONES:
        out.append((n, h, t, p, d))
        if n.endswith("L") or n[-2:-1] == "L" and n[-1].isdigit():
            out.append((mirror_name(n), mx(h), mx(t), mirror_name(p) if p else None, d))
    return out


def is_left(n):
    return n.endswith("L") or (len(n) > 2 and n[-2] == "L" and n[-1].isdigit())


def is_right(n):
    return n.endswith("R") or (len(n) > 2 and n[-2] == "R" and n[-1].isdigit())


# ---------------------------------------------------------------------------------------------------------------
# geometry helpers
# ---------------------------------------------------------------------------------------------------------------
def resample(chain, step):
    """polyline of (pos, r) -> evenly spaced points with interpolated radius"""
    pts = []
    for (a, ra), (b, rb) in zip(chain, chain[1:]):
        a, b = V(a), V(b)
        n = max(1, int(math.ceil((b - a).length / step)))
        for i in range(n):
            t = i / n
            pts.append((a.lerp(b, t), ra + (rb - ra) * t))
    pts.append((V(chain[-1][0]), chain[-1][1]))
    return pts


def eval_mesh(ob, name):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.name = name
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    return ob


def new_object(name, me):
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build_body():
    verts, edges, radii = [], [], []

    def add_chain(points, start_index=None):
        idx = []
        for i, (p, r) in enumerate(points):
            if i == 0 and start_index is not None:
                idx.append(start_index)
                continue
            verts.append(p)
            radii.append(r)
            idx.append(len(verts) - 1)
        for a, b in zip(idx, idx[1:]):
            edges.append((a, b))
        return idx

    spine = resample(SPINE, 0.03)
    spine_idx = add_chain(spine)
    # junction vertices on the spine nearest the chest and hips
    def nearest(p):
        return min(spine_idx, key=lambda i: (verts[i] - V(p)).length)
    hips_i = nearest(SPINE[HIPS][0])
    roots = []
    for side in (1, -1):
        f = (lambda v: V(v)) if side == 1 else (lambda v: mx(V(v)))
        arm = [(f(p), r) for p, r in resample(ARM[:5], 0.04)] + [(f(p), r) for p, r in resample(ARM[4:], 0.08)[1:]]
        roots.append(add_chain(arm)[0])  # a separate shell: the voxel fuse unions it with the shoulder mass
        leg = [(f(p), r) for p, r in resample(LEG, 0.035)]
        roots.append(add_chain(leg)[0])
    me = bpy.data.meshes.new("BodySkin")
    me.from_pydata([tuple(v) for v in verts], edges, [])
    ob = new_object("Body", me)
    sk = ob.modifiers.new("Skin", "SKIN")
    sk.use_smooth_shade = True
    sk.branch_smoothing = 0.6
    sd = me.skin_vertices[0].data
    for i, r in enumerate(radii):
        sd[i].radius = (max(r, 0.004), max(r, 0.004))
    for i in [hips_i] + roots:
        sd[i].use_root = True
    sub = ob.modifiers.new("Sub", "SUBSURF")
    sub.levels = sub.render_levels = 1
    eval_mesh(ob, "Body")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.shade_smooth()
    return ob


MB_K = 1.0 / 0.575  # metaball (stiffness 2, threshold 0.6): a lone element's surface sits at 0.575 x radius


def pitch_quat(a, b):
    """rotation that turns +Y toward the a->b direction (pitch about X, then yaw about Z)"""
    d = (V(b) - V(a)).normalized()
    return V((0, 1, 0)).rotation_difference(d)


MASSES = [  # (centre, semi-axes (x, y, z), aim (a, b) or None, mirrored) - muscle and bone masses over the skeleton
    ((0, -0.05, 0.632), (0.072, 0.13, 0.072), None, False),               # pelvis
    ((0, 0.12, 0.642), (0.112, 0.17, 0.112), None, False),                # belly
    ((0, 0.31, 0.665), (0.138, 0.18, 0.135), None, False),                # chest / flight-muscle mass
    ((0, 0.34, 0.570), (0.060, 0.14, 0.070), None, False),                # sternum keel
    ((0, 0.38, 0.748), (0.068, 0.12, 0.042), None, False),                # notarium hump between the shoulders
    ((0.090, 0.37, 0.635), (0.088, 0.12, 0.090), None, True),             # pectoralis
    ((0.125, 0.44, 0.712), (0.082, 0.08, 0.078), None, True),            # shoulder (deltoid)
    ((0.25, 0.462, 0.724), (0.072, 0.13, 0.068), (SHOULDER, ELBOW), True),  # humerus + its big crest
    ((0.50, 0.462, 0.740), (0.054, 0.15, 0.048), (ELBOW, WRIST), True),   # forearm muscle belly (elbow end)
    ((0.68, 0.432, 0.740), (0.034, 0.12, 0.032), (ELBOW, WRIST), True),   # forearm, wrist end
    ((0.090, -0.11, 0.598), (0.055, 0.13, 0.058), (HIPJ, KNEE), True),    # thigh
    ((0.12, -0.38, 0.580), (0.030, 0.10, 0.030), (KNEE, ANKLE), True),    # shank
    ((0, 0.53, 0.757), (0.128, 0.12, 0.130), None, False),                # neck base
    ((0, 0.62, 0.800), (0.112, 0.10, 0.114), ((0, 0.53, 0.75), (0, 0.72, 0.85)), False),
    ((0, 0.73, 0.858), (0.098, 0.10, 0.100), ((0, 0.62, 0.80), (0, 0.84, 0.905)), False),
    ((0, 0.85, 0.908), (0.086, 0.09, 0.088), ((0, 0.73, 0.858), (0, 0.97, 0.955)), False),
    ((0, 0.955, 0.946), (0.076, 0.08, 0.080), ((0, 0.85, 0.908), (0, 1.04, 0.972)), False),
    ((0, 1.045, 0.976), (0.066, 0.115, 0.074), None, False),              # skull
    ((0, 1.02, 0.928), (0.046, 0.08, 0.040), None, False),                # throat / jaw muscles
    ((0.038, 1.10, 1.004), (0.024, 0.04, 0.020), None, True),             # brow over the eye
    ((0.032, 1.00, 0.985), (0.030, 0.05, 0.040), None, True),             # temporal muscle
]


def build_masses():
    mb = bpy.data.metaballs.new("Masses")
    mb.resolution = mb.render_resolution = 0.007
    mb.threshold = 0.6
    for c, semi, aim, mir in MASSES:
        for side in ((1, -1) if mir else (1,)):
            el = mb.elements.new(type="ELLIPSOID")
            el.co = V((c[0] * side, c[1], c[2]))
            el.radius = MB_K
            el.stiffness = 2.0
            el.size_x, el.size_y, el.size_z = semi
            if aim:
                a, b = V(aim[0]), V(aim[1])
                if side < 0:
                    a, b = mx(a), mx(b)
                el.rotation = pitch_quat(a, b)
    ob = new_object("Masses", mb)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    me.name = "MassesMesh"
    bpy.data.objects.remove(ob)
    bpy.data.metaballs.remove(mb)
    return new_object("MassesMesh", me)


def fuse(name, parts, voxel, tris):
    """union of overlapping closed shells -> one watertight skin (voxel remesh), softened, decimated to budget"""
    body = parts[0]
    with bpy.context.temp_override(active_object=body, object=body, selected_objects=parts,
                                   selected_editable_objects=parts):
        assert bpy.ops.object.join() == {"FINISHED"}
    rm = body.modifiers.new("Voxel", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel
    rm.adaptivity = 0.0
    sm = body.modifiers.new("Soften", "LAPLACIANSMOOTH")
    sm.lambda_factor = 0.6
    sm.iterations = 3
    sm.use_volume_preserve = True
    eval_mesh(body, name)
    now = len(body.data.polygons) * 2
    dec = body.modifiers.new("Budget", "DECIMATE")
    dec.ratio = min(1.0, tris / max(now, 1))
    eval_mesh(body, name)
    body.name = name
    body.data.shade_smooth()
    return body


def loft(name, path, ring=16, sub=1):
    """smooth tube along an x=0 path; each point (pos, half width x, half height)"""
    bm = bmesh.new()
    rings = []
    pts = [V(p) for p, _, _ in path]
    for i, (p, w, h) in enumerate(path):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        s = V((1, 0, 0))
        up = s.cross(t).normalized()
        if up.z < 0:
            up = -up
        r = []
        for k in range(ring):
            a = 2 * math.pi * k / ring
            r.append(bm.verts.new(V(p) + s * (w * math.cos(a)) + up * (h * math.sin(a))))
        rings.append(r)
    for a, b in zip(rings, rings[1:]):
        for k in range(ring):
            bm.faces.new((a[k], a[(k + 1) % ring], b[(k + 1) % ring], b[k]))
    for r, p in ((rings[0], pts[0]), (rings[-1], pts[-1])):
        c = bm.verts.new(sum((v.co for v in r), V()) / len(r))
        for k in range(ring):
            bm.faces.new((r[k], r[(k + 1) % ring], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = new_object(name, me)
    if sub:
        m = ob.modifiers.new("Sub", "SUBSURF")
        m.levels = m.render_levels = sub
        eval_mesh(ob, name)
    ob.data.shade_smooth()
    return ob


def sphere(name, center, r, seg=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = new_object(name, me)
    me.shade_smooth()
    return ob


def cone(bm, base, tip, r, seg=8):
    axis = (tip - base).normalized()
    s = axis.orthogonal().normalized()
    u = axis.cross(s)
    ring = [bm.verts.new(base + (s * math.cos(2 * math.pi * k / seg) + u * math.sin(2 * math.pi * k / seg)) * r)
            for k in range(seg)]
    t = bm.verts.new(tip)
    c = bm.verts.new(base)
    for k in range(seg):
        bm.faces.new((ring[k], ring[(k + 1) % seg], t))
        bm.faces.new((ring[(k + 1) % seg], ring[k], c))


def build_claws():
    bm = bmesh.new()
    for side in (1, -1):
        f = (lambda v: V(v)) if side == 1 else (lambda v: mx(V(v)))
        for dx in (-0.025, 0.0, 0.025):  # three small hand fingers, claws forward-down
            base = f(KNUCKLE + V((dx, 0.06, -0.025)))
            cone(bm, base, base + V((0, 0.07, -0.03)), 0.008)
        for dx in (-0.03, -0.01, 0.01, 0.03):  # four toes
            base = f(TOE + V((dx, -0.02, -0.004)))
            cone(bm, base, base + V((0, -0.06, -0.012)), 0.006)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Claws")
    bm.to_mesh(me)
    bm.free()
    return new_object("Claws", me)


def build_digits():
    """the three small hand fingers in skin, from the knuckle out to the claws"""
    bm = bmesh.new()
    for side in (1, -1):
        f = (lambda v: V(v)) if side == 1 else (lambda v: mx(V(v)))
        for dx in (-0.025, 0.0, 0.025):
            cone(bm, f(KNUCKLE + V((dx * 0.6, -0.02, -0.005))), f(KNUCKLE + V((dx, 0.075, -0.03))), 0.015)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Digits")
    bm.to_mesh(me)
    bm.free()
    ob = new_object("Digits", me)
    me.shade_smooth()
    return ob


def catmull(points, n):
    pts = [points[0]] + points + [points[-1]]
    out = []
    seg = len(points) - 1
    for i in range(n + 1):
        t = i / n * seg
        k = min(int(t), seg - 1)
        u = t - k
        p0, p1, p2, p3 = pts[k], pts[k + 1], pts[k + 2], pts[k + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u +
                          (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return out


def arc_sample(poly, n):
    lens = [0.0]
    for a, b in zip(poly, poly[1:]):
        lens.append(lens[-1] + (b - a).length)
    out = []
    for i in range(n + 1):
        d = lens[-1] * i / n
        k = max(j for j in range(len(lens) - 1) if lens[j] <= d + 1e-9)
        k = min(k, len(poly) - 2)
        t = (d - lens[k]) / max(lens[k + 1] - lens[k], 1e-9)
        out.append((poly[k].lerp(poly[k + 1], t), d / lens[-1]))
    return out


LEAD_BONES = [("WingL1", SHOULDER, ELBOW), ("WingL2", ELBOW, WRIST), ("WingL3", WRIST, KNUCKLE), ("WingL4", KNUCKLE, TIP)]


def build_membrane():
    """brachiopatagium: leading edge along the arm + 4th finger, trailing edge from the tip back to the knee/shank"""
    nu, nv = 40, 10
    lead = arc_sample([SHOULDER, ELBOW, WRIST, KNUCKLE, FINGER_MID, TIP], nu)
    trail_ctrl = [V((0.12, -0.22, 0.598)), V((0.60, -0.30, 0.66)),  # root on the thigh above the knee, not the ankle
                  V((1.25, -0.13, 0.71)), V((2.10, 0.02, 0.735)),
                  V((2.90, 0.08, 0.74)), TIP]
    trail = arc_sample(catmull(trail_ctrl, 60), nu)
    bm = bmesh.new()
    grid, uv = [], []
    for i in range(nu + 1):
        row = []
        L, u = lead[i]
        T, _ = trail[i]
        chord = (T - L).length
        for j in range(nv + 1):
            v = j / nv
            p = L.lerp(T, v)
            # scalloped, slightly cambered sheet
            p = p + V((0, 0, 0.035 * chord * math.sin(math.pi * v)))
            row.append(bm.verts.new(p))
            uv.append((u, v))
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    bm.verts.index_update()
    weights = []
    total = sum((b - a).length for _, a, b in LEAD_BONES)
    bounds, acc = [], 0.0
    for name, a, b in LEAD_BONES:
        l = (b - a).length / total
        bounds.append((name, acc, acc + l))
        acc += l
    # chord bones along the 4th finger: each points aft across the membrane; folding swings them in line with the
    # finger so the outer membrane collapses into a strip instead of standing up as a sail
    lo4, hi4 = bounds[3][1], bounds[3][2]
    stations = []
    # inner chords on the forearm and the hand: folding swings them along the arm so the inner sheet gathers at the
    # forearm instead of hanging as a panel through the legs
    for k, (bi, sfrac, parent) in enumerate(((1, 0.5, "WingL2"), (2, 0.5, "WingL3"))):
        uk = bounds[bi][1] + sfrac * (bounds[bi][2] - bounds[bi][1])
        i = min(range(nu + 1), key=lambda i: abs(lead[i][1] - uk))
        stations.append((uk, f"MemIL{k + 1}"))
        if not any(b[0] == f"MemIL{k + 1}" for b in BONES):
            BONES.append((f"MemIL{k + 1}", lead[i][0].copy(), trail[i][0].copy(), parent, True))
    for k, sfrac in enumerate((0.06, 0.32, 0.58, 0.84)):
        uk = lo4 + sfrac * (hi4 - lo4)
        i = min(range(nu + 1), key=lambda i: abs(lead[i][1] - uk))
        stations.append((uk, f"MemL{k + 1}"))
        if not any(b[0] == f"MemL{k + 1}" for b in BONES):
            BONES.append((f"MemL{k + 1}", lead[i][0].copy(), trail[i][0].copy(), "WingL4", True))

    def station_weights(u):
        if u <= stations[0][0]:
            return {stations[0][1]: 1.0}
        for (ua, na), (ub, nb) in zip(stations, stations[1:]):
            if u <= ub:
                t = (u - ua) / (ub - ua)
                return {na: 1 - t, nb: t}
        # past the last chord the sheet narrows to the tip: hand it back to the finger, or it swings round the chord
        t = min(1.0, (u - stations[-1][0]) / (hi4 - stations[-1][0]))
        return {stations[-1][1]: 1 - t, "WingL4": t}

    for (u, v) in uv:
        lw = {}
        for name, lo, hi in bounds:  # lead bone weights, blended +-0.03 at the joints
            blend = 0.03
            w = min(1.0, max(0.0, (u - lo + blend) / (2 * blend))) * min(1.0, max(0.0, (hi - u + blend) / (2 * blend)))
            if w > 0:
                lw[name] = w
        s = sum(lw.values())
        lw = {k: w / s for k, w in lw.items()}
        body = v * max(0.0, 1.0 - u / 0.55) ** 1.6  # the trailing root belongs to the leg / hips
        w = {k: x * (1 - body) for k, x in lw.items()}
        share = 0.0
        for b in ("WingL2", "WingL3", "WingL4"):
            if b in w:
                share += w[b] * v
                w[b] -= w[b] * v
        for k, x in station_weights(u).items():
            w[k] = w.get(k, 0) + share * x
        for k, x in (("LegL1", 0.6), ("Hips", 0.4)):
            w[k] = w.get(k, 0) + body * x
        weights.append(w)
    me = bpy.data.meshes.new("MembraneL")
    bm.to_mesh(me)
    bm.free()
    ob = new_object("MembraneL", me)
    attr = me.attributes.new("memuv", "FLOAT2", "POINT")
    for i, (u, v) in enumerate(uv):
        attr.data[i].vector = (u, v)
    for i, w in enumerate(weights):
        for k, x in w.items():
            g = ob.vertex_groups.get(k) or ob.vertex_groups.new(name=k)
            g.add([i], x, "REPLACE")
    sol = ob.modifiers.new("Solid", "SOLIDIFY")
    sol.thickness = 0.008
    sol.offset = 0
    eval_mesh(ob, "MembraneL")
    me = ob.data
    me.shade_smooth()
    # right membrane = mirror
    mr = me.copy()
    mr.name = "MembraneR"
    mr.transform(Matrix.Scale(-1, 4, V((1, 0, 0))))
    mr.flip_normals()
    obr = new_object("MembraneR", mr)
    obr.vertex_groups.clear()  # the copied mesh carries the left weights along (groups live on the mesh)
    for g in ob.vertex_groups:
        obr.vertex_groups.new(name=mirror_name(g.name))
    for v in me.vertices:
        for ge in v.groups:
            obr.vertex_groups[mirror_name(ob.vertex_groups[ge.group].name)].add([v.index], ge.weight, "REPLACE")
    return ob, obr


# ---------------------------------------------------------------------------------------------------------------
# weights for the body (nearest bone segments, side-aware, smoothed)
# ---------------------------------------------------------------------------------------------------------------
def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (a + ab * t - p).length


def distance_weights(ob, bones, exclude=(), override=None):
    segs = [(n, h, t) for n, h, t, p, d in bones if d and n not in exclude]
    me = ob.data
    out = []
    for v in me.vertices:
        p = v.co
        cand = []
        for n, h, t in segs:
            if p.x > 0.03 and is_right(n):
                continue
            if p.x < -0.03 and is_left(n):
                continue
            if abs(p.x) <= 0.03 and (is_left(n) or is_right(n)):
                continue
            cand.append((seg_dist(p, h, t), n))
        dmin = min(d for d, _ in cand)
        w = {n: 1.0 / (d + 0.006) ** 4 for d, n in cand if d < dmin + 0.03}
        s = sum(w.values())
        out.append({n: x / s for n, x in w.items()})
    # smooth across edges (twice) so joints bend softly
    nb = [[] for _ in me.vertices]
    for e in me.edges:
        a, b = e.vertices
        nb[a].append(b)
        nb[b].append(a)
    for _ in range(2):
        new = []
        for i, w in enumerate(out):
            acc = dict((k, x * 0.5) for k, x in w.items())
            for j in nb[i]:
                for k, x in out[j].items():
                    acc[k] = acc.get(k, 0) + x * 0.5 / len(nb[i])
            s = sum(acc.values())
            new.append({k: x / s for k, x in acc.items() if x / s > 0.01})
        out = new
    if override:
        for i, v in enumerate(me.vertices):
            o = override(v.co)
            if o:
                out[i] = o
    for i, w in enumerate(out):
        s = sum(w.values())
        for k, x in w.items():
            g = ob.vertex_groups.get(k) or ob.vertex_groups.new(name=k)
            g.add([i], x / s, "REPLACE")


def rigid(ob, groups):
    for i in range(len(ob.data.vertices)):
        x = ob.data.vertices[i].co.x
        for k, w in groups(ob.data.vertices[i].co).items():
            g = ob.vertex_groups.get(k) or ob.vertex_groups.new(name=k)
            g.add([i], w, "REPLACE")


# ---------------------------------------------------------------------------------------------------------------
# materials (matte; only the eyes shine)
# ---------------------------------------------------------------------------------------------------------------
def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def node(mat, kind, loc):
    n = mat.node_tree.nodes.new(kind)
    n.location = loc
    return n


def link(mat, a, b):
    mat.node_tree.links.new(a, b)


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lerp3(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def crest_mask(co):
    """1 inside the crest blade (above the skull, behind the beak base)"""
    if co.y > 1.06:
        return 0.0
    best = min(seg_dist(co, V(a[0]), V(b[0])) - max(a[2], b[2]) for a, b in zip(CREST, CREST[1:]))
    above = smoothstep(0.995, 1.04, co.z + 0.25 * max(0.0, 1.03 - co.y))
    return above * (1.0 - smoothstep(-0.005, 0.02, best))


PAL = {  # linear albedo
    "back": (0.030, 0.025, 0.022), "flank": (0.085, 0.072, 0.062), "belly": (0.30, 0.28, 0.25),
    "neck": (0.20, 0.19, 0.175), "limb": (0.032, 0.030, 0.030), "limb_under": (0.065, 0.060, 0.056),
    "beak": (0.46, 0.37, 0.21), "beak_tip": (0.07, 0.06, 0.05), "culmen": (0.20, 0.15, 0.09),
    "crest_base": (0.42, 0.24, 0.06), "crest": (0.38, 0.045, 0.025), "crest_tip": (0.05, 0.015, 0.012),
    "eye_ring": (0.018, 0.016, 0.016),
}


def paint(co, n):
    """per-vertex albedo + fuzz (pycnofibres) from the REST position and normal: countershaded body, pale neck,
    darker wings/limbs, ochre beak with a dark tip, red crest; alpha = fuzz (0 on beak and crest)"""
    up = max(-1.0, min(1.0, n.z))
    cs = smoothstep(-0.55, 0.45, up)  # 0 belly .. 1 back
    body = lerp3(PAL["belly"], PAL["flank"], smoothstep(0.0, 0.5, cs))
    body = lerp3(body, PAL["back"], smoothstep(0.5, 1.0, cs))
    # head and neck paler (the classic grey-white neck), back of the neck still dark
    neckness = smoothstep(0.48, 0.62, co.y) * (1 - smoothstep(1.06, 1.12, co.y))
    neck = lerp3(PAL["neck"], PAL["back"], smoothstep(0.55, 1.0, cs) * 0.8)
    col = lerp3(body, neck, neckness)
    # limbs: arms (|x| beyond the shoulder) and legs (below the hips) darker, lightly countershaded
    limb = max(smoothstep(0.17, 0.26, abs(co.x)), smoothstep(-0.02, -0.16, co.y) * smoothstep(0.62, 0.55, co.z))
    col = lerp3(col, lerp3(PAL["limb_under"], PAL["limb"], cs), limb)
    fuzz = 1.0 - 0.6 * smoothstep(0.6, 1.3, abs(co.x))
    # beak: ochre keratin, darker culmen ridge, dark tip
    bk = smoothstep(1.08, 1.13, co.y)
    beak = lerp3(PAL["beak"], PAL["culmen"], smoothstep(0.4, 0.9, up) * 0.6)
    beak = lerp3(beak, PAL["beak_tip"], smoothstep(1.62, 1.95, co.y))
    col = lerp3(col, beak, bk)
    fuzz *= 1 - bk
    # crest: yellow-ochre base -> red -> near-black trailing tip
    cm = crest_mask(co)
    t = smoothstep(1.02, 0.45, co.y)
    crest = lerp3(PAL["crest_base"], PAL["crest"], smoothstep(0.0, 0.3, t))
    crest = lerp3(crest, PAL["crest_tip"], smoothstep(0.6, 1.0, t))
    col = lerp3(col, crest, cm)
    fuzz *= 1 - cm
    # dark skin ring round each eye
    for e in (EYE[0], mx(EYE[0])):
        col = lerp3(col, PAL["eye_ring"], 1 - smoothstep(0.022, 0.034, (co - e).length))
    return col + (fuzz,)


def write_paint(ob, rest_only=False):
    me = ob.data
    rest = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    for v in me.vertices:
        rest.data[v.index].vector = v.co
    if rest_only:
        return
    pa = me.attributes.new("paint", "FLOAT_COLOR", "POINT")
    for v in me.vertices:
        pa.data[v.index].color = paint(v.co, v.normal)


def rest_coords(m, loc):
    a = node(m, "ShaderNodeAttribute", loc)
    a.attribute_name = "rest"
    return a.outputs["Vector"]


def mat_skin():
    """painted albedo x fine mottling; pycnofibre fuzz as sheen; bump from the rest position (no swimming)"""
    m = bpy.data.materials.new("Ptera_Skin")
    b = principled(m)
    rest = rest_coords(m, (-1500, 0))
    pa = node(m, "ShaderNodeAttribute", (-1500, 300))
    pa.attribute_name = "paint"
    mott = node(m, "ShaderNodeTexNoise", (-1200, 200))
    mott.inputs["Scale"].default_value = 18.0
    mott.inputs["Detail"].default_value = 6.0
    link(m, rest, mott.inputs["Vector"])
    mr = node(m, "ShaderNodeMapRange", (-1000, 200))
    mr.inputs["To Min"].default_value = 0.78
    mr.inputs["To Max"].default_value = 1.18
    link(m, mott.outputs["Fac"], mr.inputs["Value"])
    mul = node(m, "ShaderNodeVectorMath", (-800, 300))
    mul.operation = "MULTIPLY"
    link(m, pa.outputs["Color"], mul.inputs[0])
    link(m, mr.outputs["Result"], mul.inputs[1])
    link(m, mul.outputs["Vector"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    # fuzz: a soft sheen where the paint alpha says so
    sw = node(m, "ShaderNodeMath", (-800, 0))
    sw.operation = "MULTIPLY"
    link(m, pa.outputs["Alpha"], sw.inputs[0])
    sw.inputs[1].default_value = 0.2
    link(m, sw.outputs[0], b.inputs["Sheen Weight"])
    b.inputs["Sheen Roughness"].default_value = 0.45
    b.inputs["Sheen Tint"].default_value = (0.32, 0.30, 0.28, 1)
    # pycnofibre strands: noise stretched along the body (rest Y) reads as short combed fuzz, in colour and bump
    st = node(m, "ShaderNodeVectorMath", (-1350, -250))
    st.operation = "MULTIPLY"
    link(m, rest, st.inputs[0])
    st.inputs[1].default_value = (420.0, 45.0, 420.0)
    fib = node(m, "ShaderNodeTexNoise", (-1200, -300))
    fib.inputs["Scale"].default_value = 1.0
    fib.inputs["Detail"].default_value = 3.0
    link(m, st.outputs["Vector"], fib.inputs["Vector"])
    fc = node(m, "ShaderNodeMapRange", (-1000, -100))
    fc.inputs["To Min"].default_value = 0.8
    fc.inputs["To Max"].default_value = 1.12
    link(m, fib.outputs["Fac"], fc.inputs["Value"])
    mul2 = node(m, "ShaderNodeVectorMath", (-650, 300))
    mul2.operation = "MULTIPLY"
    link(m, mul.outputs["Vector"], mul2.inputs[0])
    link(m, fc.outputs["Result"], mul2.inputs[1])
    link(m, mul2.outputs["Vector"], b.inputs["Base Color"])
    # skin folds: soft rings across the body / neck axis, broken up so they read as wrinkles, not stripes
    wr = node(m, "ShaderNodeTexWave", (-1200, -550))
    wr.wave_type = "BANDS"
    wr.bands_direction = "Y"
    wr.inputs["Scale"].default_value = 22.0
    wr.inputs["Distortion"].default_value = 6.0
    wr.inputs["Detail"].default_value = 3.0
    link(m, rest, wr.inputs["Vector"])
    cel = node(m, "ShaderNodeTexVoronoi", (-1200, -800))
    cel.inputs["Scale"].default_value = 160.0
    link(m, rest, cel.inputs["Vector"])
    h1 = node(m, "ShaderNodeMath", (-950, -400))
    h1.operation = "MULTIPLY_ADD"
    link(m, wr.outputs["Fac"], h1.inputs[0])
    h1.inputs[1].default_value = 0.5
    link(m, fib.outputs["Fac"], h1.inputs[2])
    h2 = node(m, "ShaderNodeMath", (-850, -500))
    h2.operation = "MULTIPLY_ADD"
    link(m, cel.outputs["Distance"], h2.inputs[0])
    h2.inputs[1].default_value = 0.3
    link(m, h1.outputs[0], h2.inputs[2])
    bump = node(m, "ShaderNodeBump", (-700, -400))
    bump.inputs["Distance"].default_value = 0.003
    bs = node(m, "ShaderNodeMath", (-850, -700))  # wrinkles and fuzz only where the paint says fuzz: beak and crest stay smooth
    bs.operation = "MULTIPLY_ADD"
    link(m, pa.outputs["Alpha"], bs.inputs[0])
    bs.inputs[1].default_value = 0.33
    bs.inputs[2].default_value = 0.04
    link(m, bs.outputs[0], bump.inputs["Strength"])
    link(m, h2.outputs[0], bump.inputs["Height"])
    link(m, bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_membrane():
    """thin wing skin: dark red-brown, fine actinofibril lines along the chord, faint veins, darker trailing margin,
    warm translucency when backlit; all texture on memuv / rest coords so nothing swims"""
    m = bpy.data.materials.new("Ptera_Membrane")
    b = principled(m)
    b.inputs["Roughness"].default_value = 0.78
    b.inputs["Sheen Weight"].default_value = 0.15
    b.inputs["Sheen Roughness"].default_value = 0.5
    attr = node(m, "ShaderNodeAttribute", (-1600, 200))
    attr.attribute_name = "memuv"
    sep = node(m, "ShaderNodeSeparateXYZ", (-1400, 200))
    link(m, attr.outputs["Vector"], sep.inputs["Vector"])
    rest = rest_coords(m, (-1600, -300))
    # base colour across the chord: dark at the arm, warmer mid-sheet, darker again at the trailing margin
    ramp = node(m, "ShaderNodeValToRGB", (-1100, 400))
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.06, 0.026, 0.020, 1)
    e[1].position, e[1].color = 1.0, (0.07, 0.022, 0.018, 1)
    mid = e.new(0.45)
    mid.color = (0.25, 0.060, 0.036, 1)   # the concept's rich red-brown
    mid2 = e.new(0.85)
    mid2.color = (0.19, 0.045, 0.030, 1)
    link(m, sep.outputs["Y"], ramp.inputs["Fac"])
    # actinofibrils: very fine lines of constant span (u), slightly wavy
    fib = node(m, "ShaderNodeTexWave", (-1100, 100))
    fib.wave_type = "BANDS"
    fib.bands_direction = "X"
    fib.inputs["Scale"].default_value = 140.0
    fib.inputs["Distortion"].default_value = 0.6
    fib.inputs["Detail"].default_value = 1.0
    comb = node(m, "ShaderNodeCombineXYZ", (-1250, 100))
    link(m, sep.outputs["X"], comb.inputs["X"])
    link(m, sep.outputs["Y"], comb.inputs["Y"])
    link(m, comb.outputs["Vector"], fib.inputs["Vector"])
    fr = node(m, "ShaderNodeMapRange", (-900, 100))
    fr.inputs["To Min"].default_value = 0.72
    fr.inputs["To Max"].default_value = 1.0
    link(m, fib.outputs["Fac"], fr.inputs["Value"])
    # veins: thin dark branching lines (ridged noise), sparse
    vn = node(m, "ShaderNodeTexNoise", (-1100, -150))
    vn.inputs["Scale"].default_value = 7.0
    vn.inputs["Detail"].default_value = 3.0
    link(m, rest, vn.inputs["Vector"])
    vr = node(m, "ShaderNodeMapRange", (-900, -150))
    vr.inputs["To Min"].default_value = 0.8
    vr.inputs["To Max"].default_value = 1.0
    vr.clamp = True
    dist = node(m, "ShaderNodeMath", (-1000, -300))
    dist.operation = "ABSOLUTE"
    sub = node(m, "ShaderNodeMath", (-1050, -300))
    sub.operation = "SUBTRACT"
    link(m, vn.outputs["Fac"], sub.inputs[0])
    sub.inputs[1].default_value = 0.5
    link(m, sub.outputs[0], dist.inputs[0])
    vr.inputs["From Min"].default_value = 0.0
    vr.inputs["From Max"].default_value = 0.008
    link(m, dist.outputs[0], vr.inputs["Value"])
    # mottling
    mo = node(m, "ShaderNodeTexNoise", (-1100, -450))
    mo.inputs["Scale"].default_value = 3.0
    mo.inputs["Detail"].default_value = 5.0
    link(m, rest, mo.inputs["Vector"])
    mr = node(m, "ShaderNodeMapRange", (-900, -450))
    mr.inputs["To Min"].default_value = 0.8
    mr.inputs["To Max"].default_value = 1.2
    link(m, mo.outputs["Fac"], mr.inputs["Value"])
    f1 = node(m, "ShaderNodeMath", (-700, 0))
    f1.operation = "MULTIPLY"
    link(m, fr.outputs["Result"], f1.inputs[0])
    link(m, vr.outputs["Result"], f1.inputs[1])
    f2 = node(m, "ShaderNodeMath", (-600, -100))
    f2.operation = "MULTIPLY"
    link(m, f1.outputs[0], f2.inputs[0])
    link(m, mr.outputs["Result"], f2.inputs[1])
    col = node(m, "ShaderNodeVectorMath", (-450, 300))
    col.operation = "SCALE"
    link(m, ramp.outputs["Color"], col.inputs[0])
    link(m, f2.outputs[0], col.inputs["Scale"])
    link(m, col.outputs["Vector"], b.inputs["Base Color"])
    # backlit: translucent layer, warmer and brighter than the surface colour
    warm = node(m, "ShaderNodeVectorMath", (-250, -250))
    warm.operation = "MULTIPLY"
    link(m, col.outputs["Vector"], warm.inputs[0])
    warm.inputs[1].default_value = (2.6, 1.6, 1.2)
    tr = node(m, "ShaderNodeBsdfTranslucent", (-50, -250))
    link(m, warm.outputs["Vector"], tr.inputs["Color"])
    ms = node(m, "ShaderNodeMixShader", (250, 0))
    ms.inputs["Fac"].default_value = 0.4
    out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
    link(m, b.outputs["BSDF"], ms.inputs[1])
    link(m, tr.outputs["BSDF"], ms.inputs[2])
    link(m, ms.outputs["Shader"], out.inputs["Surface"])
    # bump: the fibres + fine wrinkles
    wr = node(m, "ShaderNodeTexNoise", (-900, -650))
    wr.inputs["Scale"].default_value = 90.0
    wr.inputs["Detail"].default_value = 4.0
    link(m, rest, wr.inputs["Vector"])
    hb = node(m, "ShaderNodeMath", (-650, -600))
    hb.operation = "MULTIPLY_ADD"
    link(m, fib.outputs["Fac"], hb.inputs[0])
    hb.inputs[1].default_value = 0.5
    link(m, wr.outputs["Fac"], hb.inputs[2])
    bump = node(m, "ShaderNodeBump", (-400, -600))
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.0015
    link(m, hb.outputs[0], bump.inputs["Height"])
    link(m, bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_flat(name, color, rough):
    m = bpy.data.materials.new(name)
    b = principled(m)
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    return m


def mat_eye():
    m = bpy.data.materials.new("Ptera_Eye")
    b = principled(m)
    b.inputs["Base Color"].default_value = (0.07, 0.03, 0.008, 1)  # deep amber iris under a wet coat
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    return m


# ---------------------------------------------------------------------------------------------------------------
# rig
# ---------------------------------------------------------------------------------------------------------------
def build_rig():
    arm = bpy.data.armatures.new("Rig")
    ob = new_object("Rig", arm)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for n, h, t, p, d in all_bones():
        b = arm.edit_bones.new(n)
        b.head, b.tail = h, t
        b.align_roll(V((0, 0, 1)) if abs((t - h).normalized().z) < 0.9 else V((0, 1, 0)))
        b.use_deform = d
        eb[n] = b
    for n, h, t, p, d in all_bones():
        if p:
            eb[n].parent = eb[p]
            eb[n].use_connect = (eb[n].head - eb[p].tail).length < 1e-4 and not n.startswith("Hand")
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.display_type = "OCTAHEDRAL"
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for s in "LR":
        k = lambda n: n if s == "L" else mirror_name(n)
        c = ob.pose.bones[k("WingL3")].constraints.new("IK")
        c.name = "IK"
        c.target, c.subtarget = ob, k("IK_HandL")
        c.pole_target, c.pole_subtarget = ob, k("Pole_ElbowL")
        c.chain_count = 3
        ob.pose.bones[k("WingL3")].ik_stiffness_x = ob.pose.bones[k("WingL3")].ik_stiffness_z = 0.95
        ob.pose.bones[k("WingL3")].ik_stiffness_y = 0.95
        ob.pose.bones[k("WingL2")].ik_stiffness_y = 0.6
        c = ob.pose.bones[k("WingL4")].constraints.new("DAMPED_TRACK")
        c.name = "Fold"
        c.target, c.subtarget = ob, k("Aim_FingerL")
        for m in ("MemIL1", "MemIL2"):  # folded inner sheet: its chords point down the flank at the knee
            c = ob.pose.bones[k(m)].constraints.new("DAMPED_TRACK")
            c.name = "Fold"
            c.target, c.subtarget = ob, k("LegL1")
            c.head_tail = 1.0
        c = ob.pose.bones[k("LegL2")].constraints.new("IK")
        c.name = "IK"
        c.target, c.subtarget = ob, k("IK_FootL")
        c.pole_target, c.pole_subtarget = ob, k("Pole_KneeL")
        c.chain_count = 2
        for bone, tgt in (("HandL", "IK_HandL"), ("FootL", "IK_FootL")):
            c = ob.pose.bones[k(bone)].constraints.new("COPY_ROTATION")
            c.name = "Plant"
            c.target, c.subtarget = ob, k(tgt)
    # bone collections
    deform = arm.collections.new("Deform")
    ctrl = arm.collections.new("Controls")
    for b in arm.bones:
        (deform if b.use_deform else ctrl).assign(b)
    return ob


def tune_poles(rig):
    """pick each IK chain's pole angle so the elbow / knee really points at its pole bone (stance pose)"""
    apply_pose(rig, stance(0.0))
    for s in "LR":
        k = lambda n: n if s == "L" else mirror_name(n)
        for chain, mid in (("WingL3", "WingL2"), ("LegL2", "LegL2")):
            c = rig.pose.bones[k(chain)].constraints["IK"]
            best = None
            for ang in range(-180, 180, 15):
                c.pole_angle = math.radians(ang)
                bpy.context.view_layer.update()
                pole = rig.pose.bones[c.pole_subtarget].head
                joint = rig.pose.bones[k(mid)].head
                root = rig.pose.bones[k("WingL1" if chain == "WingL3" else "LegL1")].head
                end = rig.pose.bones[k(chain)].tail
                axis = (end - root).normalized()
                j = joint - root
                j -= axis * j.dot(axis)
                q = pole - root
                q -= axis * q.dot(axis)
                score = j.normalized().dot(q.normalized())
                if best is None or score > best[0]:
                    best = (score, ang)
            c.pole_angle = math.radians(best[1])
            print("pole", k(chain), best)


# ---------------------------------------------------------------------------------------------------------------
# posing: rotations are given about ARMATURE axes in the bone's rest frame (parent motion carries children)
# ---------------------------------------------------------------------------------------------------------------
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
REST = {}


def rest_frames(rig):
    REST.clear()
    for b in rig.data.bones:
        REST[b.name] = (b.matrix_local.to_3x3(), b.head_local.copy())


def local_quat(name, rots):
    R = REST[name][0]
    q = Quaternion()
    for axis, deg in rots:
        q = Quaternion(axis, math.radians(deg)) @ q
    return (R.inverted() @ q.to_matrix() @ R).to_quaternion()


def mirror_rots(rots):
    return [(V((a.x, -a.y, -a.z)), d) for a, d in rots]


class Pose:
    def __init__(self):
        self.rot = {}     # bone -> [(axis, deg)]
        self.loc = {}     # bone -> armature-space offset
        self.pos = {}     # control bone -> armature-space position (relative to Root's rest = origin)
        self.infl = {"Wing": 1.0, "Leg": 1.0, "Finger": 1.0}

    def r(self, bone, *rots, mirror=True):
        self.rot.setdefault(bone, []).extend(rots)
        if mirror and is_left(bone):
            self.rot.setdefault(mirror_name(bone), []).extend(mirror_rots(rots))
        return self

    def p(self, bone, pos, mirror=True):
        self.pos[bone] = V(pos)
        if mirror and is_left(bone):
            self.pos[mirror_name(bone)] = mx(V(pos))
        return self


def lerp_pose(a, b, t):
    """blend two poses: rotations by slerp of the resulting quats, positions linearly"""
    out = Pose()
    out._q = {}
    names = set(a.rot) | set(b.rot)
    for n in names:
        qa = local_quat(n, a.rot.get(n, []))
        qb = local_quat(n, b.rot.get(n, []))
        out._q[n] = qa.slerp(qb, t)
    for n in set(a.loc) | set(b.loc):
        out.loc[n] = a.loc.get(n, V()).lerp(b.loc.get(n, V()), t)
    for n in set(a.pos) | set(b.pos):
        pa = a.pos.get(n, REST[n][1])
        pb = b.pos.get(n, REST[n][1])
        out.pos[n] = pa.lerp(pb, t)
    for k in out.infl:
        out.infl[k] = a.infl[k] + (b.infl[k] - a.infl[k]) * t
    return out


def apply_pose(rig, pose, frame=None):
    q = getattr(pose, "_q", None) or {n: local_quat(n, r) for n, r in pose.rot.items()}
    for pb in rig.pose.bones:
        pb.rotation_quaternion = q.get(pb.name, Quaternion())
        pb.location = V()
    for n, off in pose.loc.items():
        rig.pose.bones[n].location = REST[n][0].inverted() @ off
    for n, p in pose.pos.items():
        R, h = REST[n]
        rig.pose.bones[n].location = R.inverted() @ (p - h)
    for s in "LR":
        k = lambda n: n if s == "L" else mirror_name(n)
        rig.pose.bones[k("WingL3")].constraints["IK"].influence = pose.infl["Wing"]
        rig.pose.bones[k("HandL")].constraints["Plant"].influence = pose.infl["Wing"]
        rig.pose.bones[k("LegL2")].constraints["IK"].influence = pose.infl["Leg"]
        rig.pose.bones[k("WingL4")].constraints["Fold"].influence = pose.infl["Finger"]
        for m in ("MemIL1", "MemIL2"):
            rig.pose.bones[k(m)].constraints["Fold"].influence = pose.infl["Finger"]
        rig.pose.bones[k("FootL")].constraints["Plant"].influence = pose.infl["Leg"]
    if frame is not None:
        for pb in rig.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=frame, group=pb.name)
            pb.keyframe_insert("location", frame=frame, group=pb.name)
        for s in "LR":
            k = lambda n: n if s == "L" else mirror_name(n)
            for bone, con in (("WingL3", "IK"), ("HandL", "Plant"), ("LegL2", "IK"), ("FootL", "Plant"), ("WingL4", "Fold"),
                              ("MemIL1", "Fold"), ("MemIL2", "Fold")):
                rig.pose.bones[k(bone)].constraints[con].keyframe_insert("influence", frame=frame)


# ---------------------------------------------------------------------------------------------------------------
# the poses
# ---------------------------------------------------------------------------------------------------------------
HAND_STANCE = V((0.40, 0.80, 0.012))   # wing knuckle on the ground, forward and out
FOOT_STANCE = V((0.13, -0.10, 0.022))  # ankle above the ground
BODY_PITCH = 24.0
HIPS_DROP = -0.17
FOLD = -163.0  # the 4th finger folded back along the arm
MEM_FOLD = 80.0  # each membrane chord swung in line with the finger, toward the tip (stays off the ground)


def foot_turn():  # the IK foot target turned to point forward, flat
    return [(Z, 180.0)]


def stance(t, breathe=0.0):
    p = Pose()
    p.loc["Hips"] = V((0, 0, HIPS_DROP))
    p.r("Hips", (X, BODY_PITCH), mirror=False)
    p.r("Spine1", (X, -2 + breathe), mirror=False).r("Spine2", (X, 3 - breathe), mirror=False)
    p.r("Neck1", (X, 24), mirror=False).r("Neck2", (X, -10), mirror=False).r("Neck3", (X, -24), mirror=False)
    p.r("Head", (X, -16), mirror=False)
    p.r("Tail1", (X, -6), mirror=False).r("Tail2", (X, 4), mirror=False)
    p.r("WingL4", (Z, FOLD), (Y, -8))
    for k in range(1, 5):
        p.r(f"MemL{k}", (Z, MEM_FOLD))
    p.p("IK_HandL", HAND_STANCE)
    p.p("IK_FootL", FOOT_STANCE)
    p.r("IK_FootL", *foot_turn())
    p.infl = {"Wing": 1.0, "Leg": 1.0, "Finger": 1.0}
    return p


def flight(up=0.0, sweep=0.0, fold=0.0, twist=0.0, legs=0.0):
    """spread wings (the rest pose) with a stroke angle (+ = up), sweep (+ = forward), partial fold, finger twist"""
    p = Pose()
    p.r("WingL1", (Y, -up), (Z, sweep))
    p.r("WingL2", (Z, -fold * 0.5))
    p.r("WingL3", (Z, fold * 0.9))
    p.r("WingL4", (Z, -fold * 0.6), (Y, -up * 0.35), (X, twist))
    p.r("LegL1", (X, legs))
    p.r("Tail1", (X, 2), mirror=False)
    p.infl = {"Wing": 0.0, "Leg": 0.0, "Finger": 0.0}
    return p


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------------------------
# clips: each returns (frames, loop, root_motion, fn(frame) -> Pose, root(frame) -> Vector)
# ---------------------------------------------------------------------------------------------------------------
TAU = 2 * math.pi
FLY_Z = 1.7


def clip_idle():
    n = 90

    def f(i):
        t = i / n
        br = 1.4 * math.sin(TAU * 2 * t)
        p = stance(t, br)
        p.loc["Hips"] = V((0, 0, HIPS_DROP + 0.006 * math.sin(TAU * 2 * t)))
        look = 28 * math.sin(TAU * t) + 8 * math.sin(TAU * 3 * t + 1)
        tilt = 6 * math.sin(TAU * 2 * t + 0.6)
        p.r("Neck2", (Z, look * 0.3), mirror=False).r("Neck3", (Z, look * 0.35), mirror=False)
        p.r("Head", (Z, look * 0.35), (Y, tilt), mirror=False)
        jaw = smooth((math.sin(TAU * t - 1.2) - 0.75) / 0.25)
        p.r("Jaw", (X, -10 * jaw), mirror=False)
        # wing fold shuffle: the folded finger resettles, left then right
        shL = 5 * math.sin(TAU * t) ** 3
        p.rot["WingL4"] = p.rot["WingL4"] + [(Y, shL)]
        p.rot["WingR4"] = p.rot["WingR4"] + mirror_rots([(Y, 5 * math.sin(TAU * t + 2.0) ** 3)])
        p.r("Tail1", (Z, 4 * math.sin(TAU * t)), mirror=False)
        return p
    return n, True, None, f, lambda i: V()


def gait(n, speed, duty, phases, lift, stride_scale, bob, pitch_amp, roll_amp, sway):
    T = n / FPS
    E = speed * duty * T  # local excursion while planted == ground speed * stance time

    def foot(phase, center, h):
        if phase < duty:
            s = phase / duty
            return V((0, E / 2 - E * s, 0)) + center, 0.0
        s = (phase - duty) / (1 - duty)
        sm = s - math.sin(TAU * s) / TAU  # ease in/out of the swing
        return V((0, -E / 2 + E * sm, h * math.sin(math.pi * s))) + center, s

    def f(i):
        t = i / n
        p = stance(t)
        hand = {}
        for limb, ph in phases.items():
            phase = (t - ph) % 1.0
            if limb.startswith("Hand"):
                pos, s = foot(phase, HAND_STANCE if limb == "HandL" else mx(HAND_STANCE), lift[0])
                p.pos["IK_" + limb] = pos
            else:
                pos, s = foot(phase, FOOT_STANCE if limb == "FootL" else mx(FOOT_STANCE), lift[1])
                p.pos["IK_" + limb] = pos
                toe = -35 * math.sin(math.pi * s) if s > 0 else 0
                p.rot["IK_" + limb] = foot_turn() + [(X, toe)]
        p.loc["Hips"] = V((0, 0, HIPS_DROP + bob * math.cos(2 * TAU * t)))
        p.rot["Hips"] = [(X, BODY_PITCH + pitch_amp * math.sin(2 * TAU * t)), (Y, roll_amp * math.sin(TAU * t)),
                         (Z, sway * math.sin(TAU * t))]
        p.r("Neck1", (Z, -sway * 0.8 * math.sin(TAU * t)), (X, -pitch_amp * 0.6 * math.sin(2 * TAU * t)), mirror=False)
        p.r("Head", (X, pitch_amp * 0.5 * math.sin(2 * TAU * t + 0.5)), mirror=False)
        p.r("Tail1", (Z, -sway * 1.2 * math.sin(TAU * t + 0.6)), mirror=False)
        p.rot["WingL4"] = p.rot["WingL4"] + [(Y, 3 * math.sin(TAU * t))]
        p.rot["WingR4"] = p.rot["WingR4"] + [(Y, -3 * math.sin(TAU * t))]
        return p
    return f, (lambda i: V((0, speed * i / FPS, 0)))


def clip_walk():
    n = 40
    f, root = gait(n, speed=0.8, duty=0.68, phases={"FootL": 0.0, "HandL": 0.22, "FootR": 0.5, "HandR": 0.72},
                   lift=(0.11, 0.07), stride_scale=1, bob=0.012, pitch_amp=1.5, roll_amp=2.5, sway=4)
    return n, True, "y", f, root


def clip_run():
    n = 20
    f, root = gait(n, speed=2.6, duty=0.42, phases={"HandL": 0.0, "HandR": 0.08, "FootL": 0.5, "FootR": 0.56},
                   lift=(0.20, 0.13), stride_scale=1, bob=0.035, pitch_amp=5.0, roll_amp=2.0, sway=2)

    def g(i):
        p = f(i)
        p.loc["Hips"] = p.loc["Hips"] + V((0, 0, 0.04))
        p.rot["Neck1"] = p.rot.get("Neck1", []) + [(X, -10)]
        p.rot["Head"] = p.rot.get("Head", []) + [(X, 6)]
        return p
    return n, True, "y", g, root


def flap_pose(t, amp=38.0):
    """powered stroke: down fast and straight, up with the hand folded in"""
    c = math.cos(TAU * t)
    up = amp * c + 6
    upstroke = max(0.0, math.sin(TAU * t))  # 0..1 while the wing rises (t in 0..0.5 after the bottom)
    up = amp * math.cos(TAU * t) + 6
    rising = max(0.0, -math.sin(TAU * t))
    fold = 34 * rising
    p = flight(up=up, sweep=-6 * rising + 4 * (1 - rising), fold=fold, twist=-8 * math.sin(TAU * t))
    p.r("WingL4", (Y, -10 * math.sin(TAU * t - 0.9)))  # the finger lags the stroke
    p.loc["Hips"] = V((0, 0, -0.07 * math.cos(TAU * t + 0.3)))
    p.r("Hips", (X, 3 * math.sin(TAU * t)), mirror=False)
    p.r("Neck1", (X, -3 * math.sin(TAU * t)), mirror=False)
    p.r("Head", (X, 2 * math.sin(TAU * t + 0.4)), mirror=False)
    p.r("LegL1", (X, 4 * math.sin(TAU * t - 1.0)))
    return p


def clip_flap():
    n = 22
    return n, True, None, (lambda i: flap_pose(i / n)), (lambda i: V((0, 0, FLY_Z)))


def clip_glide():
    n = 90

    def f(i):
        t = i / n
        bank = 5 * math.sin(TAU * t)
        p = flight(up=7 + 2 * math.sin(TAU * 2 * t), sweep=1.5 * math.sin(TAU * t + 1), twist=3 * math.sin(TAU * 2 * t))
        p.r("Hips", (Y, bank), (X, 1.5 * math.sin(TAU * 2 * t)), mirror=False)
        p.r("Neck2", (Z, -bank * 1.5), mirror=False).r("Head", (Z, 10 * math.sin(TAU * t + 0.5)), (Y, -bank), mirror=False)
        p.loc["Hips"] = V((0, 0, 0.03 * math.sin(TAU * 2 * t)))
        return p
    return n, True, None, f, (lambda i: V((0, 0, FLY_Z)))


def dive_pose(t):
    p = flight(up=12, sweep=-52, fold=62, twist=-6 + 2.5 * math.sin(TAU * 4 * t))
    p.rot["WingL1"] = p.rot["WingL1"] + [(X, -8)]
    p.rot["WingR1"] = p.rot["WingR1"] + [(X, -8)]
    p.rot["WingL4"] = p.rot["WingL4"] + [(Z, -40), (Y, 1.5 * math.sin(TAU * 4 * t))]
    p.rot["WingR4"] = p.rot["WingR4"] + mirror_rots([(Z, -40), (Y, 1.5 * math.sin(TAU * 4 * t + 0.7))])
    p.r("Hips", (X, -34 + 1.2 * math.sin(TAU * 2 * t)), mirror=False)
    p.r("Neck1", (X, 10), mirror=False).r("Neck3", (X, 6), mirror=False).r("Head", (X, 4), mirror=False)
    p.r("LegL1", (X, -6))
    p.loc["Hips"] = V((0, 0, 0.015 * math.sin(TAU * 4 * t)))
    return p


def clip_dive():
    n = 40
    return n, True, None, (lambda i: dive_pose(i / n)), (lambda i: V((0, 0, FLY_Z)))


def clip_takeoff():
    """crouch, then the quad launch: the arms vault the body up off the wing knuckles, wings open, first strokes"""
    n = 66

    def f(i):
        if i <= 14:  # settle and crouch
            s = smooth(i / 14)
            p = stance(0)
            p.loc["Hips"] = V((0, 0, HIPS_DROP - 0.09 * s))
            p.rot["Hips"] = [(X, BODY_PITCH + 6 * s)]
            p.r("Neck1", (X, -12 * s), mirror=False)
            return p
        if i <= 24:  # vault: hands still planted, body thrown up and forward
            s = smooth((i - 14) / 10)
            a = stance(0)
            a.loc["Hips"] = V((0, 0, HIPS_DROP - 0.09))
            a.rot["Hips"] = [(X, BODY_PITCH + 6)]
            a.r("Neck1", (X, -12), mirror=False)
            b = stance(0)
            b.loc["Hips"] = V((0, 0, HIPS_DROP + 0.05))
            b.rot["Hips"] = [(X, BODY_PITCH + 14)]
            b.r("Neck1", (X, -18), mirror=False)
            b.p("IK_FootL", FOOT_STANCE + V((0, -0.06, 0.06)))
            return lerp_pose(a, b, s)
        if i <= 36:  # airborne: IK fades out, wings unfold to the top of the first stroke
            s = smooth((i - 24) / 12)
            a = stance(0)
            a.loc["Hips"] = V((0, 0, HIPS_DROP + 0.05))
            a.rot["Hips"] = [(X, BODY_PITCH + 14)]
            a.p("IK_FootL", FOOT_STANCE + V((0, -0.06, 0.06)))
            b = flap_pose(0.0, amp=44)
            b.r("Hips", (X, 18), mirror=False)
            return lerp_pose(a, b, s)
        s = smooth((i - 36) / 30)  # first strokes, the body levels out
        ph = (i - 36) / 18
        p = flap_pose(ph % 1.0, amp=44)
        p.r("Hips", (X, 18 * (1 - s)), mirror=False)
        return p

    def root(i):
        if i <= 16:
            return V()
        s = (i - 16) / (n - 16)
        return V((0, 1.9 * s, FLY_Z * (1 - (1 - s) ** 2.2)))
    return n, False, None, f, root


def clip_land():
    """glide in, flare (wings forward and up, legs forward), touch down on the feet, hands down, fold"""
    n = 72

    def f(i):
        if i <= 22:
            s = smooth(i / 22)
            a = flight(up=8, sweep=0)
            b = flight(up=30, sweep=22, fold=8, legs=55)
            b.r("Hips", (X, 38), mirror=False)
            b.r("Neck1", (X, -20), mirror=False).r("Head", (X, -12), mirror=False)
            return lerp_pose(a, b, s)
        if i <= 30:  # feet reach the ground while the wings fold up high, still clear of the ground
            s = smooth((i - 22) / 8)
            a = flare()
            b = folded_high()
            return lerp_pose(a, b, s)
        if i <= 40:  # forelimbs come down from the folded-high pose onto the knuckles
            s = smooth((i - 30) / 10)
            return lerp_pose(folded_high(), touch(), s)
        s = smooth((i - 40) / 22)  # hands plant, body settles, wing fingers fold back
        return lerp_pose(touch(), stance(0), s)

    def flare():
        a = flight(up=30, sweep=22, fold=8, legs=55)
        a.r("Hips", (X, 38), mirror=False)
        a.r("Neck1", (X, -20), mirror=False).r("Head", (X, -12), mirror=False)
        return a

    def folded_high():
        b = flight(up=55, sweep=-5, fold=85, legs=30)
        b.r("Hips", (X, 26), mirror=False)
        b.r("Neck1", (X, -16), mirror=False).r("Head", (X, -8), mirror=False)
        b.infl["Finger"] = 1.0  # the wing finger folds back along the forearm while still airborne
        return b

    def touch():
        b = stance(0)
        b.rot["Hips"] = [(X, BODY_PITCH + 16)]
        b.p("IK_HandL", HAND_STANCE + V((0, 0.12, 0.10)))
        return b

    def root(i):
        s = min(1.0, i / 30)
        z = FLY_Z * (1 - smooth(s)) ** 1.3
        y = 2.4 * (1 - (1 - s) ** 2) if i <= 30 else 2.4
        return V((0, y - 2.4, z))
    return n, False, None, f, root


CLIPS = {"Idle": clip_idle, "Walk": clip_walk, "Run": clip_run, "TakeOff": clip_takeoff, "Flap": clip_flap,
         "Glide": clip_glide, "Dive": clip_dive, "Land": clip_land}


def build_actions(rig):
    rig.animation_data_create()
    info = {}
    for name, fn in CLIPS.items():
        n, loop, rm, f, root = fn()
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        rig.animation_data.action = act
        for i in range(n + 1):
            pose = f(i)
            pose.pos["Root"] = root(i)
            apply_pose(rig, pose, frame=i + 1)
        for cb in channelbags(act):
            for fc in cb.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = "LINEAR"
        act["frames"] = n
        act["loop"] = loop
        act["root_motion"] = rm or ""
        act.frame_range = (1, n + 1)
        info[name] = (n, loop)
    rig.animation_data.action = bpy.data.actions["Idle"]
    return info


def channelbags(act):
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            out.extend(strip.channelbags)
    return out


# ---------------------------------------------------------------------------------------------------------------
# studio
# ---------------------------------------------------------------------------------------------------------------
def build_studio(rig):
    sc = bpy.context.scene
    # cyclorama: floor running along Y, curving up behind (-X) the creature
    prof = []
    for k in range(12):
        prof.append((40 - k * 4, 0.0))
    R = 5.0
    for k in range(13):
        a = math.pi / 2 * k / 12
        prof.append((-6 - R * math.sin(a), R - R * math.cos(a)))
    prof.append((-11, 30))
    bm = bmesh.new()
    rows = []
    for y in range(-30, 61, 3):
        rows.append([bm.verts.new((x, y, z)) for x, z in prof])
    for a, b in zip(rows, rows[1:]):
        for k in range(len(prof) - 1):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    me = bpy.data.meshes.new("Cyclorama")
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    cyc = new_object("Cyclorama", me)
    m = bpy.data.materials.new("Studio_Floor")
    b = principled(m)
    b.inputs["Roughness"].default_value = 0.9
    tc = node(m, "ShaderNodeTexCoord", (-900, 0))
    noi = node(m, "ShaderNodeTexNoise", (-700, 0))
    noi.inputs["Scale"].default_value = 1.6
    link(m, tc.outputs["Object"], noi.inputs["Vector"])
    ramp = node(m, "ShaderNodeValToRGB", (-450, 0))
    ramp.color_ramp.elements[0].color = (0.30, 0.31, 0.32, 1)
    ramp.color_ramp.elements[1].color = (0.40, 0.41, 0.42, 1)
    link(m, noi.outputs["Fac"], ramp.inputs["Fac"])
    link(m, ramp.outputs["Color"], b.inputs["Base Color"])
    cyc.data.materials.append(m)

    def light(name, kind, loc, rot, energy, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, kind)
        ld.energy = energy
        ld.color = color
        if kind == "AREA":
            ld.size = size
        else:
            ld.angle = math.radians(size)
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = [math.radians(a) for a in rot]
        return lo
    rigs = bpy.data.objects.new("LightRig", None)
    sc.collection.objects.link(rigs)
    key = light("Key", "SUN", (0, 0, 10), (42, 0, 125), 4.0, 4.0, (1.0, 0.93, 0.82))
    fill = light("Fill", "AREA", (6, 5, 3), (70, 0, 130), 420, 6.0, (0.80, 0.88, 1.0))
    rim = light("Rim", "AREA", (-4, -4, 4), (-60, 0, 45), 1500, 3.0, (1.0, 0.92, 0.85))
    for lo in (fill, rim):
        lo.parent = rigs
    world = bpy.data.worlds.new("Studio")
    sc.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.55, 0.57, 0.6, 1)
    bg.inputs["Strength"].default_value = 0.25
    # camera rig follows the Root bone
    follow = bpy.data.objects.new("CamFollow", None)
    sc.collection.objects.link(follow)
    c = follow.constraints.new("COPY_LOCATION")
    c.target, c.subtarget = rig, "Root"
    rigs.parent = follow
    aim = bpy.data.objects.new("CamAim", None)
    sc.collection.objects.link(aim)
    aim.parent = follow
    cd = bpy.data.cameras.new("Cam")
    cd.lens = 50
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    cam.parent = follow
    t = cam.constraints.new("TRACK_TO")
    t.target = aim
    sc.camera = cam
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError as e:
        print(e)
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.fps = FPS
    sc.eevee.taa_render_samples = 48
    sc.eevee.use_shadows = True
    try:  # ray-traced occlusion and bounce: contact shading in the folds (the flat "clay" look was its absence)
        sc.eevee.use_raytracing = True
        sc.eevee.ray_tracing_options.resolution_scale = "2"
        sc.eevee.fast_gi_method = "GLOBAL_ILLUMINATION"
    except (AttributeError, TypeError) as e:
        print("raytrace", e)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = -1.0
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError as e:
        print(e)


FRAMING = {  # camera offset from Root, aim offset from Root
    "ground": (V((3.6, 3.4, 1.55)), V((0, 0.35, 0.62))),
    "air": (V((8.6, 8.6, 3.4)), V((0, 0.1, 0.75))),  # the whole 7 m span stays in frame
}


# ---------------------------------------------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------------------------------------------
def build():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    sc = bpy.context.scene
    sc.render.fps = FPS
    # body: limb/spine skeleton (Skin) + muscle masses (metaballs) + beak + crest + hand digits, fused into one skin
    core = build_body()
    masses = build_masses()
    beak = loft("Beak", BEAK)
    crest = loft("Crest", CREST, ring=14)
    digits = build_digits()
    body = fuse("Body", [core, masses, beak, crest, digits], voxel=0.0042, tris=12500)
    jaw = loft("Jaw", JAW)
    eyes = [sphere("EyeL", EYE[0], EYE[1]), sphere("EyeR", mx(EYE[0]), EYE[1])]
    claws = build_claws()
    memL, memR = build_membrane()
    bones = all_bones()

    def head_rigid(co):  # beak and crest ride the skull rigidly (nearest-bone would hand the crest to the neck)
        return {"Head": 1.0} if co.y > 1.07 or crest_mask(co) > 0.5 else None
    distance_weights(body, bones, exclude=("Jaw",) + tuple(f"Mem{s}{k}" for s in "LR" for k in range(1, 5)) + tuple(f"MemI{s}{k}" for s in "LR" for k in (1, 2)),
                     override=head_rigid)
    rigid(jaw, lambda co: {"Jaw": 1.0})
    for e in eyes:
        rigid(e, lambda co: {"Head": 1.0})
    rigid(claws, lambda co: {(("HandL" if co.x > 0 else "HandR") if co.y > 0.2 else ("FootL" if co.x > 0 else "FootR")): 1.0})
    mats = {"skin": mat_skin(), "mem": mat_membrane(), "claw": mat_flat("Ptera_Claw", (0.035, 0.03, 0.028, 1), 0.75),
            "eye": mat_eye()}
    parts = [(body, "skin"), (jaw, "skin"), (claws, "claw"), (memL, "mem"), (memR, "mem")] + [(e, "eye") for e in eyes]
    order = list(mats)
    for ob, key in parts:
        me = ob.data
        me.materials.clear()
        for k in order:
            me.materials.append(mats[k])
        idx = order.index(key)
        for poly in me.polygons:
            poly.material_index = idx
        write_paint(ob)
        if "memuv" not in me.attributes:
            me.attributes.new("memuv", "FLOAT2", "POINT")
    with bpy.context.temp_override(active_object=body, object=body, selected_objects=[o for o, _ in parts],
                                   selected_editable_objects=[o for o, _ in parts]):
        assert bpy.ops.object.join() == {"FINISHED"}
    body.name = "Pteranodon"
    body.data.name = "Pteranodon"
    rig = build_rig()
    rest_frames(rig)
    body.parent = rig
    am = body.modifiers.new("Armature", "ARMATURE")
    am.object = rig
    tune_poles(rig)
    info = build_actions(rig)
    build_studio(rig)
    tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    print("@@ tris", tris, "verts", len(body.data.vertices), "bones", len(rig.data.bones),
          "deform", sum(b.use_deform for b in rig.data.bones), "dims", tuple(round(d, 2) for d in body.dimensions))
    print("@@ clips", info)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)


# ---------------------------------------------------------------------------------------------------------------
# render
# ---------------------------------------------------------------------------------------------------------------
def setup_clip(name, repeats):
    sc = bpy.context.scene
    rig = bpy.data.objects["Rig"]
    act = bpy.data.actions[name]
    rig.animation_data.action = act
    n, loop, rm = act["frames"], act["loop"], act["root_motion"]
    for cb in channelbags(act):
        for fc in cb.fcurves:
            for m in list(fc.modifiers):
                fc.modifiers.remove(m)
            if loop:
                cyc = fc.modifiers.new("CYCLES")
                if rm and 'pose.bones["Root"]' in fc.data_path:
                    cyc.mode_before = cyc.mode_after = "REPEAT_OFFSET"
    total = n * repeats if loop else n + 1
    sc.frame_start, sc.frame_end = 1, total + (0 if loop else 12)
    air = name in ("Flap", "Glide", "Dive")
    off, aim = FRAMING["air" if air or name in ("TakeOff", "Land") else "ground"]
    if name in ("TakeOff", "Land"):
        off, aim = V((7.0, 7.4, 2.4)), V((0, 0.3, 0.8))
    cam = bpy.data.objects["Cam"]
    cam.location = off
    bpy.data.objects["CamAim"].location = aim
    follow = bpy.data.objects["CamFollow"]
    follow.constraints[0].use_z = True  # the camera rides up with the take-off / down with the landing
    return total


def render(names):
    sc = bpy.context.scene
    reps = {"Idle": 2, "Walk": 3, "Run": 4, "Flap": 4, "Glide": 2, "Dive": 3, "TakeOff": 1, "Land": 1}
    for name in names:
        setup_clip(name, reps[name])
        out = os.path.join(HERE, "frames", name)
        os.makedirs(out, exist_ok=True)
        sc.render.filepath = os.path.join(out, "f_")
        sc.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(animation=True)
        print("@@ rendered", name, sc.frame_start, sc.frame_end)


def sheet():
    sc = bpy.context.scene
    rig = bpy.data.objects["Rig"]
    rig.animation_data.action = bpy.data.actions["Idle"]
    sc.frame_set(1)
    cam = bpy.data.objects["Cam"]
    bpy.data.objects["CamAim"].location = V((0, 0.55, 0.65))
    # (camera, aim, rig yaw): the front view turns the animal to face +X so the camera looks into the cyclorama
    views = {"front": (V((5.2, 0, 0.9)), V((0.55, 0, 0.65)), -90), "side": (V((5.2, 0.4, 0.75)), V((0, 0.55, 0.65)), 0),
             "three_quarter": (V((3.7, 3.6, 1.6)), V((0, 0.55, 0.65)), 0), "top": (V((0.0, 0.2, 8.6)), V(), 0)}
    out = os.path.join(HERE, "frames", "sheet")
    os.makedirs(out, exist_ok=True)
    track = cam.constraints[0]
    for k, (v, aim, yaw) in views.items():
        cam.location = v
        bpy.data.objects["CamAim"].location = aim
        rig.rotation_euler = (0, 0, math.radians(yaw))
        top = k == "top"
        track.mute = top  # straight down with the head at the top of the frame (Track To would roll it)
        cam.rotation_euler = (0, 0, 0)
        sc.render.filepath = os.path.join(out, k + ".png")
        bpy.ops.render.render(write_still=True)
    # a flight view too (Glide frame), from above
    rig.rotation_euler = (0, 0, 0)
    rig.animation_data.action = bpy.data.actions["Glide"]
    sc.frame_set(1)
    track.mute = True
    cam.location = V((0, 0.5, 9.0))
    sc.render.filepath = os.path.join(out, "top_flight.png")
    bpy.ops.render.render(write_still=True)
    track.mute = False
    # the 2x2 turnaround sheet
    import subprocess
    lab = ";".join(f"[{i}]scale=960:540,drawtext=text='{t}':x=24:y=20:fontsize=30:fontcolor=0x333333[v{i}]"
                   for i, t in enumerate(("FRONT", "SIDE", "3/4", "TOP")))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] +
                   sum((["-i", os.path.join(out, k + ".png")] for k in ("front", "side", "three_quarter", "top")), []) +
                   ["-filter_complex", lab + ";[v0][v1][v2][v3]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0[o]",
                    "-map", "[o]", os.path.join(HERE, "Pteranodon_sheet.png")], check=True)


def encode(names):
    """frames/<Clip>/f_####.png -> video/<Clip>.mp4 (30 fps, H.264, yuv420p)"""
    import subprocess
    vid = os.path.join(HERE, "video")
    os.makedirs(vid, exist_ok=True)
    for name in names:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-start_number", "1",
                        "-i", os.path.join(HERE, "frames", name, "f_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", "18", "-movflags", "+faststart", os.path.join(vid, name + ".mp4")], check=True)
        print("@@ encoded", name)


def check():
    """loop seams and foot / knuckle sliding, measured on the evaluated rig"""
    sc = bpy.context.scene
    rig = bpy.data.objects["Rig"]
    report = {}
    for name in ("Idle", "Walk", "Run", "Flap", "Glide", "Dive"):
        act = bpy.data.actions[name]
        setup_clip(name, 2)
        n = act["frames"]

        def world(bone, end="tail"):
            pb = rig.pose.bones[bone]
            return rig.matrix_world @ (pb.tail if end == "tail" else pb.head)
        sc.frame_set(1)
        a = {pb.name: pb.matrix.copy() for pb in rig.pose.bones}
        sc.frame_set(n + 1)
        b = {pb.name: pb.matrix.copy() for pb in rig.pose.bones}
        root = rig.pose.bones["Root"].matrix.translation
        pop, rpop = 0.0, 0.0
        d = b["Root"].translation - a["Root"].translation if act["root_motion"] else V()
        for k in a:
            pop = max(pop, (a[k].translation - (b[k].translation - d)).length)
            rpop = max(rpop, math.degrees(a[k].to_quaternion().rotation_difference(b[k].to_quaternion()).angle))
        slide = {}
        if name in ("Idle", "Walk", "Run"):
            for limb, bone in (("HandL", "WingL3"), ("HandR", "WingR3"), ("FootL", "LegL2"), ("FootR", "LegR2")):
                plant, worst = None, 0.0
                for f in range(1, n + 2):
                    sc.frame_set(f)
                    p = world(bone)
                    if p.z < (0.03 if "Hand" in limb else 0.04):
                        if plant is None:
                            plant = p.copy()
                        worst = max(worst, (V((p.x, p.y, 0)) - V((plant.x, plant.y, 0))).length)
                    else:
                        plant = None
                slide[limb] = round(worst, 4)
        report[name] = {"loop_pop_m": round(pop, 5), "loop_pop_deg": round(rpop, 3), "max_slide_m": slide}
    print("@@ check", report)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    cmd = argv[0] if argv else "build"
    if cmd == "build":
        build()
    elif cmd == "render":
        render(argv[1:] or list(CLIPS))
    elif cmd == "sheet":
        sheet()
    elif cmd == "check":
        check()
    elif cmd == "encode":
        encode(argv[1:] or list(CLIPS))
