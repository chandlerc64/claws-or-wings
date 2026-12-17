# body.py - the realistic body base on R15 bones (Dark Fantasy 3). 1 unit = 1 stud, Z up, faces -Y, avatar LEFT = +X.
# Height 5.8 studs (1.74 m at 0.3 m / stud): a realistic Roblox-style avatar, not the 5.4-stud blocky R15.
import math
import numpy as np
from mathutils import Vector as V
import bpy
from armor_lib import (metaball_mesh, remesh, new_object, lerp, mirror_x, store_rest, seg_dist, bind, collection)

HEIGHT = 5.8
J = {  # joint centres (left side; right = mirror)
    "root": V((0, 0.02, 3.02)),
    "waist": V((0, 0.03, 3.45)),
    "neck": V((0, 0.07, 4.86)),
    "crown": V((0, 0.03, 5.80)),
    "shoulder": V((0.64, 0.06, 4.66)),
    "elbow": V((0.80, 0.13, 3.72)),
    "wrist": V((0.88, 0.05, 2.96)),
    "tip": V((0.92, 0.01, 2.38)),
    "hip": V((0.31, 0.03, 2.90)),
    "knee": V((0.33, -0.02, 1.62)),
    "ankle": V((0.34, 0.09, 0.30)),
    "toe": V((0.37, -0.58, 0.05)),
}

# R15 bones: name, head, tail, parent (left side at +X)
def bone_table():
    j = J
    m = mirror_x
    t = [
        ("HumanoidRootPart", V((0, 0.02, 2.70)), V((0, 0.02, 3.02)), None),
        ("LowerTorso", j["root"], j["waist"], "HumanoidRootPart"),
        ("UpperTorso", j["waist"], j["neck"], "LowerTorso"),
        ("Head", j["neck"], j["crown"], "UpperTorso"),
    ]
    for side, f in (("Left", lambda p: p), ("Right", m)):
        t += [
            (side + "UpperArm", f(j["shoulder"]), f(j["elbow"]), "UpperTorso"),
            (side + "LowerArm", f(j["elbow"]), f(j["wrist"]), side + "UpperArm"),
            (side + "Hand", f(j["wrist"]), f(j["tip"]), side + "LowerArm"),
            (side + "UpperLeg", f(j["hip"]), f(j["knee"]), "LowerTorso"),
            (side + "LowerLeg", f(j["knee"]), f(j["ankle"]), side + "UpperLeg"),
            (side + "Foot", f(j["ankle"]), f(j["toe"]), side + "LowerLeg"),
        ]
    return t


def masses():
    j = J
    out = []

    def E(c, semi, aim=None, mirror=False):
        out.append((tuple(c), semi, aim))
        if mirror:
            out.append((tuple(mirror_x(c)), semi, (mirror_x(aim[0]), mirror_x(aim[1])) if aim else None))

    S, Eb, W, T = j["shoulder"], j["elbow"], j["wrist"], j["tip"]
    H, K, A = j["hip"], j["knee"], j["ankle"]
    # torso
    E((0, 0.06, 4.22), (0.48, 0.40, 0.50))                       # ribcage
    E((0, 0.05, 4.50), (0.52, 0.35, 0.28))                       # upper chest
    E((0.21, -0.18, 4.40), (0.23, 0.11, 0.17), mirror=True)      # pectorals
    E((0, -0.02, 3.80), (0.39, 0.31, 0.38))                      # abdomen
    E((0, 0.03, 3.50), (0.43, 0.27, 0.28))                       # waist / obliques
    E((0, 0.06, 3.10), (0.48, 0.33, 0.29))                       # pelvis
    E((0.18, 0.20, 2.97), (0.22, 0.18, 0.23), mirror=True)       # glutes
    E((0.33, 0.12, 4.18), (0.17, 0.20, 0.38), mirror=True)       # lats
    E((0.22, 0.13, 4.80), (0.24, 0.13, 0.11), mirror=True)       # trapezius
    E((0, 0.25, 4.35), (0.38, 0.14, 0.40))                       # upper back
    E((0, 0.07, 4.98), (0.19, 0.19, 0.25))                       # neck
    E((0.10, 0.02, 4.92), (0.06, 0.06, 0.16), mirror=True)       # sternocleidomastoid
    E((0.66, 0.06, 4.58), (0.19, 0.21, 0.22), mirror=True)       # deltoid
    # head
    E((0, 0.06, 5.48), (0.25, 0.30, 0.29))                       # cranium
    E((0, -0.09, 5.25), (0.20, 0.19, 0.23))                      # face
    E((0, -0.12, 5.08), (0.17, 0.15, 0.10))                      # jaw
    E((0, -0.24, 5.04), (0.075, 0.055, 0.065))                   # chin
    E((0, -0.29, 5.31), (0.04, 0.055, 0.08))                     # nose bridge
    E((0, -0.325, 5.25), (0.042, 0.04, 0.035))                   # nose tip
    E((0, -0.235, 5.44), (0.19, 0.055, 0.045))                   # brow ridge
    E((0.125, -0.195, 5.30), (0.075, 0.065, 0.055), mirror=True)  # cheekbones
    E((0.245, 0.06, 5.33), (0.026, 0.07, 0.10), mirror=True)   # ears
    E((0, -0.275, 5.15), (0.085, 0.035, 0.03))                   # lips
    # arm
    E(lerp(S, Eb, 0.50), (0.165, 0.48, 0.165), (S, Eb), True)    # upper arm core
    E(lerp(S, Eb, 0.55) + V((0.0, -0.05, 0)), (0.13, 0.28, 0.13), (S, Eb), True)  # biceps
    E(lerp(S, Eb, 0.42) + V((0.0, 0.06, 0)), (0.14, 0.30, 0.13), (S, Eb), True)    # triceps
    E(Eb + V((0, 0.02, 0)), (0.11, 0.11, 0.11), None, True)     # elbow
    E(lerp(Eb, W, 0.28), (0.15, 0.28, 0.13), (Eb, W), True)       # forearm (muscle end)
    E(lerp(Eb, W, 0.72), (0.10, 0.26, 0.085), (Eb, W), True)     # forearm (wrist end)
    E(W + V((0, 0, -0.02)), (0.072, 0.06, 0.095), None, True)     # wrist
    # hand (palm faces the thigh, thumb forward)
    E(lerp(W, T, 0.28), (0.055, 0.16, 0.14), (W, T), True)        # palm
    E(lerp(W, T, 0.30) + V((-0.02, -0.07, 0.0)), (0.04, 0.10, 0.06), (W, T), True)  # thenar
    for k, (dy, ln) in enumerate(((-0.085, 0.30), (-0.03, 0.33), (0.025, 0.31), (0.075, 0.26))):
        base = lerp(W, T, 0.52) + V((0, dy, 0))
        tip = base + (T - W).normalized() * ln + V((-0.05, 0, 0.04))
        E(lerp(base, tip, 0.25), (0.030, ln * 0.30, 0.032), (base, tip), True)
        E(lerp(base, tip, 0.72), (0.026, ln * 0.30, 0.028), (base, tip), True)
    tb, tt = W + V((-0.03, -0.09, -0.07)), W + V((-0.07, -0.15, -0.27))
    E(lerp(tb, tt, 0.35), (0.035, 0.11, 0.035), (tb, tt), True)  # thumb
    E(lerp(tb, tt, 0.80), (0.030, 0.07, 0.030), (tb, tt), True)
    # leg
    E(lerp(H, K, 0.42), (0.25, 0.62, 0.27), (H, K), True)        # thigh core
    E(lerp(H, K, 0.50) + V((0.01, -0.07, 0)), (0.20, 0.46, 0.18), (H, K), True)  # quadriceps
    E(lerp(H, K, 0.45) + V((0, 0.08, 0)), (0.19, 0.44, 0.18), (H, K), True)      # hamstrings
    E(lerp(H, K, 0.28) + V((-0.03, 0, 0)), (0.13, 0.34, 0.17), (H, K), True)     # adductors
    E(K + V((0, -0.035, 0.02)), (0.15, 0.14, 0.15), None, True)  # knee
    E(lerp(K, A, 0.28) + V((0, 0.07, 0)), (0.18, 0.34, 0.19), (K, A), True)  # calf
    E(lerp(K, A, 0.50), (0.13, 0.62, 0.13), (K, A), True)         # shin
    E(A + V((0, 0, 0.02)), (0.10, 0.09, 0.11), None, True)       # ankle
    heel, toe = V((A.x, 0.17, 0.10)), V((A.x + 0.03, -0.55, 0.065))
    E(lerp(heel, toe, 0.42), (0.13, 0.40, 0.085), (heel, toe), True)  # foot
    E(V((A.x, 0.15, 0.10)), (0.095, 0.10, 0.10), None, True)      # heel
    E(V((A.x + 0.025, -0.44, 0.06)), (0.14, 0.13, 0.06), None, True)  # toes
    return out


PAL = {"skin": (0.50, 0.36, 0.29), "lip": (0.42, 0.24, 0.21), "brow": (0.20, 0.13, 0.09), "shorts": (0.07, 0.065, 0.07)}


def paint_body(ob):
    me = ob.data
    n = len(me.vertices)
    co = np.zeros(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    col = np.tile(np.array(PAL["skin"]), (n, 1))
    # shorts: the hip band, minus the hands hanging beside it (|x| past the outer thigh)
    k = (np.clip((z - 2.42) / 0.04, 0, 1) * np.clip((3.32 - z) / 0.04, 0, 1) * np.clip((0.66 - abs(x)) / 0.04, 0, 1))[:, None]
    col = col * (1 - k) + np.array(PAL["shorts"]) * k
    lips = (abs(x) < 0.08) & (y < -0.24) & (abs(z - 5.15) < 0.035)
    col[lips] = PAL["lip"]
    brow = (abs(x) > 0.04) & (abs(x) < 0.17) & (y < -0.2) & (abs(z - 5.455) < 0.02)
    col[brow] = PAL["brow"]
    a = me.attributes.get("paint") or me.attributes.new("paint", "FLOAT_COLOR", "POINT")
    rgba = np.concatenate([col, np.ones((n, 1))], 1)
    a.data.foreach_set("color", rgba.ravel())


def build_body(coll):
    ob = metaball_mesh("Body", masses(), 0.014)
    remesh(ob, 0.011, 19000, smooth_iters=4)
    for c in ob.users_collection:
        c.objects.unlink(ob)
    coll.objects.link(ob)
    paint_body(ob)
    store_rest(ob)
    return ob


def build_rig(coll):
    arm = bpy.data.armatures.new("R15")
    rig = new_object("R15", arm, coll)
    rig.show_in_front = True
    bpy.context.view_layer.objects.active = rig
    with bpy.context.temp_override(active_object=rig, object=rig):
        bpy.ops.object.mode_set(mode="EDIT")
        for name, h, t, parent in bone_table():
            b = arm.edit_bones.new(name)
            b.head, b.tail = h, t
            b.roll = 0.0
            if parent:
                b.parent = arm.edit_bones[parent]
                b.use_connect = False
        bpy.ops.object.mode_set(mode="OBJECT")
    arm.bones["HumanoidRootPart"].use_deform = False
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return rig


def side_of(name):
    return 1 if name.startswith("Left") else -1 if name.startswith("Right") else 0


def skin_body(ob, rig):
    """distance weights to the bone segments (side-aware), smoothed over the mesh so joints bend softly"""
    bones = [(n, h, t) for n, h, t, p in bone_table() if n != "HumanoidRootPart"]
    me = ob.data
    W = []
    for v in me.vertices:
        p = v.co
        cand = []
        for n, h, t in bones:
            s = side_of(n)
            if s and p.x * s < -0.02:
                continue
            d = seg_dist(p, h, t)
            if n == "Head":
                d = d * 0.7
            cand.append((d, n))
        dmin = min(d for d, _ in cand)
        w = {n: 1.0 / (d + 0.02) ** 4 for d, n in cand if d < dmin + 0.06}
        s = sum(w.values())
        W.append({k: x / s for k, x in w.items()})
    nb = [[] for _ in me.vertices]
    for e in me.edges:
        a, b = e.vertices
        nb[a].append(b)
        nb[b].append(a)
    for _ in range(4):
        new = []
        for i, w in enumerate(W):
            acc = {k: x * 0.5 for k, x in w.items()}
            for jn in nb[i]:
                for k, x in W[jn].items():
                    acc[k] = acc.get(k, 0) + x * 0.5 / len(nb[i])
            s = sum(acc.values())
            new.append({k: x / s for k, x in acc.items() if x / s > 0.01})
        W = new
    for i, (v, w) in enumerate(zip(me.vertices, W)):
        if v.co.z > 5.0:  # the skull is rigid
            w = {"Head": 1.0}
        s = sum(w.values())
        for k, x in w.items():
            g = ob.vertex_groups.get(k) or ob.vertex_groups.new(name=k)
            g.add([i], x / s, "REPLACE")
    bind(ob, rig)
